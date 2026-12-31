# Atho web wallet — Beta v0.01

Browser UI release: **Beta v0.01**. This is separate from the node/protocol
version. Diagnostic exports include this public UI version, but no wallet
identifiers or secrets. Wallet-picker regressions include switching between two
wallets and confirming that optional status elements never render as `null`.

Open `http://127.0.0.1:8083/webwallet/` after running:

```sh
python3 server/web_wallet_preview.py
```

The ordinary `python3 runweb.py` launcher also includes the same restricted
wallet gateway on its selected loopback port (normally 8081). Restart older
running preview processes after updating. A generic static HTTP server cannot
serve wallet API requests: its HTML 404 must not be treated as a network outage.
This condition is now reported separately as a missing preview gateway.
The preview is tested locally on Python 3.12 and on the VPS's Python 3.14.
The retained IONOS CI pins Python 3.14. Cloudflare's Git-connected build runs
the gateway regression suite before publishing; see
[`hosting/cloudflare/README.md`](../hosting/cloudflare/README.md). Explicit
`--cache` / `--no-cache` flags avoid Python 3.14's rejection of the old negative
BooleanOptionalAction declaration.

Local preview defaults to a mainnet node at `http://127.0.0.1:8080`, optionally
reached through a private SSH tunnel. Public testnet is offline and has no fallback
to mainnet. An explicitly configured loopback private testnet remains available
with `python3 server/web_wallet_preview.py --testnet http://127.0.0.1:8080`.
No arbitrary browser-selected proxy hosts are accepted. TLS verification is never
disabled. Wallet secrets stay in the browser. The separate Explorer gateway
remains read-only. These preview scripts do not deploy or push changes.

## Included

### Hosted mainnet gateways

On `atho.io`, `www.atho.io` and `webwallet.atho.io`, transport uses the four fixed HTTPS origins in
[`mainnet-network.mjs`](../assets/js/mainnet-network.mjs). Safe reads fail over;
uncertain transaction broadcasts are never automatically replayed. Other local preview origins retain
the same-origin preview route. The production API-only service binds loopback
8091 behind Caddy and forwards only allowlisted requests to the VPS's loopback
mainnet node on 8080. No public cleartext upstream is used by this service.
Explicit CORS allows the three exact Atho wallet origins; other origins cannot submit
POST requests. There is no server key storage, signing or administrative API.
Admission is conservatively bounded to four concurrent upstream calls and
40 requests/second shared across this gateway; this is not an unlimited-load SLA.
The node RPC and raw HTTP listener remain loopback-only. Public testnet is
offline and fails closed. `scripts/check_mainnet_transport.py`
checks HTTPS, network identity, capability and rejection boundaries without
broadcasting any transaction. A funded end-to-end send remains a release check.

Network recovery distinguishes missing API routing, idle TCP disconnects,
temporary outages, stale chain data and unavailable networks. An expired idle
connection is retried once on a fresh socket for idempotent reads, within the
original timeout; broadcasts are never automatically replayed. Initial identity
reads run concurrently and header batches use the existing 512-header verified
engine limit, roughly halving round trips versus the previous 256-header batches.
No signature, proof, freshness or network-isolation checks were removed.

The social card is `assets/media/webwallet-share-card-v001.png`, linked in the
page's Open Graph and X/Twitter tags. It is not used inside the wallet UI.

- Create canonical 12-word Atho wallets; import 12-, 24- or 48-word recovery
  phrases. An optional original seed passphrase is distinct from the vault password.
- Both Lattice/Falcon-512 and Hash/SLH-DSA-SHAKE-128s ownership profiles, using
  the canonical Rust wallet compiled to WASM, not a JavaScript crypto port.
- A recovery-word confirmation quiz before a newly created wallet is saved.
- A required setup acknowledgment links to `/webwallet/education/`. This static,
  script-free guide covers small-balance use, browser hygiene, backups, payment
  verification, service/privacy limits and incident recovery. It is education,
  not proof that someone read it or a substitute for wallet security controls.
- Shared website headers block framing and plugin objects, suppress referrers,
  and enable HSTS without preloading or including unrelated subdomains. The
  wallet retains its stronger CSP and opt-in camera policy; the education page
  forbids scripts, workers, API connections and camera access entirely.
- API parsing rejects duplicate JSON fields and non-finite numbers. The browser
  rejects malformed data and oversized advertised/streamed replies, backs off
  for rate limits and never automatically repeats an ambiguous broadcast.
- Encrypted IndexedDB storage and downloadable encrypted backups. Argon2id
  v19 uses 64 MiB, three passes and one lane; AES-256-GCM uses a fresh OS-backed
  nonce and authenticates wallet/network/KDF metadata. Minimum password length
  is eight characters; recommend a substantially longer unique password.
- Receive addresses, address checks, payment URIs, logo-free high-error-
  correction QR codes, 1200px PNG saving, native sharing where supported,
  clipboard fallback and opt-in camera scanning. Native BarcodeDetector has a
  pinned local jsQR fallback; PNG/JPEG/WebP QR files can also be decoded locally.
  Camera requires HTTPS/localhost, browser support and permission. No microphone
  or frame upload. Closing/hiding stops the camera; late permission grants are
  stopped. QR payloads are bounded and allowlisted, then canonically validated
  for the active network before filling a recipient. No QR can approve/sign,
  navigate or change settings. Existing amount and manual review are preserved.
  Restricted browsers can always paste an address. Contact/report links are in
  the footer and Settings (including the mobile wallet).
- Amount-first Send, exact eight-decimal integer arithmetic, Max with fees
  included, explicit recipient/fee/debit review, and automatic profile-aware
  partitioning. Each individual transaction remains single-profile.
- Signed parts stay below 60,000 raw bytes to fit the public API's 128 KiB JSON
  request cap, without changing consensus transaction/block limits. At most
  32 independent parts are allowed per payment. Multi-part sends are not atomic.
- A signed encrypted outbox and updated change counters are committed in one
  IndexedDB transaction **before** any broadcast. Retry checks transaction IDs
  and reuses the same signed bytes rather than creating a replacement payment.
  Check status only clears completed payments without relaying; outages and
  unknown transactions never erase signed bytes. Native string-form API errors
  are preserved by the gateway, including the normal first-send `not_found`.
  Ordinary verified chain extensions keep an approved review while inputs are
  rechecked at the current tip; reorgs/spent inputs require a fresh review.
- Exclusive cross-tab signing locks, inactivity locking, one-minute background
  locking, reauthentication for secret reveal/password changes and separate
  network-scoped vaults. Public header/proof caches contain no keys.

## Address limits and balance coverage

New receive and change addresses are capped at index 99 **per profile and
branch**. Recovery lookup/scans may inspect indexes 0–4999 without raising that
generation cap. New wallets begin with just index 0 per profile; imported wallets
start with a five-address gap on receive and change branches for their selected
profiles. Activity expands discovery as needed. Settings offers bounded recovery
scans. Displayed balances cover discovered/scanned addresses, not an impossible
guarantee of all undiscovered higher indexes in an arbitrary native wallet.
Recovered high-index outputs can be spent if the wallet can construct a valid
payment within its browser inventory, part and change-generation limits.

Browser bounds: 250,000 headers, 4096 unspent outputs/history candidates,
32 MiB in-memory transaction proofs and an 8 MiB/128-entry persisted public
proof cache. Use a native wallet for inventories beyond these bounds.
The current preview header ceiling is roughly 101 days at the 35-second target.
Long-chain storage/checkpoint design needs further work before this preview
can serve as a permanent, unrestricted browser-wallet release.

## What the light client verifies

The engine anchors each network to the core's hard-coded genesis. It verifies
canonical headers, parent links, height, network identity, versions, founder
commitments, timestamps, target transitions, proof of work and cumulative work.
Confirmed outputs require transaction **and witness** Merkle inclusion proofs
against those headers. Owner scripts and exact amounts must match the proved
transaction. Core maturity rules and a six-confirmation wallet spending policy
are applied locally. Pending history is indexed endpoint information and is
not presented as verified spendable balance.

An inclusion proof does **not** prove an output remains unspent. Current UTXO
state, complete history, mempool state and availability still depend on the
configured endpoint. Failover improves availability; it is not independent
quorum verification of unspent state or history completeness. The UI
discloses these trust limits. Stale/unavailable/wrong-network responses pause
sending; they do not fall back to unverified balances.

## Browser security boundaries

### Optional separate send passphrase

Creation/import can enable send protection on the password step. Existing wallets
can enable, change or explicitly disable it in Settings → Send protection. Use a
different strong passphrase of at least 12 characters, preferably several random
words. This is a second local encryption layer, **not two-factor authentication**.
There is no automatic wallet wipe and no claim of a tamper-proof retry counter.

The normal Argon2id/AES-256-GCM vault contains public viewing state and an inner
encrypted signing payload. The inner payload has its own random salt, nonce,
Argon2id-derived key and authenticated `signer` purpose/wallet/network metadata.
The recovery phrase and original seed passphrase are not stored in the decrypted
viewing state. A protected viewing session has no live `Wallet` signer. Each
authorized operation reconstructs it temporarily and drops it on success/error;
private signing keys and the send passphrase are not cached between operations.
Browser/JavaScript memory-erasure guarantees remain limited as described below.

Preparation also needs private derivation, so protected sends request the send
passphrase before preparation and again for final signing. It is also required
for new/uncached address derivation, extended recovery, recovery-phrase reveal,
password changes and opening a saved outbox. Existing receiving addresses and
ordinary synchronization use an authenticated public-address catalogue without
the send secret. A small discovery gap is cached; if activity extends beyond it,
Settings → Unlock address discovery authorizes a bounded larger scan. Input and
change paths are re-derived against the real signer rather than trusting the
public catalogue for signing. Generation/recovery bounds are unchanged.

Wrong send passphrases cause a best-effort worker-session cooldown: 10 seconds,
then doubling up to five minutes. Reloading resets that convenience limiter, but
does not decrypt or remove the inner layer. Browser tampering can bypass UI
limits; the strong passphrase and authenticated encryption are the real barrier.
Both passwords must be kept separately. Forgotten send passphrases require the
offline mnemonic and any original seed passphrase; Atho cannot reset them.
Old backups retain their old passwords/protection, so enabling protection does
not retroactively protect an older unprotected backup. Download a fresh encrypted
backup after changes. Backups are bounded to 9 MiB, including the encrypted
public-address catalogue; signing payloads and KDF parameters have tighter bounds.

The unlocked Refresh wallet icon updates balances/activity in the existing worker
without asking for the vault password. It cannot extend an expired session,
interrupt signing or invalidate an active payment review. Browser reload, tab
navigation/restoration, inactivity and background locking retain their existing
lock behavior. Desktop headers are transparent; the compact mobile header stays
unchanged.

### Browser storage and recovery

Your wallet. Your keys. Your recovery phrase. The encrypted vault belongs to
this website origin and browser profile, not an Atho account or IP address.
Normal locking, reloading, cache-only clearing and browser restarts retain the
saved vault; reopening always requires unlocking. The wallet requests persistent
storage where supported to reduce automatic eviction. Browsers may decline it,
and it never prevents deliberate deletion of site data. Private browsing, profile
removal, and history-cleaning options that also clear site data can remove the
wallet. Keep the recovery phrase offline and an encrypted backup separately.
Atho cannot recover either your phrase or your password.

Critical vault/outbox writes request strict IndexedDB durability where supported,
wait for transaction completion and verify readback before permitting relay.
The signed outbox and wallet counters commit atomically. Quota failures stop the
operation; deleting an active vault locks the wallet rather than silently
recreating it. Cache-only deletion and site-data deletion are intentionally
different cases. No browser storage API guarantees survival of disk failure,
process crashes during an uncommitted operation or explicit data removal.

An online wallet is **not air-gapped**. Local signing keeps secrets out of API
requests, but the website, browser and device remain part of its trust boundary.
The crypto library obtains browser cryptographic randomness and fails closed if
that facility is unavailable; there is no weak-randomness key-generation fallback.
Inactivity is checked before processing user input as well as on timers, so a
delayed timer after computer sleep cannot extend an expired unlocked session.

Secrets remain in the browser, with signing/KDF work isolated in a worker.
Public network requests contain addresses, snapshot tokens, outpoints or signed
transactions, never recovery words/passwords/private keys. No third-party
scripts, fonts, analytics or remote cryptographic services are used.

The preview server applies a restrictive CSP, no framing, no-referrer,
no-store, same-origin resource/opener policies and an explicit allowlist of
public-data and signed-relay routes. Its loopback upstream is fixed by the
operator. Administrative, mining and arbitrary RPC routes are not proxied.
Requests/responses, concurrency, batches and timeouts are bounded; address and
payment request logs are disabled.

These controls do not protect an unlocked wallet from a compromised website,
same-origin application, malicious extension, OS malware or hostile device.
JavaScript/WASM memory cannot be guaranteed securely erased. Browser storage
can be evicted. Keep an offline recovery phrase; use a verified native/offline
or hardware-backed workflow for substantial holdings. Locking/closing a tab
cannot retract a transaction already broadcast. A saved outbox can be resumed
after unlocking; unsaved work is canceled rather than silently continued.

## Rebuild and test

The website and `Atho-Alpha-main` checkouts must be sibling directories.
The core's `atho-wallet` native feature remains enabled by default; the browser
build excludes native RPC, filesystem persistence and PSAT modules. Signing
remains canonical and runs sequentially inside the browser worker, without
requiring SharedArrayBuffer or weakening any algorithm/security parameters.

```sh
rustup target add wasm32-unknown-unknown
# Install the CLI matching engine/Cargo.lock, currently 0.2.118.
cargo install wasm-bindgen-cli --version 0.2.118 --locked
nice -n 15 python3 scripts/build_web_wallet.py
nice -n 15 cargo test --manifest-path webwallet/engine/Cargo.toml --locked -j1 --lib -- --test-threads=1
python3 scripts/test_web_wallet_gateway.py
# With a local preview already running, Playwright and Chrome installed:
python3 scripts/check_web_wallet.py
python3 scripts/check_wallet_storage.py
python3 scripts/check_wallet_persistence.py
python3 scripts/check_wallet_send_state.py
python3 scripts/check_wallet_rng.py
python3 scripts/check_wallet_refresh.py
python3 scripts/check_wallet_send_protection.py
python3 scripts/check_wallet_protected_send_ui.py
```

The build records the core commit, dirty-worktree flag, toolchain version and
SHA-256 hashes in `build-manifest.json`. These hashes identify artifacts; they
are not a substitute for authenticated releases or an independent review.
Keep build artifacts/current source together. Do not publish native sources,
targets, development scripts or local server configuration as static assets.

Local checks completed: 21 engine tests (including protected viewing/signing,
passphrase rotation/disable, both-profile Max, an
800-input Hash sweep, self-send/change accounting, at-rest round trips and
generation/recovery boundaries), four gateway test groups, and four native
wallet regression cases covering the transport cap, dust-boundary fees,
both-profile sweeps and consensus validation of grouped signatures. Browser
checks cover creation/confirmation, encrypted persistence, bad-password
rejection, reopening, cross-tab exclusion, QR rendering and layouts at
320/390/768/1440 pixels. The send-screen browser fixture tests UI behavior
only; it is explicitly not a funded network-send test.

## Remaining release checks

Before exposing a live mainnet wallet:
configure the separate mainnet gateway and repeat HTTPS/header checks,
replace the preview's finite header-history ceiling with a reviewed long-chain
storage design,
review the full same-origin website boundary, authenticate the WASM/source
release, independently review the implementation and exercise funded end-to-
end sends on disposable testnet wallets across target browsers/devices. Test
partial multi-part acceptance, offline/reconnect, quota failure and reorg
recovery. Local unit/browser smoke tests do not certify production security.

## Onboarding and interface

### Connection status and Send

The compact connection indicator lives at the upper-right of the wallet account
toolbar, on all unlocked screens. Click it for verified block, last check,
spendable balance and the exact payment restriction. Mobile navigation is fixed
at the bottom with safe-area spacing; desktop uses a compact segmented control.

Send opens the amount screen even when no spendable funds are available. Opening
this screen is not signing permission: amount progression and preparation both
check the current verified balance, freshness, relay support and saved outbox.
Zero funds, pending/maturing funds, a stale snapshot or an interrupted connection
give an explicit reason before expensive preparation. The Rust verifier/builder
and final input checks remain authoritative; no spend policy was relaxed.

Periodic synchronization cannot reject an otherwise valid payment preparation:
the action waits for the read, then re-checks current readiness. Duplicate queued
taps are ignored; changing screen or locking cancels the queued action. Snapshot
age updates the indicator without rerendering forms or resetting inactivity.
Pending includes incoming unconfirmed activity plus verified confirmed funds
awaiting the six-confirmation policy or coinbase maturity, without counting
immature funds twice. Spendable and nonspendable amounts remain separate.
The gateway limits expensive signed-transaction checks to one of its four
upstream slots, reserving capacity for reads during large preflights.

`python3 scripts/check_wallet_send_state.py` exercises zero, funded, relay-off,
outbox, stale, aged and offline states using a synthetic worker. It also covers
a double-tapped Review during an in-flight refresh and responsive top-right
status/mobile navigation. This is not a funded send test.

The first visit offers Create or Import before any form. Creation is fixed to
12 words and both profiles, with one initial receive address per profile and no
pre-generated change addresses. Empty new wallets scan just those two public
addresses; activity expands discovery as needed. Password protection is a separate
step, followed by an enforced offline-backup quiz. Imports retain support for
12/24/48 words and an optional original seed passphrase. Import scope can be both
profiles, Lattice only, or Hash only, and is authenticated inside the encrypted
payload. Older vaults without scope metadata remain dual-profile.

Wallet avatars are deterministic SVG identicons derived only from the public
local wallet ID. They require no image downloads or persistent bitmap cache.
Diagnostics keeps at most five fixed event categories, selected network and UTC
timestamps in tab memory. Copy/download is explicit; logs never include raw
errors, wallet names/IDs, addresses, amounts, transaction IDs or secrets.

Browser-selected native TCP peers are not supported: browser APIs cannot speak
native Atho P2P. Keep node/bootstrap peers in the gateway's full-node configuration.
The preview intentionally exposes neither arbitrary-host proxying nor node RPC
password fields. A custom HTTPS/WSS gateway feature requires a separate transport,
CORS/CSP, identity and credential design; it is not claimed to be implemented.

## Connection resilience

The gateway keeps a healthy upstream preferred, reuses bounded idle HTTP
connections exclusively, and cools down failed, wrong-network or unsynchronized
endpoints. An ambiguous broadcast is not automatically sent to another endpoint;
the encrypted outbox must be reconciled by transaction ID. Read-only requests use
bounded retries with jitter. Signed preflight/broadcast deadlines scale with raw
transaction size, matching the mobile wallet's approach within the web size cap.

Interrupted header downloads replay their verified, uncommitted prefix before
resuming. Normal updates reuse the committed chain rather than starting over.
Public QR formatting remains available while synchronization awaits network I/O.
Background reads do not disable the whole interface. Foreground polling is eight
seconds; outages back off to thirty seconds and hidden/offline tabs avoid polls.

Green **Synced** means a complete fresh verified snapshot. **Reconnecting** retains
the last verified balance and blocks sending. **Waiting for blocks** means the
endpoint responded but its chain tip is older than the ten-minute safety window;
it is not fixed by disabling certificate checks or weakening validation.

Additional local regressions (no funded payments):

```sh
python3 scripts/test_wallet_network.py
python3 scripts/check_wallet_transport.py
python3 scripts/check_wallet_resume.py
```

The seven gateway resilience tests exercise failover, wrong-network rejection,
unsynchronized endpoints, connection reuse, circuit cooldown, ambiguous broadcasts
and fixed-host configuration. Browser transport fixtures cover bounded retry,
abort normalization, invalid identities/JSON and response limits. The synthetic
worker regression covers an interrupted header prefix and concurrent public QR;
it is a control-flow fixture, not a substitute for native cryptographic tests.

Storage regressions use a disposable unfunded wallet in a real Chrome disk
profile: lock/reload, cache-only deletion, browser-process restart, deliberate
site-data deletion while unlocked, and same-address recovery from both the
encrypted backup and mnemonic. Isolated IndexedDB fixtures cover atomic rollback
on quota failure, readback, deletion guards, database-handle reopening and denied
or unsupported persistence. A worker fixture disables the browser crypto RNG
and confirms initialization fails instead of selecting a weak fallback.

Send UI fixtures exercise six readiness blockers, double-tap deduplication,
locking during queued preparation and expiry before the first post-sleep click.
Mobile checks cover 320–430 px phone widths, plus tablet and desktop layouts,
including receive/import/review overflow and retained keyboard focus indicators.
These are Chromium viewport checks, not certification of Safari/iOS, actual OS
lock events, arbitrary VPNs or every browser/storage failure. Funded live relay
and physical-device/browser compatibility remain separate release checks.


The preferred address is https://webwallet.atho.io/. Existing saved wallets remain at https://atho.io/webwallet/?legacy=1. Cross-origin browser storage never migrates automatically; the new app links back to the original origin. See hosting/cloudflare/README.md for the migration and rollback rules.
