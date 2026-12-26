#!/usr/bin/env python3
"""Public-address-only miner launcher. Never invoked by node startup."""
import os
from pathlib import Path
import re

APPROVAL = Path('/etc/atho-mainnet/MINING_APPROVED')
ADDRESSES = Path('/etc/atho-mainnet/reward-addresses.txt')
CORES = Path('/etc/atho-mainnet/miner-cores')
ROLE = Path('/etc/atho-mainnet/role')
MINER_ROLES = {'dedicated-miner', 'full-node-miner'}

def main():
    if not ROLE.is_file() or ROLE.read_text().strip() not in MINER_ROLES:
        raise SystemExit('Mining is disabled for this server role.')
    if not APPROVAL.is_file():
        raise SystemExit('Mining is disabled. Explicit operator approval is required.')
    if ADDRESSES.is_symlink() or ADDRESSES.stat().st_size > 1024 * 1024:
        raise SystemExit('Invalid public payout-address file.')
    addresses = ADDRESSES.read_text().splitlines()
    if not 1 <= len(addresses) <= 2000 or len(set(addresses)) != len(addresses):
        raise SystemExit('Payout list is empty, duplicated or exceeds the configured bound.')
    if any(not re.fullmatch(r'A[2-9A-HJ-NP-Za-hjkmnp-z]{52}', address) for address in addresses):
        raise SystemExit('Payout list must contain only mainnet receive addresses.')
    cores = CORES.read_text().strip()
    if not cores.isdecimal() or not 1 <= int(cores) <= (os.cpu_count() or 1):
        raise SystemExit('Invalid mining CPU budget.')
    # The native miner independently verifies every address's checksum and
    # network before requesting work. It advances after an accepted block and
    # wraps from the last address to the first; no wallet private key is needed.
    command = ['/opt/atho-mainnet/bin/atho-mine', '--network', 'mainnet',
               '--data-dir', '/var/lib/atho-mainnet', '--rpc-addr', '127.0.0.1:9010',
               '--cores', cores, '--backend', 'cpu', '--loop',
               '--reward-addresses', ','.join(addresses)]
    os.execv(command[0], command)

if __name__ == '__main__':
    main()
