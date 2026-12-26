#!/usr/bin/env python3
"""Build the canonical Rust wallet for the browser. Never deploys or pushes.

Requires sibling Atho-Alpha-main checkout, Rust wasm32-unknown-unknown target,
and wasm-bindgen-cli exactly matching the committed engine lockfile.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'webwallet/engine'
CORE = ROOT.parent / 'Atho-Alpha-main'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wasm-bindgen', default=shutil.which('wasm-bindgen'))
    args = parser.parse_args()
    if not args.wasm_bindgen:
        parser.error('Install wasm-bindgen-cli 0.2.118, or supply --wasm-bindgen /absolute/path')
    if not (CORE / 'crates/atho-wallet/Cargo.toml').is_file():
        parser.error('Place the canonical Atho-Alpha-main checkout beside this website checkout')
    lock = tomllib.loads((ENGINE / 'Cargo.lock').read_text())
    version = next(p['version'] for p in lock['package'] if p['name'] == 'wasm-bindgen')
    actual = subprocess.check_output([args.wasm_bindgen, '--version'], text=True).strip()
    if actual != f'wasm-bindgen {version}':
        parser.error(f'Expected wasm-bindgen {version}; found {actual}')
    subprocess.run(['cargo', 'build', '--locked', '--release', '-j1', '--target', 'wasm32-unknown-unknown', '--manifest-path', str(ENGINE / 'Cargo.toml')], check=True)
    destination = ROOT / 'webwallet/assets/engine'
    destination.mkdir(parents=True, exist_ok=True)
    subprocess.run([args.wasm_bindgen, '--target', 'web', '--no-typescript', '--out-dir', str(destination), str(ENGINE / 'target/wasm32-unknown-unknown/release/atho_web_wallet.wasm')], check=True)
    files = [p for p in (ROOT / 'webwallet/assets').rglob('*') if p.suffix in ('.js', '.mjs', '.wasm', '.css')]
    files += [ROOT / 'assets/js/mainnet-network.mjs', ROOT / 'hosting/cloudflare/_headers']
    files += [ROOT / '.htaccess', ROOT / 'webwallet/.htaccess', ROOT / 'webwallet/education/.htaccess', ROOT / 'webwallet/index.html', *sorted((ROOT / 'webwallet/education').rglob('*.html')), ENGINE / 'Cargo.lock', ENGINE / 'Cargo.toml', *sorted((ENGINE / 'src').rglob('*.rs'))]
    report = {
        'schema': 'atho.web-wallet-build.v1',
        'core_commit': subprocess.check_output(['git', '-C', str(CORE), 'rev-parse', 'HEAD'], text=True).strip(),
        'core_has_uncommitted_changes': bool(subprocess.check_output(['git', '-C', str(CORE), 'status', '--porcelain'], text=True).strip()),
        'core_source_sha256': {str(p.relative_to(CORE)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((CORE / 'crates').rglob('*')) if p.is_file() and (p.suffix == '.rs' or p.name == 'Cargo.toml')},
        'rustc': subprocess.check_output(['rustc', '--version'], text=True).strip(),
        'wasm_bindgen': version,
        'sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)},
    }
    (ROOT / 'webwallet/build-manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Built local wallet and SHA-256 manifest. Nothing was published.')


if __name__ == '__main__': main()
