# Mainnet VPS roles

Exactly two VPSs mine. The AWS addresses below are the assigned static IPv4s.

| Static IPv4 | Role | Mining CPU allocation |
| --- | --- | --- |
| 74.208.219.116 | Full node and explorer gateway | None |
| 74.208.148.79 | Dedicated IONOS miner | Four mining threads |
| 18.226.219.140 | AWS full node, 1 GB RAM / 2 vCPUs | None |
| 18.226.188.182 | AWS full node and miner, 2 GB RAM / 2 vCPUs | One mining thread on CPU 1; node and web gateways on CPU 0 |

The dedicated miner still needs its local validating node to obtain work and
submit blocks. Its four mining workers share the machine with essential node
and operating-system work; they are not four exclusively reserved physical cores.

Full-node-only machines have the miner service masked and no mining approval
markers. The miner launcher also checks the root-controlled
`/etc/atho-mainnet/role` file and refuses non-mining roles. The two miners retain
the public payout list and continuous per-accepted-block address rotation.

`install_mainnet.py` uses this role split when staging a fresh deployment. It is
not a live-upgrade command: it deliberately refuses approved miners and stages
new deployments stopped behind a prelaunch hold. Do not run it over a live
network to change CPU allocation or service roles. Apply reviewed service
configuration changes without resetting chain data instead.
