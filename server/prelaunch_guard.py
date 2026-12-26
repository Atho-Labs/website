#!/usr/bin/env python3
"""Temporary deployment-only P2P isolation. Never enables or starts mining.

Keep the four bootstrap hosts connected only to one another before launch.
SSH and web traffic are unaffected. Removing this hold is an explicit launch
operation, not part of installing or restarting a node.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

HOSTS = ('74.208.219.116', '74.208.148.79', '18.226.219.140', '18.226.188.182')
TABLE = 'atho_prelaunch_v1'
MARKER = 'Atho prelaunch isolation; remove only for approved launch'
INSTALLED = Path('/opt/atho-mainnet/prelaunch_guard.py')

def rules():
    addresses = ', '.join(HOSTS)
    return f'''table inet {TABLE} {{
 comment "{MARKER}"
 chain inbound {{
  type filter hook input priority -10; policy accept;
  meta nfproto ipv4 tcp dport 56000 ip saddr != {{ {addresses} }} drop
  meta nfproto ipv6 tcp dport 56000 drop
 }}
 chain outbound {{
  type filter hook output priority -10; policy accept;
  meta nfproto ipv4 tcp dport 56000 ip daddr != {{ {addresses} }} drop
  meta nfproto ipv6 tcp dport 56000 drop
 }}
}}
'''

def run(*args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, text=True, **kwargs)

def apply():
    nft = shutil.which('nft')
    if not nft:
        raise SystemExit('nftables is required; keep nodes stopped.')
    tables = run(nft, 'list', 'tables').stdout.splitlines()
    existing = f'table inet {TABLE}' in tables
    if existing and MARKER not in run(nft, 'list', 'table', 'inet', TABLE).stdout:
        raise SystemExit('Unknown firewall table owner; no rules changed.')
    transaction = (f'delete table inet {TABLE}\n' if existing else '') + rules()
    run(nft, '--check', '-f', '-', input=transaction)
    run(nft, '-f', '-', input=transaction)
    print('Prelaunch P2P isolation active; SSH/web rules unchanged.')

def install():
    for name in ('atho-mainnet-node', 'atho-explorer-gateway', 'atho-web-wallet-gateway',
                 'atho-mainnet-miner'):
        subprocess.run(['systemctl', 'disable', '--now', name], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    INSTALLED.parent.mkdir(parents=True, exist_ok=True)
    if Path(__file__).resolve() != INSTALLED:
        shutil.copyfile(__file__, INSTALLED)
    INSTALLED.chmod(0o755)
    unit = Path('/etc/systemd/system/atho-mainnet-prelaunch.service')
    unit.write_text(f'''[Unit]
Description=Atho prelaunch P2P isolation (no mining)
Before=atho-mainnet-node.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 {INSTALLED} --apply
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
''')
    dropin = Path('/etc/systemd/system/atho-mainnet-node.service.d')
    dropin.mkdir(parents=True, exist_ok=True)
    (dropin / '10-prelaunch.conf').write_text('[Unit]\nRequires=atho-mainnet-prelaunch.service\nAfter=atho-mainnet-prelaunch.service\n')
    dropin = Path('/etc/systemd/system/atho-mainnet-miner.service.d')
    dropin.mkdir(parents=True, exist_ok=True)
    (dropin / '10-prelaunch.conf').write_text('[Unit]\nConditionPathExists=/etc/atho-mainnet/LAUNCH_APPROVED\n')
    run('systemctl', 'daemon-reload')
    apply()
    run('systemctl', 'enable', 'atho-mainnet-prelaunch.service')
    run('systemctl', 'start', 'atho-mainnet-prelaunch.service')
    print('Persistent hold installed. Nodes, miners and gateways remain stopped and disabled.')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--install', action='store_true')
    action.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if os.geteuid() != 0:
        raise SystemExit('Root is required.')
    install() if args.install else apply()

if __name__ == '__main__':
    main()
