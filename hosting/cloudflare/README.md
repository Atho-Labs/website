# Cloudflare Pages deployment

The public frontend can be hosted on Cloudflare Pages without moving the
full node, Explorer indexer or wallet API off the existing VPS. Keep the
production origin exactly `https://atho.io`: browser wallets belong to that
origin. Do not redirect wallet users to `www` or a `pages.dev` address.

## Git-connected project

- Repository: `Atho-Labs/website`.
- Production branch: `main`.
- Framework preset: None.
- Build command: `python3 scripts/build_cloudflare.py`.
- Output directory: `cloudflare-dist`.
- Root directory: repository root.
- No runtime secrets, API keys or wallet secrets are needed for static hosting.

Once the project is connected, the usual commit/push to `main` triggers an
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
no-store, frame denial and opt-in camera permission. Education disables scripts,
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

```sh
python3 scripts/build_cloudflare.py
python3 scripts/test_cloudflare_bundle.py
python3 -m unittest discover -s server -q
python3 scripts/test_wallet_network.py
```

Production browser checks: `check_wallet_education.py --url https://atho.io`,
`check_wallet_scanner.py --url https://atho.io/webwallet/`, plus the wallet and
Explorer regression scripts. Never use funded wallets or real recovery phrases
for preview tests. A successful static deployment does not validate a real send.
