#!/usr/bin/env python3
"""Bounded read-only Atho explorer gateway and canonical SQLite analytics index.

Only the local full node validates consensus. This derived index never writes
to node state or accepts wallet/miner/admin commands. Python 3.11+, stdlib only.
"""
from __future__ import annotations
import argparse
import hmac
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import logging
from pathlib import Path
import re
import socketserver
import sqlite3
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen
from node_geography import snapshot as node_geography_snapshot, load_observers, read_observer, combine

GENESIS = "000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7"
HASH = r"[0-9a-fA-F]{96}"
ADDRESS = r"[ATRP][2-9A-HJ-NP-Za-hjkmnp-z]{52}"
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz"
MAX_RESPONSE = 4 * 1024 * 1024
MAX_CACHE_BYTES = 8 * 1024 * 1024
ORIGINS = {"https://atho.io", "https://www.atho.io", "https://explorer.atho.io", "https://webwallet.atho.io", "http://127.0.0.1:8082", "http://127.0.0.1:8081"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS blocks(height INTEGER PRIMARY KEY,hash TEXT UNIQUE,previous TEXT,time INTEGER,tx_count INTEGER,fees INTEGER,size INTEGER,vsize INTEGER,miner TEXT,reward INTEGER,difficulty TEXT);
CREATE TABLE IF NOT EXISTS txs(txid TEXT PRIMARY KEY,height INTEGER,time INTEGER,position INTEGER,coinbase INTEGER,fee INTEGER,value INTEGER,profile TEXT,payload TEXT);
CREATE INDEX IF NOT EXISTS tx_height ON txs(height DESC,position DESC);
CREATE INDEX IF NOT EXISTS tx_time ON txs(time DESC,height DESC,position DESC);
CREATE INDEX IF NOT EXISTS block_time ON blocks(time);
CREATE TABLE IF NOT EXISTS outputs(txid TEXT,n INTEGER,height INTEGER,address TEXT,value INTEGER,profile TEXT,spent_by TEXT,spent_height INTEGER,PRIMARY KEY(txid,n));
CREATE INDEX IF NOT EXISTS out_balance ON outputs(spent_height,address);
CREATE INDEX IF NOT EXISTS out_height ON outputs(height);
CREATE INDEX IF NOT EXISTS out_spent_height ON outputs(spent_height);
CREATE TABLE IF NOT EXISTS balances(address TEXT PRIMARY KEY,value INTEGER NOT NULL,profile TEXT,utxo_count INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS balances_rank ON balances(value DESC,address);
"""


def json_safe(value):
    """Preserve u64 nonces/amounts that JavaScript JSON numbers cannot hold."""
    if isinstance(value, int) and not isinstance(value, bool) and abs(value) > 9007199254740991:
        return str(value)
    if isinstance(value, dict):
        return {key: str(item) if key == "nonce" and isinstance(item, int) and not isinstance(item, bool)
                else json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    return value


class APIError(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code
        super().__init__(code)


def profile(address):
    """Display label for a node-derived canonical typed address, not validation."""
    if not address or len(address) != 53:
        return "unknown"
    try:
        value = 0
        for char in address[1:-6]:
            value = value * len(ALPHABET) + ALPHABET.index(char)
        return {1: "lattice", 2: "hash"}.get(value.to_bytes(33, "big")[0], "unknown")
    except (ValueError, OverflowError):
        return "unknown"


def spending_profile(families, coinbase=False):
    """Never infer a signature from a destination or unknown previous output."""
    if coinbase:
        return "coinbase"
    if families == {"lattice", "hash"}:
        return "mixed"
    if len(families) == 1 and families <= {"lattice", "hash"}:
        return next(iter(families))
    return "unknown"


class Node:
    def __init__(self, url, genesis=GENESIS):
        if urlsplit(url).hostname not in ("127.0.0.1", "::1", "localhost"):
            raise ValueError("upstream must be a local node")
        self.url, self.genesis = url.rstrip("/"), genesis
        self.cache, self.lock = OrderedDict(), threading.Lock()
        self.inflight = {}
        self.slots = threading.BoundedSemaphore(4)

    def get(self, path, ttl=3):
        # Coalesce identical public reads before consuming an upstream slot.
        # Index reads with ttl=0 deliberately bypass this shared snapshot cache.
        if not ttl:
            return self._get(path, ttl)
        with self.lock:
            cached = self.cache.get(path)
            if cached and time.monotonic()-cached[0] < ttl:
                return cached[1]
            event = self.inflight.get(path)
            owner = event is None
            if owner:
                event = self.inflight[path] = threading.Event()
        if not owner:
            if not event.wait(10):
                raise APIError(503, 'node_busy')
            if getattr(event, 'error', None):
                raise APIError(*event.error)
            with self.lock:
                cached = self.cache.get(path)
                if cached and time.monotonic()-cached[0] < ttl:
                    return cached[1]
            raise APIError(503, 'node_unavailable')
        try:
            return self._get(path, ttl)
        except APIError as error:
            event.error = (error.status, error.code)
            raise
        finally:
            with self.lock:
                self.inflight.pop(path, None)
                event.set()

    def _get(self, path, ttl):
        now = time.monotonic()
        with self.lock:
            cached = self.cache.get(path)
            if ttl and cached and now - cached[0] < ttl:
                return cached[1]
        if not self.slots.acquire(timeout=2):
            raise APIError(503, "node_busy")
        try:
            with urlopen(self.url + "/api/v1" + path, timeout=8) as response:
                raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise APIError(413, "response_too_large")
            value = json.loads(raw)
            if value.get("genesis_hash") != self.genesis or value.get("network_id") != "atho-mainnet":
                raise APIError(503, "incompatible_node_network")
            if not value.get("success"):
                raise APIError(503, "node_not_ready")
            data = value["data"]
            if ttl:
                with self.lock:
                    self.cache[path] = (time.monotonic(), data, len(raw))
                    self.cache.move_to_end(path)
                    while len(self.cache) > 256 or sum(entry[2] for entry in self.cache.values()) > MAX_CACHE_BYTES:
                        self.cache.popitem(last=False)
            return data
        except HTTPError as error:
            raise APIError(error.code if error.code in (400, 404, 409, 410, 413, 429, 503) else 502,
                           {404: "not_found", 409: "transaction_not_canonical", 410: "history_unavailable"}.get(error.code, "node_request_failed")) from None
        except (URLError, TimeoutError, OSError, ValueError, KeyError):
            raise APIError(503, "node_unavailable") from None
        finally:
            self.slots.release()


class Index:
    def __init__(self, path, node):
        self.path, self.node = str(path), node
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.executescript(SCHEMA)
            existing = db.execute("SELECT v FROM meta WHERE k='genesis'").fetchone()
            if existing and existing[0] != node.genesis:
                raise ValueError("index belongs to another genesis")
            db.execute("INSERT OR IGNORE INTO meta VALUES('genesis',?)", (node.genesis,))
            if not db.execute("SELECT 1 FROM meta WHERE k='balances_schema' AND v='1'").fetchone():
                self.rebuild_balances(db)
                db.execute("INSERT OR REPLACE INTO meta VALUES('balances_schema','1')")
        self.error = None

    @staticmethod
    def rebuild_balances(db):
        db.execute("DELETE FROM balances")
        db.execute("INSERT INTO balances SELECT address,sum(value),profile,count(*) FROM outputs WHERE spent_by IS NULL AND address IS NOT NULL AND value>0 GROUP BY address")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA busy_timeout=10000")
        try:
            with db:
                yield db
        finally:
            db.close()

    def tip(self):
        with self.connection() as db:
            return db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()

    def rollback(self, height):
        with self.connection() as db:
            db.execute("UPDATE outputs SET spent_by=NULL,spent_height=NULL WHERE spent_height>?", (height,))
            db.execute("DELETE FROM outputs WHERE height>?", (height,))
            db.execute("DELETE FROM txs WHERE height>?", (height,))
            db.execute("DELETE FROM blocks WHERE height>?", (height,))
            self.rebuild_balances(db)

    def parts(self, txid, part):
        result, offset = [], 0
        while True:
            page = self.node.get(f"/tx/{txid}/{part}?limit=100&offset={offset}", 0)
            items = page["items"]
            result.extend(items)
            if not page.get("has_more"):
                return result
            if not items or len(result) > 100000:
                raise APIError(503, "invalid_transaction_page")
            offset += len(items)

    def block(self, height):
        # Small blocks include their complete transactions in one bounded read.
        # Large blocks automatically fall back to the node's paged response.
        try:
            block = self.node.get(f"/block/height/{height}", 0)
        except APIError as error:
            if error.status != 413:
                raise
            # Never increase the memory cap for a large block: read its summary
            # and bounded transaction/IO pages instead of a full serialized block.
            block = {**self.node.get(f"/block/height/{height}/summary", 0),
                     "transactions": [], "transactions_page": {"has_more": True}}
        header = block.get("header", {})
        block = {**header, **block}
        transactions = list(block["transactions"])
        offset = len(transactions)
        while block.get("transactions_page", {}).get("has_more"):
            page = self.node.get(f"/block/hash/{block['hash']}/transactions?offset={offset}&limit=100", 0)
            if not page["transactions"]:
                raise APIError(503, "incomplete_block_page")
            transactions.extend(page["transactions"])
            offset += len(page["transactions"])
            if not page["has_more"]:
                break
        prepared = []
        for tx in transactions:
            outputs = tx["outputs"] if "outputs" in tx else self.parts(tx["txid"], "outputs")
            inputs = (tx["inputs"] if "inputs" in tx else self.parts(tx["txid"], "inputs")) if not tx["is_coinbase"] else []
            # Do not duplicate scripts/signatures in the derived transaction list.
            brief = {key: tx[key] for key in ("txid", "wtxid", "version", "is_coinbase", "lock_time", "size_bytes", "vsize_bytes", "weight_bytes") if key in tx}
            brief.update(input_count=len(inputs), output_count=len(outputs), first_address=outputs[0].get("address_hint") if outputs else None)
            prepared.append((brief, inputs, outputs))
        check = self.node.get(f"/block/height/{height}/summary", 0)
        if check["hash"] != block["hash"]:
            raise APIError(409, "chain_changed_during_indexing")
        with self.connection() as db:
            prior = db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
            if not prior and (height != 0 or block["hash"] != self.node.genesis):
                raise APIError(409, "index_genesis_mismatch")
            if prior and (prior["height"] + 1 != height or prior["hash"] != block["previous_block_hash"]):
                raise APIError(409, "index_parent_mismatch")
            miner, reward = None, 0
            for position, (tx, inputs, outputs) in enumerate(prepared):
                families = set()
                input_value = 0
                for entry in inputs:
                    previous = db.execute("SELECT profile,value,address FROM outputs WHERE txid=? AND n=?",
                                          (entry["previous_txid"], entry["output_index"])).fetchone()
                    if not previous:
                        raise APIError(503, "index_missing_prevout")
                    families.add(previous[0])
                    input_value += previous[1]
                    updated = db.execute("UPDATE outputs SET spent_by=?,spent_height=? WHERE txid=? AND n=? AND spent_by IS NULL",
                                         (tx["txid"], height, entry["previous_txid"], entry["output_index"]))
                    if updated.rowcount != 1:
                        raise APIError(503, "index_prevout_conflict")
                    if previous[2] and previous[1] > 0:
                        db.execute("UPDATE balances SET value=value-?,utxo_count=utxo_count-1 WHERE address=?", (previous[1],previous[2]))
                family = spending_profile(families, tx["is_coinbase"])
                value = sum(int(output["value_atoms"]) for output in outputs)
                fee = 0 if tx["is_coinbase"] else input_value - value
                if fee < 0:
                    raise APIError(503, "index_amount_mismatch")
                payload = {**tx, "fee_atoms": str(fee), "value_atoms": str(value), "profile": family,
                           "height": height, "timestamp": block["timestamp"]}
                db.execute("INSERT INTO txs VALUES(?,?,?,?,?,?,?,?,?)",
                           (tx["txid"], height, block["timestamp"], position, int(tx["is_coinbase"]), fee, value, family, json.dumps(payload)))
                for output in outputs:
                    address = output.get("address_hint")
                    db.execute("INSERT INTO outputs VALUES(?,?,?,?,?,?,NULL,NULL)",
                               (tx["txid"], output["index"], height, address, int(output["value_atoms"]), profile(address)))
                    if address and int(output["value_atoms"]) > 0:
                        db.execute("INSERT INTO balances VALUES(?,?,?,1) ON CONFLICT(address) DO UPDATE SET value=value+excluded.value,utxo_count=utxo_count+1",
                                   (address,int(output["value_atoms"]),profile(address)))
                    if tx["is_coinbase"]:
                        reward += int(output["value_atoms"])
                        miner = miner or address
            db.execute("INSERT INTO blocks VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (height, block["hash"], block["previous_block_hash"], block["timestamp"], len(prepared),
                        int(block["fees_total_atoms"]), block["size_bytes"], block["vsize_bytes"], miner, reward,
                        block.get("header", {}).get("difficulty_target", "")))

    def run(self):
        while True:
            try:
                status = self.node.get("/status", 0)
                tip = self.tip()
                while tip and (tip["height"] > status["height"] or self.node.get(f"/block/height/{tip['height']}/summary", 0)["hash"] != tip["hash"]):
                    self.rollback(tip["height"] - 1)
                    tip = self.tip()
                start = tip["height"] + 1 if tip else 0
                # Short batches keep node requests bounded and re-check forks often.
                for height in range(start, min(status["height"] + 1, start + 32)):
                    self.block(height)
                self.error = None
                time.sleep(.05 if start <= status["height"] else 3)
            except Exception as error:
                code = error.code if isinstance(error, APIError) else "index_retry"
                if code != self.error:
                    logging.warning("Explorer index paused: %s", code)
                self.error = code
                time.sleep(3)

    def analytics(self):
        tip = self.tip()
        with self.connection() as db:
            profiles = dict(db.execute("SELECT profile,count(*) FROM txs WHERE coinbase=0 GROUP BY profile").fetchall())
            days = [dict(row) for row in db.execute("SELECT date(time,'unixepoch') day,count(*) blocks,sum(tx_count) transactions,CAST(sum(fees) AS TEXT) fee_atoms,sum(size) size_bytes FROM blocks GROUP BY day ORDER BY day DESC LIMIT 30")][::-1]
            recent = [json.loads(row[0]) for row in db.execute("SELECT payload FROM txs ORDER BY height DESC,position DESC LIMIT 15")]
            counts = db.execute("SELECT count(*),coalesce(sum(utxo_count),0) FROM balances WHERE value>0").fetchone()
            miners = [dict(row) for row in db.execute("SELECT miner address,count(*) blocks,CAST(sum(reward) AS TEXT) reward_atoms FROM blocks WHERE height>(SELECT max(height)-1008 FROM blocks) AND height>0 GROUP BY miner ORDER BY blocks DESC LIMIT 15")]
            miner_sample = db.execute("SELECT count(*) FROM blocks WHERE height>(SELECT max(height)-1008 FROM blocks) AND height>0").fetchone()[0]
            recent_blocks = [dict(row) for row in db.execute("SELECT height,time timestamp,tx_count,fees fee_atoms,size,vsize,hash,difficulty FROM blocks ORDER BY height DESC LIMIT 144")][::-1]
        return {"height": tip["height"] if tip else -1, "tip_hash": tip["hash"] if tip else None,
                "profiles": profiles, "days": days, "recent_transactions": recent,
                "funded_addresses": counts[0], "utxo_count": counts[1], "miners": miners, "miner_sample_blocks": miner_sample,
                "recent_blocks": recent_blocks, "error": self.error}

    def holders(self, limit, offset):
        with self.connection() as db:
            db.execute("BEGIN")
            rows = db.execute("SELECT address,CAST(value AS TEXT) balance_atoms,profile,utxo_count FROM balances WHERE value>0 ORDER BY value DESC,address LIMIT ? OFFSET ?", (limit+1, offset))
            items = [dict(row) for row in rows]
            ranked = db.execute("WITH ranked AS (SELECT value,row_number() OVER(ORDER BY value DESC,address) rank FROM balances WHERE value>0) SELECT CASE WHEN rank<=100 THEN 0 WHEN rank<=200 THEN 1 WHEN rank<=500 THEN 2 WHEN rank<=1000 THEN 3 ELSE 4 END band,count(*) count,CAST(sum(value) AS TEXT) amount FROM ranked GROUP BY band ORDER BY band").fetchall()
            groups = [{"label":label,"count":0,"balance_atoms":"0"} for label in ("1–100","101–200","201–500","501–1,000","1,001+")]
            for row in ranked:
                groups[row["band"]].update(count=row["count"],balance_atoms=row["amount"])
            tip = db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
        return {"items": items[:limit], "offset": offset, "limit": limit, "has_more": len(items) > limit,
                "index_height":tip["height"] if tip else -1,"tip_hash":tip["hash"] if tip else None,
                "distribution":{"groups":groups,"total_addresses":sum(g["count"] for g in groups),
                                "total_balance_atoms":str(sum(int(g["balance_atoms"]) for g in groups))}}

    def transactions(self, limit, offset, days=7, start=None, end=None):
        end = min(int(time.time()), int(end)) if end is not None else int(time.time())
        start = int(start) if start is not None else max(0,end-days*86400)
        if start < 0 or start >= end or end-start > 30*86400:
            raise APIError(400,"invalid_time_range")
        with self.connection() as db:
            db.execute("BEGIN")
            rows = db.execute("SELECT payload FROM txs WHERE time>=? AND time<? ORDER BY time DESC,height DESC,position DESC LIMIT ? OFFSET ?",(start,end,limit+1,offset)).fetchall()
            total = db.execute("SELECT count(*) FROM txs WHERE time>=? AND time<?",(start,end)).fetchone()[0]
            tip = db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
        return {"items":[json.loads(row[0]) for row in rows[:limit]],"total":total,"has_more":len(rows)>limit,
                "offset":offset,"limit":limit,"start":start,"end":end,"index_height":tip["height"] if tip else -1}

    def series(self, days=7, now=None):
        """Bounded UTC bins. Monetary values remain integer-atom strings."""
        now = int(time.time()) if now is None else int(now)
        start,step = now-days*86400,3600 if days<=7 else 14400
        first = start//step*step
        bins = {stamp:{"timestamp":max(stamp,start),"end":min(stamp+step,now),"blocks":0,"transactions":0,"payments":0,
                       "fee_atoms":"0","output_atoms":"0","reward_atoms":"0","size_bytes":0,"vsize_bytes":0,
                       "active_addresses":0,"lattice":0,"hash":0,"mixed":0,"difficulty":None,"hashrate_hps":None,"block_seconds":None}
                for stamp in range(first,now//step*step+1,step) if min(stamp+step,now)>max(stamp,start)}
        with self.connection() as db:
            db.execute("BEGIN")
            tip = db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
            block_rows = db.execute("SELECT height,time,tx_count,fees,size,vsize,reward,difficulty FROM blocks WHERE time>=? AND time<? ORDER BY height",(start,now)).fetchall()
            tx_rows = db.execute("SELECT (time/?)*? bucket,count(*) transactions,sum(coinbase=0) payments,CAST(sum(value) AS TEXT) outputs,sum(profile='lattice' AND coinbase=0) lattice,sum(profile='hash' AND coinbase=0) hash,sum(profile='mixed' AND coinbase=0) mixed FROM txs WHERE time>=? AND time<? GROUP BY bucket",(step,step,start,now)).fetchall()
            active_rows = db.execute("SELECT (time/?)*? bucket,count(DISTINCT address) count FROM (SELECT b.time,o.address FROM outputs o JOIN blocks b ON b.height=o.height WHERE b.time>=? AND b.time<? AND o.address IS NOT NULL UNION ALL SELECT b.time,o.address FROM outputs o JOIN blocks b ON b.height=o.spent_height WHERE b.time>=? AND b.time<? AND o.address IS NOT NULL) GROUP BY bucket",(step,step,start,now,start,now)).fetchall()
        work,targets,times = {},{},{}
        reference = int("0000"+"f"*92,16)  # Same displayed difficulty reference as Atho core.
        for row in block_rows:
            bucket=row["time"]//step*step
            point=bins.get(bucket)
            if point is None:continue
            point["blocks"]+=1
            for output,key in (("fee_atoms","fees"),("reward_atoms","reward")):
                point[output]=str(int(point[output])+row[key])
            point["size_bytes"]+=row["size"]
            point["vsize_bytes"]+=row["vsize"]
            times.setdefault(bucket,[]).append(row["time"])
            try:
                target=int(row["difficulty"],16)
                if target<=0:continue
                targets.setdefault(bucket,[]).append(reference/target)
                work.setdefault(bucket,[]).append((1<<384)//(target+1))
            except (ValueError,TypeError):pass
        for row in tx_rows:
            point=bins.get(row["bucket"])
            if point:
                for key in ("transactions","payments","lattice","hash","mixed"):point[key]=row[key]
                point["output_atoms"]=row["outputs"]
        for row in active_rows:
            if row["bucket"] in bins:bins[row["bucket"]]["active_addresses"]=row["count"]
        for bucket,point in bins.items():
            target_values=targets.get(bucket,[])
            if target_values:point["difficulty"]=sum(target_values)/len(target_values)
            stamps=times.get(bucket,[])
            if len(stamps)>1 and stamps[-1]>stamps[0]:
                elapsed=stamps[-1]-stamps[0]
                point["block_seconds"]=elapsed/(len(stamps)-1)
                proofs=work.get(bucket,[])
                if len(proofs)==len(stamps):point["hashrate_hps"]=sum(proofs[1:])/elapsed
        return {"start":start,"end":now,"step_seconds":step,"days":days,"points":list(bins.values()),
                "index_height":tip["height"] if tip else -1,"tip_hash":tip["hash"] if tip else None,
                "notes":"UTC time bins; final bin is partial. Transactions and output totals include mining rewards and change. Active addresses include senders and recipients. Difficulty is a mean of indexed targets; work-rate estimates use intervals within each bin. Missing estimates are null, not zero."}

    def enrich(self, result, summary=False):
        """Attach exact derived fees only when the indexed block is canonical now."""
        height, block_hash = result.get("height"), result.get("block_hash")
        if height is None or not block_hash:
            return result
        with self.connection() as db:
            block = db.execute("SELECT hash FROM blocks WHERE height=?", (height,)).fetchone()
            if not block or block[0] != block_hash:
                return result
            def extended(tx):
                row = db.execute("SELECT payload FROM txs WHERE txid=? AND height=?", (tx["txid"], height)).fetchone()
                return {**tx, **json.loads(row[0])} if row else tx
            if summary:
                tx = extended(result["transaction"])
                return {**result, "transaction": tx, "fee_atoms": tx.get("fee_atoms", result.get("fee_atoms"))}
            return {**result, "transactions": [extended(tx) for tx in result["transactions"]]}

    def input_details(self, result, summary, status=None):
        with self.connection() as db:
            if summary.get("height") is not None:
                block = db.execute("SELECT hash FROM blocks WHERE height=?", (summary["height"],)).fetchone()
                current = block and block[0] == summary.get("block_hash")
            else:
                tip = db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
                current = tip and status and tip["height"] == status["height"] and tip["hash"] == status["tip_hash"]
            if not current:
                return result
            items = []
            for item in result["items"]:
                row = db.execute("SELECT address,value,profile FROM outputs WHERE txid=? AND n=?",
                                 (item["previous_txid"], item["output_index"])).fetchone()
                items.append({**item, "previous_address":row[0], "previous_value_atoms":str(row[1]),
                              "previous_profile":row[2]} if row else item)
            return {**result, "items":items}


def public_route(path, query):
    allowed = {"/status", "/health", "/capabilities", "/network/stats", "/network/hashrate", "/network/difficulty", "/network/blocktime", "/network/uptime", "/network/peers", "/supply", "/fees", "/mempool", "/mempool/summary", "/blocks/latest", "/tip", "/chain/tip", "/address-check"}
    patterns = (rf"/block/(?:height/[0-9]{{1,12}}|hash/{HASH})(?:/(?:summary|transactions|raw))?",
                rf"/tx/{HASH}(?:/(?:summary|inputs|outputs|status|proof))?", rf"/address/{ADDRESS}(?:/utxos)?")
    if path not in allowed and not any(re.fullmatch(pattern, path) for pattern in patterns):
        raise APIError(404, "route_not_public")
    normalized = {}
    for key, values in query.items():
        if len(values) != 1:
            raise APIError(400, "duplicate_parameter")
        value = values[0]
        if key == "input" and path == "/address-check":
            if len(value) > 512:
                raise APIError(400, "query_too_long")
        elif key in ("limit", "offset", "min_confirmations"):
            if not value.isdecimal() or len(value) > 8:
                raise APIError(400, "invalid_page")
            number = int(value)
            maximum = 65536 if path.endswith("/raw") and key == "limit" else 50 if path == "/blocks/latest" and key == "limit" else 100 if key == "limit" else 10_000_000
            if number > maximum or (key == "limit" and number < 1):
                raise APIError(400, "page_limit_exceeded")
        else:
            raise APIError(400, "unsupported_parameter")
        normalized[key] = value
    return path + ("?" + urlencode(sorted(normalized.items())) if normalized else "")


class Gateway:
    def __init__(self, node, index):
        self.node, self.index = node, index
        self.cached_analytics = (0, {})
        self.lock = threading.Lock()
        self.rates = OrderedDict()
        self.snapshots = OrderedDict()
        self.snapshot_lock = threading.Lock()
        self.inflight = {}
        # Shared by coalesced dashboard loads; never multiplies per HTTP request.
        self.dashboard_workers = ThreadPoolExecutor(max_workers=4, thread_name_prefix="explorer-read")
        # Slow observer DNS/TLS must never occupy dashboard/index read workers.
        self.map_workers = ThreadPoolExecutor(max_workers=4, thread_name_prefix="explorer-map")
        self.map_observers = load_observers()

    def map_share(self):
        if not self.map_observers:
            raise APIError(404, 'not_found')
        return self.cached('node-map-local', lambda:node_geography_snapshot(self.node, secret=self.map_observers['key']), 50)

    def node_map(self):
        if not self.map_observers:
            return node_geography_snapshot(self.node)
        config = self.map_observers
        futures = [self.map_workers.submit(self.map_share)]
        futures += [self.map_workers.submit(read_observer, origin, config['key'], self.node.genesis) for origin in config['origins']]
        samples = []
        # One total deadline, not a separate timeout for each observer. DNS can
        # outlast a socket timeout; late work stays bounded in this separate pool.
        done, pending = wait(futures, timeout=3.5)
        for future in pending:
            future.cancel()
        for future in done:
            try:
                samples.append(future.result())
            except Exception:
                pass  # A failed observer is explicitly reflected in coverage.
        try:
            return combine(samples, len(config['origins'])+1)
        except ValueError:
            raise APIError(503,'map_observers_unavailable') from None

    def dashboard(self):
        status = self.dashboard_workers.submit(self.node.get, "/status")
        stats = self.dashboard_workers.submit(self.node.get, "/network/stats")
        blocks = self.dashboard_workers.submit(self.node.get, "/blocks/latest?limit=10")
        mempool = self.dashboard_workers.submit(self.mempool)
        return {"status": status.result(), "stats": stats.result(),
                "blocks": blocks.result()["blocks"], "mempool": mempool.result(),
                "analytics": self.analytics(),
                "activity": self.cached("series:7", lambda:self.index.series(7), 30),
                "recent": self.index.transactions(15, 0, 7)}

    def cached(self, key, load, ttl=3):
        with self.snapshot_lock:
            entry = self.snapshots.get(key)
            if entry and time.monotonic()-entry[0] < ttl:
                return entry[1]
            event = self.inflight.get(key)
            owner = event is None
            if owner:
                event = self.inflight[key] = threading.Event()
        if not owner:
            if not event.wait(12):
                raise APIError(503,"snapshot_busy")
            with self.snapshot_lock:
                entry = self.snapshots.get(key)
            if entry and time.monotonic()-entry[0] < ttl:
                return entry[1]
            raise APIError(503,"snapshot_unavailable")
        try:
            result = load()
            with self.snapshot_lock:
                size = len(json.dumps(json_safe(result), separators=(',', ':')).encode())
                if size > MAX_RESPONSE:
                    raise APIError(413, 'response_too_large')
                self.snapshots[key] = (time.monotonic(),result,size)
                self.snapshots.move_to_end(key)
                while len(self.snapshots)>128 or sum(entry[2] for entry in self.snapshots.values()) > MAX_CACHE_BYTES:
                    self.snapshots.popitem(last=False)
            return result
        finally:
            with self.snapshot_lock:
                self.inflight.pop(key,None)
                event.set()

    def mempool(self):
        first = self.node.get("/mempool?limit=100")
        items = list(first["transactions"])
        for offset in range(100,min(first["transaction_count"],500),100):
            page = self.node.get(f"/mempool?limit=100&offset={offset}")
            if not first.get("fingerprint") or page.get("fingerprint") != first["fingerprint"]:
                items = list(first["transactions"])
                break
            items.extend(page["transactions"])
        items = list({item["txid"]:item for item in items}.values())
        return {**first,"transactions":items,"page":{"offset":0,"limit":500,"returned":len(items),"total":first["transaction_count"]}}

    def analytics(self):
        with self.lock:
            if time.monotonic() - self.cached_analytics[0] > 8:
                self.cached_analytics = (time.monotonic(), self.index.analytics())
            return self.cached_analytics[1]

    def rate(self, ip):
        now = time.monotonic()
        with self.lock:
            previous, tokens = self.rates.get(ip, (now, 30))
            tokens = min(30, tokens + (now - previous) * 5)
            self.rates[ip] = (now, max(0, tokens - 1))
            self.rates.move_to_end(ip)
            while len(self.rates) > 4096:
                self.rates.popitem(last=False)
        if tokens < 1:
            raise APIError(429, "rate_limited")

    def get(self, path, query):
        if path == '/explorer/node-map':
            if query:
                raise APIError(400, 'unsupported_parameter')
            return self.cached('node-map', self.node_map, 55)
        if path in ("/explorer/series","/explorer/transactions"):
            allowed = {"days"} if path.endswith("/series") else {"days","limit","offset","since","until"}
            if set(query)-allowed or any(len(values)!=1 for values in query.values()):
                raise APIError(400,"unsupported_parameter")
            day_text=query.get("days",["7"])[0]
            if day_text not in ("1","7","30"):
                raise APIError(400,"invalid_time_range")
            days=int(day_text)
            if path.endswith("/series"):
                return self.cached(f"series:{days}",lambda:self.index.series(days),30)
            public_route("/mempool",{key:query[key] for key in ("limit","offset") if key in query})
            stamps={}
            for name in ("since","until"):
                if name in query:
                    value=query[name][0]
                    if not value.isdecimal() or len(value)>11:
                        raise APIError(400,"invalid_time_range")
                    stamps[name]=int(value)
            limit,offset=int(query.get("limit",["25"])[0]),int(query.get("offset",["0"])[0])
            return self.cached(f"transactions:{days}:{limit}:{offset}:{stamps.get('since')}:{stamps.get('until')}",lambda:self.index.transactions(limit,offset,days,stamps.get("since"),stamps.get("until")))
        if path == "/explorer/dashboard":
            if query:
                raise APIError(400, "unsupported_parameter")
            return self.cached("dashboard", self.dashboard)
        if path == "/explorer/holders":
            public_route("/mempool", query)
            if set(query) - {"limit", "offset"}:
                raise APIError(400, "unsupported_parameter")
            limit,offset = int(query.get("limit", ["25"])[0]),int(query.get("offset", ["0"])[0])
            return self.cached(f"holders:{limit}:{offset}",lambda:self.index.holders(limit,offset))
        result = self.node.get(public_route(path, query))
        if re.fullmatch(rf"/tx/{HASH}/summary", path):
            result = self.index.enrich(result, summary=True)
        elif re.fullmatch(rf"/tx/{HASH}/inputs", path):
            summary = self.node.get(path.removesuffix("/inputs") + "/summary")
            status = self.node.get("/status") if summary.get("height") is None else None
            result = self.index.input_details(result, summary, status)
        elif re.fullmatch(rf"/block/(?:height/[0-9]{{1,12}}|hash/{HASH})/transactions", path):
            result = self.index.enrich(result)
        if path == "/network/peers":
            # Do not publish the IP addresses of private wallets/inbound peers.
            result = {key: value for key, value in result.items() if key != "known_peer_addresses"}
        return result


class Server(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    slots = threading.BoundedSemaphore(24)

    def get_request(self):
        request, address = super().get_request()
        request.settimeout(5)
        return request, address

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            try:
                request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "AthoExplorer/1"
    sys_version = ""

    def log_message(self, *args):
        pass  # No address-search histories, credentials or full URLs in logs.

    def send_json(self, status, value):
        payload = json.dumps(json_safe(value), separators=(",", ":")).encode()
        if len(payload) > MAX_RESPONSE:
            status, payload = 413, b'{"success":false,"error":"response_too_large"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        private_map = urlsplit(self.path).path == '/api/v1/explorer/node-map-share'
        self.send_header("Cache-Control", "public, max-age=2" if status == 200 and not private_map else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        origin = self.headers.get("Origin")
        if origin in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(payload)
        self.close_connection = True

    def do_GET(self):
        try:
            self.server.gateway.rate(self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip())
            url = urlsplit(self.path)
            if len(self.path) > 2048 or not url.path.startswith("/api/v1/"):
                raise APIError(404, "not_found")
            if url.path == '/api/v1/explorer/node-map-share':
                config = self.server.gateway.map_observers
                credential = self.headers.get('X-Atho-Map-Key', '')
                if not config or not hmac.compare_digest(credential.encode(), config['key'].encode()):
                    raise APIError(404,'not_found')
                if url.query:
                    raise APIError(400,'unsupported_parameter')
                data = self.server.gateway.map_share()
            else:
                data = self.server.gateway.get(url.path[len("/api/v1"):], parse_qs(url.query, keep_blank_values=True))
            self.send_json(200, {"success": True, "network_id": "atho-mainnet", "genesis_hash": self.server.gateway.node.genesis,
                                 "api_version": "v1", "data": data})
        except APIError as error:
            self.send_json(error.status, {"success": False, "error": error.code})
        except (ConnectionError, TimeoutError, BrokenPipeError):
            self.close_connection = True
        except Exception:
            self.send_json(503, {"success": False, "error": "temporarily_unavailable"})

    do_HEAD = do_GET

    def do_POST(self):
        self.send_json(405, {"success": False, "error": "read_only"})

    do_PUT = do_POST
    do_DELETE = do_POST
    do_PATCH = do_POST


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node-url", default="http://127.0.0.1:8080")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--db", type=Path, default=Path("/var/lib/atho-explorer/index.sqlite"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    node = Node(args.node_url)
    index = Index(args.db, node)
    threading.Thread(target=index.run, name="canonical-index", daemon=True).start()
    server = Server(("127.0.0.1", args.port), Handler)
    server.gateway = Gateway(node, index)
    server.serve_forever()


if __name__ == "__main__":
    main()
