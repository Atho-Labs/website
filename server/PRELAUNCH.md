# Mainnet prelaunch hold

The retired candidate chain is not the launch network. The replacement genesis
is `000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7`.
Native address strings and wallet recovery phrases are unchanged. Do not delete
browser wallet storage or wallet files to reset a node.

`prelaunch_guard.py --install`, run as root, stops/disables the node, gateways
and miner, then installs a persistent nftables table restricting TCP peer port
56000 to the four bootstrap IPv4 addresses. It also blocks IPv6 peer traffic.
It does not change SSH, HTTP, HTTPS or unrelated firewall tables. This temporary
deployment isolation is not a consensus permission system.

The node's systemd dependency reapplies the hold before startup. The miner also
requires `/etc/atho-mainnet/LAUNCH_APPROVED`, in addition to the existing
`MINING_APPROVED` guard. Neither file is created by installation. Neither
installation nor a reboot authorizes mining.

`install_mainnet.py` stages services stopped and disabled by default.
`--start-node` explicitly starts a peer-isolated node and its gateways for
height-zero checks, without enabling them across reboots or starting a miner.
Do not use it over retired chain data. Preserve that data in a root-only backup
and use a fresh network-specific chain directory; never wipe wallet directories.

Before an explicitly authorized public launch:

1. Verify signed binaries, the exact genesis on all four nodes, height zero,
   peer connectivity, disabled miners, and the website/wallet's matching anchor.
2. Review the private release and switch the public site out of preparation
   mode only when the release and network are actually ready.
3. Deliberately remove the temporary hold: stop nodes, disable the prelaunch
   service, remove its node dependency drop-in, reload systemd, and remove only
   `table inet atho_prelaunch_v1` after inspecting its rules. Do not flush the
   system firewall. Keep the unrelated SSH/web and provider firewall rules.
4. Enable public peer access and start the nodes. Only with separate explicit
   authorization create the root-controlled approval files and start miners.

A public proof-of-work network cannot prevent third parties from mining after
the release and peer network become available. Hiding a repository is not a
network-access control. Re-mining genesis alone is not a launch gate.

Retired chain/index data from this reset was moved, not deleted, to root-only
`/var/backups/atho-prelaunch-retired-*` directories on each VPS. These backups
can contain node identity/cookie files; never commit or publish them.
