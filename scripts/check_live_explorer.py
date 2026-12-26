#!/usr/bin/env python3
"""Read-only integration checks against the private local explorer tunnel."""
import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server.explorer_gateway import GENESIS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8090/api/v1')
    args = parser.parse_args()
    def get(path):
        with urlopen(args.base + path, timeout=20) as response:
            envelope = json.load(response)
        assert envelope['success'] and envelope['network_id'] == 'atho-mainnet'
        assert envelope['genesis_hash'] == GENESIS
        return envelope['data']
    data = get('/explorer/dashboard')
    status, stats, analytics = data['status'], data['stats'], data['analytics']
    assert stats['target_block_time_seconds'] == 35
    assert stats['blocks_per_year'] == 900820
    assert int(stats['current_block_reward_atoms']) >= 0
    assert analytics['height'] >= 0 and not analytics.get('error')
    assert sum(analytics['profiles'].values()) <= stats['total_transactions']
    assert get('/block/height/0/summary')['hash'] == GENESIS
    latest = data['blocks'][0]
    block = get(f"/block/height/{latest['height']}/summary")
    assert block['hash'] == latest['hash']
    transactions = get(f"/block/height/{latest['height']}/transactions?limit=25")['transactions']
    txid = transactions[0]['txid']
    summary = get('/tx/' + txid + '/summary')
    assert summary['transaction']['txid'] == txid
    assert get('/tx/' + txid + '/status')['canonical']
    outputs = get('/tx/' + txid + '/outputs?limit=25')['items']
    assert outputs
    get('/tx/' + txid + '/proof')
    address = outputs[0].get('address_hint')
    if address:
        info = get('/address/' + address + '?limit=25')
        assert info['address'] == address
        assert int(info['balance_atoms']) >= 0
        get('/address/' + address + '/utxos?limit=25')
    assert 'known_peer_addresses' not in get('/network/peers')
    holders=get('/explorer/holders?limit=25')
    distribution=holders['distribution']
    assert sum(g['count'] for g in distribution['groups'])==distribution['total_addresses']
    assert sum(int(g['balance_atoms']) for g in distribution['groups'])==int(distribution['total_balance_atoms'])
    assert sum(int(row['balance_atoms']) for row in holders['items'])<=int(distribution['total_balance_atoms'])
    for days in (1,7,30):
        series=get(f'/explorer/series?days={days}')
        assert series['end']-series['start']==days*86400 and len(series['points'])<=181
        assert all(a['end']==b['timestamp'] for a,b in zip(series['points'],series['points'][1:]))
    recent=get('/explorer/transactions?days=7&limit=25')
    assert recent['end']-recent['start']==7*86400
    assert all(recent['start']<=tx['timestamp']<recent['end'] for tx in recent['items'])
    for path, method, code in [('/wallet','GET',404),('/status','POST',405),('/mempool?limit=101','GET',400)]:
        try:
            urlopen(Request(args.base+path, method=method), timeout=10)
            raise AssertionError('Unexpected successful private/malformed request')
        except HTTPError as error:
            assert error.code == code, (path, error.code)
    print(json.dumps(dict(result='PASS',node_height=status['height'],peers=status['peer_count'],
                          chain_synced=status['chain_synced'],analytics_height=analytics['height'],
                          index_error=analytics.get('error'),sample_tx=txid)))


if __name__ == '__main__':main()
