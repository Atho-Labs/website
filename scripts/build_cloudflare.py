#!/usr/bin/env python3
"""Build a public-only Cloudflare Pages bundle from the committed revision.

No node sources, credentials, development files or uncommitted edits are copied.
The checked-in WASM is reused only after its existing release hash is verified.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'cloudflare-dist'
ROOT_FILES = {
    'index.html', 'contact.html', 'docs.html', 'whitepaper.html', 'join.html',
    'networks.html', 'roadmap.html', 'simulator.html', 'favicon.ico',
    'robots.txt', 'sitemap.xml', '404.html', 'wallet-guide.html', 'releases.html',
    'public-node.html',
}
SUFFIXES = {'.html', '.css', '.js', '.mjs', '.wasm', '.json', '.svg', '.png',
            '.jpg', '.jpeg', '.webp', '.gif', '.ico', '.pdf', '.txt', '.woff',
            '.woff2', '.ttf', '.xml', '.webmanifest'}


def public_path(name):
    path = PurePosixPath(name)
    if any(part.startswith('.') for part in path.parts):
        return False
    if name in ROOT_FILES:
        return True
    if name.startswith(('assets/docs/', 'assets/media/docs/', 'webwallet/engine/')):
        return False
    return (name.startswith(('assets/', 'explore/', 'webwallet/'))
            and path.suffix.lower() in SUFFIXES
            and path.name not in {'README.md', 'build-manifest.json'})


def committed(name):
    return subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT)


def build():
    if OUT.is_symlink():
        raise SystemExit('Refusing a symlink output directory')
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    manifest = json.loads(committed('webwallet/build-manifest.json'))
    entries = subprocess.check_output(['git', 'ls-tree', '-rz', 'HEAD'], cwd=ROOT)
    for entry in entries.split(b'\0'):
        if not entry:
            continue
        info, raw_name = entry.split(b'\t', 1)
        name = raw_name.decode()
        if not public_path(name):
            continue
        if info.split()[0] not in {b'100644', b'100755'}:
            raise SystemExit('Non-regular public asset: ' + name)
        data = committed(name)
        if len(data) > 25 * 1024 * 1024:
            raise SystemExit('Cloudflare single-file limit exceeded: ' + name)
        if name.startswith('webwallet/assets/engine/'):
            expected = manifest['sha256'].get(name)
            if expected != hashlib.sha256(data).hexdigest():
                raise SystemExit('Wallet engine differs from its release manifest: ' + name)
        dest = OUT / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    for name in ('_headers', '_redirects'):
        (OUT / name).write_bytes(committed('hosting/cloudflare/' + name))
    # Preserve the original engine/core provenance and separately identify the
    # committed website revision and all currently served wallet assets.
    manifest['engine_source_sha256'] = manifest.pop('sha256')
    manifest['website_commit'] = subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    manifest['hosting'] = 'cloudflare-pages'
    manifest['sha256'] = {
        str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((OUT / 'webwallet').rglob('*')) if p.is_file()
    }
    (OUT / 'webwallet/build-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    # A real 404 disables Pages' default SPA fallback, keeping missing API and
    # private/development routes from silently returning homepage HTML.
    if not (OUT / '404.html').is_file():
        raise SystemExit('A real 404 page is required')
    files = [p for p in OUT.rglob('*') if p.is_file()]
    if len(files) > 20_000:
        raise SystemExit('Cloudflare file-count limit exceeded')
    print(f'Cloudflare bundle: {len(files)} files, {sum(p.stat().st_size for p in files):,} bytes')
    print('Committed source only; no backend or engine source. Nothing deployed.')


if __name__ == '__main__':
    build()
