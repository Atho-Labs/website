# Cloudflare Pages deployment

The public frontend is hosted on Cloudflare Pages without moving the
full node, Explorer indexer or wallet API off the existing VPS. Keep the
legacy wallet origin `https://atho.io` available: existing browser wallets belong
to that origin. The new wallet origin is `https://webwallet.atho.io`. Never
redirect a saved wallet automatically or send users to a `pages.dev` address.

## Git-connected project

- Project: `atho-website` (`https://atho-website.pages.dev`).
- Repository: `Atho-Labs/website`.
- Production branch: `main`.
- Framework preset: None.
- Build command: `bash scripts/build_cloudflare.sh`.
- Output directory: `cloudflare-dist`.
- Root directory: repository root.
- No runtime secrets, API keys or wallet secrets are needed for static hosting.

The usual commit/push to `main` triggers an
automatic deployment. Branch previews are for disposable test wallets only.
The gateway CORS policy intentionally does not authorize arbitrary preview
origins; preview network tests should use request interception or a production-
hostname browser mapping, never broadening CORS to every `pages.dev` project.

The builder uses committed Git blobs, not uncommitted files, verifies the
existing WASM/loader release hashes, enforces file-count/size limits and copies
only public paths. It emits an updated wallet asset manifest while retaining
the engine's original provenance. Wallet engine changes must still go through
the documented Rust build process; the hosting builder does not compile or
change cryptography. Missing routes return a real 404, not homepage HTML.

`_headers` replaces Apache header configuration. Narrow policies explicitly
detach earlier headers before setting replacements, preserving the wallet CSP,
no-store/no-transform, frame denial and opt-in camera permission. Education disables scripts,
API connections and camera. `_redirects` preserves directory URLs; Pages handles
extensionless HTML automatically. There are no Pages Functions or API proxies.

## Cutover and rollback

1. Deploy and test the preview before changing production DNS.
2. Attach `atho.io` and `www.atho.io` as custom domains in the Pages project.
3. Preserve mail, verification, bootstrap and other unrelated DNS records.
   Confirm DNSSEC delegation is compatible before changing nameservers.
4. Point only website records to the verified Pages target and use Cloudflare's
   assigned nameservers at the registrar. Keep HTTPS and the exact wallet origin.
5. Verify live security headers, route/404 behavior, public asset hashes, mobile
   layouts, wallet lifecycle and the existing read-only/relay API boundaries.
6. Disable IONOS automatic deployments only after Cloudflare production works.
   Retain its project/hosting and the previous DNS targets initially for rollback.

For rollback, restore the previous website DNS targets without deleting wallet
site data or changing the origin. DNS propagation may cause a transition period.
Do not cancel the domain, email or VPS. Provider deployment retention is not a
substitute for Git history and verified release artifacts.

## Checks

Production cutover on 23 December 2026: both custom domains are Active with SSL.
The website records point to `atho-website.pages.dev`; the assigned nameservers
are `randall.ns.cloudflare.com` and `walk.ns.cloudflare.com`. MX, SPF, IONOS DKIM
and DMARC records were preserved. No domain, email, hosting or VPS contract was
cancelled. Cloudflare's automatic RUM/analytics injection is disabled; do not
enable Rocket Loader, script rewriting or wallet analytics without review.

Retained rollback website targets: apex A `74.208.236.80`, www A
`74.208.236.100`, and AAAA `2607:f1c0:100f:f000::200` for both. Restore these only
as a deliberate rollback after checking the retained IONOS site is suitable.

Live checks support temporary test-only DNS overrides when a workstation still
caches the old address. They retain HTTPS certificate and hostname verification:

```sh
python3 scripts/check_cloudflare_release.py --base https://atho.io
python3 scripts/check_cloudflare_browser.py --base https://atho.io
python3 scripts/check_wallet_persistence.py --url https://atho.io/webwallet/
```

These use fresh disposable profiles, never the operator's open browser wallet.

```sh
bash scripts/build_cloudflare.sh
```

Production browser checks: `check_wallet_education.py --url https://atho.io`,
`check_wallet_scanner.py --url https://atho.io/webwallet/`, plus the wallet and
Explorer regression scripts. Never use funded wallets or real recovery phrases
for preview tests. A successful static deployment does not validate a real send.

## App subdomains (December 2026)

- `explorer.atho.io`: the existing Explorer, at `/`, and its network view at `/network/`.
- `webwallet.atho.io`: the existing client-side wallet, at `/`.
- Both are custom domains of the same Git-connected Pages project. Their
  proxied CNAMEs point to `atho-website.pages.dev`; the apex/www records stay intact.
- `swap.atho.io` has no hosting destination and is not published yet.

The three zone URL Rewrite Rules in `subdomain-rewrites.json` select existing
static app files without a Worker, API proxy, extra runtime bill or duplicate
wallet engine. They preserve queries. `_headers` explicitly protects the entire
wallet hostname; education keeps its script-free policy. The rules are managed
in Cloudflare, not `_redirects`, which cannot select an incoming hostname.
The Pages release and zone rules must be backed up/reviewed together.

`subdomain-redirects.json` records the old Explorer and typo-path redirects.
Enable them only after the new HTTPS pages, API CORS and browser checks pass.
Specific network/index paths normalize before broad descendant redirects.
Queries are preserved. Browser fragments are not sent to the edge; normal
Location redirects retain them when no replacement fragment is supplied.
The apex homepage, mail and node DNS records are unchanged.

The old wallet page is deliberately **not** an HTTP redirect. It first opens
its original IndexedDB via the existing wallet engine and inventories **both**
networks. Empty inventories navigate to the new hostname, keeping the query and
fragment. Saved wallets continue at the original origin with an explanatory
link. An unreadable inventory produces the existing error instead of a redirect.
`https://atho.io/webwallet/?legacy=1` always retains original-origin access.
The new wallet prominently links back to saved old-origin wallets. No vault,
password, seed or pending transaction is copied across origins. An already open
old wallet tab is not remotely moved. Users switching origins must explicitly
restore from their own recovery material and separately reconcile pending sends.

The four Caddy gateways have an exact-origin compatibility bridge for the new
hostnames. `scripts/deploy_subdomain_cors.py` validates all candidates, then
`--apply` performs atomic configuration installation and graceful Caddy reloads
with backups under `/var/backups/atho-app-subdomains-*`. It checks that all
Caddy/node/gateway PIDs stay unchanged. The bridge translates only each specific
allowed app origin upstream and restores the precise response origin. Unknown
origins remain denied; the Explorer origin cannot use wallet POST/OPTIONS.
Python gateway allowlists also include the new trusted origins for future
normal service upgrades. This migration does not require a node or gateway restart.

Rollback: disable only the new redirect/rewrite rules, restore the prior Pages
deployment and, if necessary, the Caddy configuration backup with a validated
graceful reload. Keep the original wallet URL and storage available throughout.
Do not clear browser storage or remove the old origin. No deployment can promise
uninterrupted operation during an unrelated provider/network outage.

Checks: `scripts/test_subdomain_migration.mjs`, the existing site build gates,
and `scripts/check_subdomain_release.py` (isolated disposable profiles, read-only
API calls and dummy wallet metadata only; no funded wallet or real transaction).

The original wallet card (`webwallet-share-card-v001.png`) and Explorer/network
card (`network-share-card.png?v=1`) remain available at their existing URLs.
The v002 public card files retain the exact same bytes and artwork, with fresh
URLs on each app hostname. Only those two PNG paths permit cross-origin image
embedding and immutable public caching; wallet pages/engines keep their strict
origin and no-store policies. Canonical/og:url metadata uses the new hostname; Open Graph and
Twitter metadata is present in static HTML for crawlers that do not run scripts.
`scripts/check_subdomain_http.py` verifies the image digests, crawler responses,
redirect destinations/query preservation, legacy access and 404 behavior.
The initial 302 rules are verified before promotion to permanent 301 redirects.
Live browser qualification also checks original-origin dummy metadata in both
mainnet and testnet; no funded wallet or real send is part of these checks.

On this workstation, run browser checks inside a memory-limited user scope to
keep desktop applications responsive, for example:

```sh
systemd-run --user --scope --quiet -p MemoryMax=900M -p MemorySwapMax=0 -p CPUQuota=100% timeout 180s python3 scripts/check_subdomain_release.py --quick
```

## Social preview compatibility follow-up

The new hostnames and their HTTPS endpoints work directly. Requests using
Twitter, Facebook, Discord and Slack crawler user-agent strings are checked for
HTML metadata, image MIME/dimensions and readable image bodies. Such a request
is a compatibility test from this workstation, not proof that a provider has
rendered a preview or that every provider DNS/preview cache has expired.

The versioned v002 artwork uses the same original image bytes. Static Open
Graph fields include secure image URL, type, dimensions and alternative text;
Twitter fields include the same image and alternative text. Share images use
the app's own hostname and permit cross-origin embedding on those PNG paths
only. Existing image URLs remain available for older cached pages. A provider
may continue displaying its cached previous card until it fetches the URL again;
the site cannot force deletion of another service's preview or DNS cache.

Wrong-app Explorer paths on the wallet hostname redirect to the Explorer,
preserving queries. Wallet-prefix URLs on the wallet hostname normalize to its
root, keeping the **same IndexedDB origin**. A wallet opened under the Explorer
hostname is handled by the existing client-side inventory rule: empty inventories
move to the canonical wallet, while any saved inventory retains recovery access
on the original origin. It must never receive a blanket cross-origin HTTP
redirect that could hide saved keys. No gateway, node, TLS, DNS or bot-protection
settings need changing for this follow-up.

## Shared-link hostname compatibility

`www.explorer.atho.io` and `www.webwallet.atho.io` are explicit Pages custom
hostnames with proxied CNAMEs to `atho-website.pages.dev`. Each needs its own
Pages certificate validation; adding DNS alone is insufficient. The two exact
hostname rules in `subdomain-redirects.json` send HTTP and HTTPS navigation to
the corresponding HTTPS canonical origin, preserving paths and queries. The
`/.well-known/` subtree is excluded so certificate validation and renewal can
reach Pages. These aliases never host a second wallet inventory.

Canonical app roots remain `https://explorer.atho.io/` and
`https://webwallet.atho.io/`. Both `atho.io` and `www.atho.io` legacy Explorer
paths remain supported. Legacy wallet pages retain their existing storage-aware
migration behavior. No broad wildcard hostname, gateway origin or security
policy was added. Arbitrary misspellings are not supported domains.

A hostname returning NXDOMAIN cannot deliver an HTML redirect: DNS and HTTPS
must work before redirect rules can run. Resolvers and apps may retain an older
negative response after a new hostname is created. Verify authoritative records,
independent public resolvers, certificate hostname verification and the final
navigation chain separately. A successful HTTP check with a Twitter user-agent
is not a reproduction of the X in-app browser.

## In-app protocol compatibility investigation (30 December 2026)

Users reported an HTTP/HTTPS communication error in X and ChatGPT. Local
HTTP/1.1 and HTTP/2 requests, including compressed responses and the www HTTPS
redirects, succeeded. This does not reproduce the affected app/device error.
Zone HTTP/3 was changed from on to off as a reversible compatibility trial;
HTTP/2 and HTTPS remain enabled, with SSL strict unchanged. Restore HTTP/3 only
after retesting the affected apps. Early Hints and Rocket Loader were already
off in zone settings and were not changed. No bot or wallet access policy was
weakened. The cause of the reported app failure remains unconfirmed.

Wallet path and hostname policies overlap after the root rewrite. Explicitly
detach Cache-Control, COOP and CORP before assigning them so responses contain
one value for each policy. Their no-store/no-transform and same-origin values
are retained. This removes observed duplication; it is not proof that duplicate
headers caused either app's error.
