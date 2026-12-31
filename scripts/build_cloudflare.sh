#!/usr/bin/env bash
# Git-connected Pages build: the same push workflow, with regression gates.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
python3 scripts/test_release_content.py
python3 scripts/test_public_node_content.py
python3 scripts/test_network_content.py
python3 scripts/test_social_previews.py
python3 -m unittest discover -s server -q
python3 scripts/test_web_wallet_gateway.py
python3 scripts/test_wallet_network.py
python3 scripts/test_public_wallet_gateway.py
python3 scripts/test_wallet_preview_launcher.py
if command -v node >/dev/null 2>&1; then node scripts/test_subdomain_migration.mjs; fi
python3 scripts/build_cloudflare.py
python3 scripts/test_cloudflare_bundle.py
