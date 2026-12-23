# Cloudflare Pages deployment

The public frontend is hosted on Cloudflare Pages without moving the
full node, Explorer indexer or wallet API off the existing VPS. Keep the
production origin exactly `https://atho.io`: browser wallets belong to that
origin. Do not redirect wallet users to `www` or a `pages.dev` address.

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
