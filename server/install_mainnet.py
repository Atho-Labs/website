#!/usr/bin/env python3
"""Install a checked operator staging bundle on one of the mainnet VPSs.

Run as root on the target host. Never starts mining, deletes chain data, signs
release artifacts or accepts credentials. All previous service files are backed up.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import time
import urllib.request

HOSTS = {'74.208.219.116': 'explorer', '74.208.148.79': 'dedicated-miner',
         '18.226.219.140': 'full-node', '18.226.188.182': 'full-node-miner'}
MINER_ROLES = {'dedicated-miner', 'full-node-miner'}
GENESIS = '000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7'

def run(*command, check=True):
    return subprocess.run(command, check=check, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def user(name, home):
    try:
        return pwd.getpwnam(name)
    except KeyError:
        run('useradd', '--system', '--user-group', '--home-dir', home,
            '--shell', '/usr/sbin/nologin', name)
        return pwd.getpwnam(name)

def directory(path, owner, mode=0o700):
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    path.chmod(mode)
    os.chown(path, owner.pw_uid, owner.pw_gid)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--ip', required=True, choices=HOSTS)
    parser.add_argument('--start-node', action='store_true',
                        help='Start only a peer-isolated prelaunch node; never starts mining')
    args = parser.parse_args()
    if os.geteuid() != 0 or args.stage.is_symlink() or not args.stage.is_dir():
        raise SystemExit('Root and a regular staging directory are required.')
    stage = args.stage.resolve()
    manifest = json.loads((stage / 'sha256.json').read_text())
    for name, expected in manifest.items():
        path = stage / name
        if path.is_symlink() or not path.is_file() or stage not in path.resolve().parents:
            raise SystemExit('Unsafe staged file.')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit('Staged file checksum mismatch: ' + name)
    print('PASS: staged file checksums', flush=True)
    approval = Path('/etc/atho-mainnet/MINING_APPROVED')
    if approval.exists():
        raise SystemExit('Refusing migration over an approved miner; review its state explicitly.')
    backup = Path('/var/backups') / ('atho-mainnet-migration-' + time.strftime('%Y%m%d-%H%M%S'))
    backup.mkdir(mode=0o700)
    for name in ('atho-explorer-node.service', 'athod.service', 'atho-explorer-gateway.service',
                 'atho-web-wallet-gateway.service', 'atho-mainnet-node.service', 'caddy.service'):
        for root in ('/etc/systemd/system', '/lib/systemd/system'):
            path = Path(root) / name
            if path.is_file():
                shutil.copy2(path, backup / (name + ('.etc' if root.startswith('/etc') else '.lib')))
    old_caddy = Path('/etc/caddy/Caddyfile')
    if old_caddy.is_file():
        shutil.copy2(old_caddy, backup / 'Caddyfile')
    # Stop only the inventoried Atho/testnet services and its old HTTP proxy.
    for service in ('atho-mainnet-miner', 'atho-explorer-gateway', 'atho-web-wallet-gateway',
                    'atho-explorer-node', 'athod', 'atho-mainnet-node'):
        run('systemctl', 'stop', service, check=False)
    for service in ('atho-mainnet-miner', 'atho-explorer-node', 'athod'):
        run('systemctl', 'disable', service, check=False)
    if args.ip == '18.226.219.140':
        run('systemctl', 'disable', '--now', 'nginx', check=False)
    # The explicit approval guard and disabled unit survive reboots.
    if run('pgrep', '-x', 'atho-mine', check=False).returncode == 0:
        raise SystemExit('An unmanaged miner is running; stop it explicitly before continuing.')
    atho = user('atho', '/var/lib/atho-mainnet')
    gateway = user('atho-explorer', '/var/lib/atho-explorer')
    caddy = user('caddy', '/var/lib/caddy')
    directory('/var/lib/atho-mainnet', atho)
    directory('/var/lib/atho-explorer', gateway)
    directory('/var/lib/caddy', caddy, 0o750)
    directory('/etc/atho-mainnet', atho, 0o750)
    os.chown('/etc/atho-mainnet', 0, atho.pw_gid)
    for target in ('/opt/atho-mainnet/bin', '/opt/atho-explorer/server', '/opt/atho-web-wallet/server', '/etc/caddy'):
        Path(target).mkdir(parents=True, exist_ok=True)
    shutil.copy2(stage / 'server/prelaunch_guard.py', '/opt/atho-mainnet/prelaunch_guard.py')
    run('/usr/bin/python3', '/opt/atho-mainnet/prelaunch_guard.py', '--install')
    for name in ('athod', 'atho-cli', 'atho-mine', 'atho-address'):
        dest = Path('/opt/atho-mainnet/bin') / name
        if dest.exists():
            shutil.copy2(dest, backup / name)
        shutil.copy2(stage / 'bin' / name, dest)
        dest.chmod(0o755)
    env = '\n'.join((
        'ATHO_NETWORK=mainnet', 'ATHO_DATA_DIR=/var/lib/atho-mainnet',
        'ATHO_API_ENABLED=1', 'ATHO_API_BIND=127.0.0.1', 'ATHO_API_PORT=8080',
        'ATHO_API_PUBLIC_READ_ONLY=1', 'ATHO_API_WALLET_ENABLED=1',
        'ATHO_API_ADMIN_ENABLED=0', 'ATHO_API_MINING_ENABLED=0',
        'ATHO_API_RATE_LIMIT_RPM=12000', 'ATHO_API_HEAVY_RATE_LIMIT_RPM=6000',
        'ATHO_EXPLORER_INDEX_ENABLED=1', 'ATHO_EXPLORER_SNAPSHOT_ENABLED=1',
        'ATHO_ARCHIVE_MODE=1', 'ATHO_WALLET_ENABLED=0',
        'ATHO_RPC_AUTH_ENABLED=1', 'ATHO_RPC_ADDR=127.0.0.1:9010',
        'ATHO_RPC_PASSWORD=', 'ATHO_P2P_AUTO_PORT_MAPPING=0',
        'ATHO_P2P_ADVERTISE_MODE=explicit', f'ATHO_P2P_ADVERTISE_ADDR={args.ip}:56000', ''))
    config = Path('/etc/atho-mainnet/node.env')
    config.write_text(env)
    config.chmod(0o600)
    os.chown(config, atho.pw_uid, atho.pw_gid)
    role = HOSTS[args.ip]
    role_file = Path('/etc/atho-mainnet/role')
    role_file.write_text(role + '\n')
    role_file.chmod(0o440)
    os.chown(role_file, 0, atho.pw_gid)
    if role in MINER_ROLES:
        target = Path('/etc/atho-mainnet/reward-addresses.txt')
        shutil.copy2(stage / 'reward-addresses.txt', target)
        target.chmod(0o440)
        os.chown(target, 0, atho.pw_gid)
        cores = (os.cpu_count() or 1) if role == 'dedicated-miner' else 1
        Path('/etc/atho-mainnet/miner-cores').write_text(str(cores) + '\n')
        # A previous full-node-only installation may have masked this unit.
        run('systemctl', 'unmask', 'atho-mainnet-miner.service')
        shutil.copy2(stage / 'server/run-miner.py', '/opt/atho-mainnet/run-miner.py')
        shutil.copy2(stage / 'server/atho-mainnet-miner.service', '/etc/systemd/system/atho-mainnet-miner.service')
        if role == 'full-node-miner':
            if (os.cpu_count() or 1) < 2:
                raise SystemExit('The split node/miner role requires at least two CPUs.')
            for service, cpu in (('atho-mainnet-node', 0), ('atho-explorer-gateway', 0),
                                 ('atho-web-wallet-gateway', 0), ('caddy', 0),
                                 ('atho-mainnet-miner', 1)):
                dropin = Path('/etc/systemd/system') / (service + '.service.d')
                dropin.mkdir(parents=True, exist_ok=True)
                (dropin / '20-atho-cpu.conf').write_text(f'[Service]\nCPUAffinity={cpu}\n')
    else:
        run('systemctl', 'disable', '--now', 'atho-mainnet-miner.service', check=False)
        miner_unit = Path('/etc/systemd/system/atho-mainnet-miner.service')
        if miner_unit.is_file() and not miner_unit.is_symlink():
            shutil.move(str(miner_unit), str(backup / 'retired-miner.service'))
        run('systemctl', 'mask', 'atho-mainnet-miner.service')
    for name in ('explorer_gateway.py', 'node_geography.py'):
        shutil.copy2(stage / 'server' / name, Path('/opt/atho-explorer/server') / name)
    for name in ('web_wallet_preview.py', 'web_wallet_gateway.py', 'wallet_upstreams.py'):
        shutil.copy2(stage / 'server' / name, Path('/opt/atho-web-wallet/server') / name)
    shutil.copy2(stage / 'runweb.py', '/opt/atho-web-wallet/runweb.py')
    for name in ('atho-mainnet-node.service', 'atho-explorer-gateway.service', 'atho-web-wallet-gateway.service'):
        shutil.copy2(stage / 'server' / name, Path('/etc/systemd/system') / name)
    if not Path('/usr/bin/caddy').exists():
        shutil.copy2(stage / 'bin/caddy', '/usr/bin/caddy')
        Path('/usr/bin/caddy').chmod(0o755)
    if run('systemctl', 'show', 'caddy', '--property=LoadState', '--value').stdout.strip() != 'loaded':
        shutil.copy2(stage / 'server/caddy-mainnet.service', '/etc/systemd/system/caddy.service')
    caddy_text = (stage / 'server/Caddyfile').read_text().replace('74-208-219-116.sslip.io', args.ip.replace('.', '-') + '.sslip.io')
    old_caddy.write_text(caddy_text)
    run('/usr/bin/caddy', 'validate', '--config', str(old_caddy), '--adapter', 'caddyfile')
    if shutil.which('ufw') and 'Status: active' in run('ufw', 'status').stdout:
        for port in ('56000/tcp', '80/tcp', '443/tcp'):
            run('ufw', 'allow', port)
        run('ufw', '--force', 'delete', 'allow', '9100/tcp', check=False)
    run('systemctl', 'daemon-reload')
    if not args.start_node:
        print(json.dumps({'host': args.ip, 'role': HOSTS[args.ip],
                          'state': 'staged; stopped and disabled', 'mining': 'disabled',
                          'genesis': GENESIS, 'prelaunch_peer_isolation': True}), flush=True)
        return
    # Starting for a block-zero check is not permission to launch the network.
    # Keep these services disabled across reboots until explicit launch approval.
    run('systemctl', 'start', 'atho-mainnet-node')
    for service in ('atho-explorer-gateway', 'atho-web-wallet-gateway', 'caddy'):
        run('systemctl', 'restart', service)
    for _ in range(30):
        try:
            with urllib.request.urlopen('http://127.0.0.1:8080/api/v1/status', timeout=3) as response:
                status = json.load(response)
            if status.get('genesis_hash') != GENESIS or status.get('network_id') != 'atho-mainnet':
                raise SystemExit('Mainnet identity verification failed; do not mine.')
            if status.get('data', {}).get('height') != 0:
                raise SystemExit('Network is no longer at block zero; review before mining.')
            break
        except (OSError, ValueError):
            time.sleep(1)
    else:
        raise SystemExit('Node status did not become ready; inspect local service logs.')
    if approval.exists() or run('pgrep', '-x', 'atho-mine', check=False).returncode == 0:
        raise SystemExit('Unexpected mining state.')
    print(json.dumps({'host': args.ip, 'role': HOSTS[args.ip], 'network': 'atho-mainnet',
                      'height': 0, 'genesis': GENESIS, 'mining': 'disabled',
                      'rollback_configs': str(backup), 'old_chain_data': 'preserved, not served'}), flush=True)

if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as error:
        # Avoid printing command environment or arbitrary service output.
        raise SystemExit('Installation command failed; inspect the target service locally: ' + str(error.cmd[0]))
