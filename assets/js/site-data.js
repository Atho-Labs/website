export const siteContent = {
  socialLinks: [
    { label: "GitHub", href: "https://github.com/Atho-Labs", icon: "github" },
    { label: "Discord", href: "https://discord.gg/W5fV4aGcUR", icon: "discord" },
    { label: "X (@AthoHQ)", href: "https://x.com/AthoHQ", icon: "x" }
  ],
  heroSignals: [
    "35-second target blocks",
    "Lattice and Hash authorization",
    "Encrypted P2P transport",
    "Rust reference stack"
  ],
  protocolHighlights: [
    {
      number: "01",
      title: "Payment-first settlement",
      copy: "Public UTXOs, integer atom accounting, and deterministic full-node validation keep settlement explicit.",
      hover: "Wallets build and sign candidate transactions. Nodes independently validate every transaction and block before state changes become durable."
    },
    {
      number: "02",
      title: "Post-quantum-aware ownership",
      copy: "Lattice or Hash signatures authorize spends while SHA3-384 secures proof-of-work block production.",
      hover: "Both profiles protect transaction authorization. It does not make every part of a computer or network quantum-proof."
    },
    {
      number: "03",
      title: "Encrypted peer traffic",
      copy: "Public network modes require authenticated hybrid encryption before Atho protocol messages are exchanged.",
      hover: "X25519 and ML-KEM-768 feed HKDF-SHA3-256; ChaCha20-Poly1305 protects the peer session. RPC and HTTP stay loopback-only because they are separate control interfaces."
    }
  ],
  runtimePills: [
    {
      label: "Peer transport",
      value: "Required on public modes",
      copy: "P2P frames are encrypted and authenticated before version negotiation.",
      hover: "Only regnet diagnostics can opt into plaintext transport. Mainnet, testnet, and prunetest reject downgrade attempts."
    },
    {
      label: "Transaction admission",
      value: "Profile-aware fee floor",
      copy: "Every non-coinbase payment pays a deterministic minimum fee.",
      hover: "The floor is max(600 atoms, raw bytes) for Lattice and max(600 atoms, vbytes) for Hash. Atho does not require wallet transaction proof of work."
    },
    {
      label: "Adaptive block budget",
      value: "1M-3M vbytes",
      copy: "Capacity moves gradually inside fixed consensus bounds.",
      hover: "Blocks are also bounded by 12M weight units, 12M raw bytes, and 31,000–93,000 parent-derived shared verification units (1 per Lattice group, 64 per Hash group)."
    },
    {
      label: "Headless operation",
      value: "Seven focused CLI tools",
      copy: "Run nodes, RPC, mining, wallets, and address inspection without the desktop client.",
      hover: "athod, atho-cli, atho-mine, atho-wallet, atho-address, atho-snapshot, and atho-pool can be built and operated independently."
    }
  ],
  networkConstants: [
    {
      name: "Mainnet",
      detail: "atho-mainnet",
      value: "<span class=\"stack-line\">P2P 56000</span><span class=\"stack-line\">RPC 9010</span>",
      copy: "Mainnet is live. Explore blocks, transactions and the public network.",
      hover: "The pinned genesis has zero issuance. Mainnet has its own consensus ID, addresses, ports, storage and P2P magic.",
      href: "./docs#network-status",
      actionLabel: "Read network status"
    },
    {
      name: "Testnet",
      detail: "atho-testnet",
      value: "<span class=\"stack-line\">P2P 9100</span><span class=\"stack-line\">RPC 9110</span>",
      copy: "Public testnet is currently offline. Run a private testnet from Atho-Core.",
      hover: "Former public testnet servers now serve mainnet. Private testnets require explicitly configured peers and have no monetary value.",
      href: "https://github.com/Atho-Labs/Atho-Core",
      actionLabel: "Private testnet setup"
    },
    {
      name: "Regnet",
      detail: "atho-regnet",
      value: "<span class=\"stack-line\">P2P 9200</span><span class=\"stack-line\">RPC 9210</span>",
      copy: "Local deterministic mode for disposable development and integration work.",
      hover: "Regnet is the only mode where protocol diagnostics can explicitly disable encrypted P2P transport.",
      href: "./docs#network-modes",
      actionLabel: "Read network modes"
    },
    {
      name: "Prunetest",
      detail: "atho-prunetest",
      value: "<span class=\"stack-line\">P2P 9300</span><span class=\"stack-line\">RPC 9310</span>",
      copy: "Isolated low-difficulty mode for pruning and storage validation.",
      hover: "Prunetest keeps storage experiments separate from mainnet, testnet, and regnet state.",
      href: "./docs#network-modes",
      actionLabel: "Read network modes"
    }
  ],
  stats: [
    {
      key: "blockTime",
      label: "Block Time",
      value: "35 SEC",
      detail: "Target spacing.",
      hover: "Atho targets one proof-of-work block every 35 seconds and retargets every block over a bounded 24-interval window.",
      badge: "Current"
    },
    {
      key: "baseReward",
      label: "Starting Reward",
      value: "8 ATHO",
      detail: "First bootstrap era.",
      hover: "Height 0 is a zero-emission genesis anchor. Ordinary subsidy begins at height 1.",
      badge: "Current"
    },
    {
      key: "tailReward",
      label: "Tail Reward",
      value: "0.0625 ATHO",
      detail: "Permanent security tail.",
      hover: "Tail emission starts at height 7,000,001 and adds 56,301.25 ATHO per protocol year at target cadence. There is no hard maximum.",
      badge: "Current"
    },
    {
      key: "bootstrapSupply",
      label: "Soft-cap milestone",
      value: "15.875M ATHO",
      detail: "Through height 7,000,000.",
      hover: "Seven one-million-block eras pay 8, 4, 2, 1, 0.5, 0.25, and 0.125 ATHO. Genesis pays zero and there is no premine.",
      badge: "Current"
    },
    {
      key: "atoms",
      label: "Atomic Precision",
      value: "100M atoms",
      detail: "1 ATHO.",
      hover: "All consensus accounting uses integers; display units use eight decimal places.",
      badge: "Current"
    },
    {
      key: "minFee",
      label: "Minimum Fee",
      value: "600-atom minimum",
      detail: "Profile-aware byte accounting.",
      hover: "Lattice pays max(600, raw bytes) atoms; Hash pays max(600, vbytes) atoms. Optional tips are additional.",
      badge: "Current"
    },
    {
      key: "minOutput",
      label: "Minimum Output",
      value: "100 atoms",
      detail: "Standard dust floor.",
      hover: "Standard outputs below 100 atoms are rejected.",
      badge: "Current"
    }
  ],
  coreFeatures: [
    {
      icon: "shield",
      title: "Authenticated encrypted P2P",
      copy: "Peer messages travel inside mandatory hybrid-encrypted sessions on public network modes.",
      hover: "The transport protects content and authenticates node identity, while IP addresses and timing remain visible to connected peers and network observers.",
      href: "./docs#encrypted-p2p",
      actionLabel: "Read P2P privacy docs"
    },
    {
      icon: "grid",
      title: "Public UTXO payments",
      copy: "Outputs, confirmations, and spending rules stay explicit and independently verifiable.",
      hover: "Atho is a public ledger. P2P encryption does not hide confirmed transaction amounts or the UTXO graph.",
      href: "./docs#transactions-fees",
      actionLabel: "Read transaction docs"
    },
    {
      icon: "terminal",
      title: "Desktop or headless",
      copy: "Use the lightweight desktop client or compose focused command-line binaries.",
      hover: "The headless stack separates node, control, mining, wallet, and address workflows for servers and automation.",
      href: "./docs#headless-binaries",
      actionLabel: "Read headless docs"
    }
  ],
  ecosystemGroups: [
    {
      title: "Reference stack",
      items: [
        {
          icon: "server",
          title: "athod",
          status: "Implemented",
          copy: "Full-node runtime for validation, storage, mempool, encrypted P2P, RPC, API, and mining templates.",
          hover: "The node owns canonical chain truth and keeps RPC/API control interfaces on loopback.",
          actionLabel: "Node docs",
          actionHref: "./docs#nodes-mining"
        },
        {
          icon: "terminal",
          title: "Headless suite",
          status: "Implemented",
          copy: "CLI, miner, wallet, and address binaries for servers and scripted workflows.",
          hover: "Each binary has a focused responsibility and can be built without launching the GUI.",
          actionLabel: "Binary guide",
          actionHref: "./docs#headless-binaries"
        },
        {
          icon: "monitor",
          title: "atho-qt",
          status: "Implemented",
          copy: "Lightweight desktop wallet and operator client over backend-owned node state.",
          hover: "The desktop client provides wallet, transaction, mining, peer, history, console, and settings views.",
          actionLabel: "Wallet docs",
          actionHref: "./docs#wallets"
        }
      ]
    }
  ],
  homepageAccess: [
    {
      icon: "database",
      title: "Read the docs",
      copy: "Current protocol rules, privacy boundaries, commands, wallets, nodes, and mining.",
      hover: "The website docs are synchronized to the current source constants and runtime behavior.",
      href: "./docs",
      actionLabel: "Open docs"
    },
    {
      icon: "globe",
      title: "Mainnet Explorer",
      copy: "Explore mainnet blocks, transactions, addresses, mining, and network activity.",
      hover: "Explore the mainnet ledger from its genesis block. Public testnet is offline.",
      href: "https://explorer.atho.io/",
      actionLabel: "Open Explorer"
    },
    {
      icon: "server",
      title: "Compare network modes",
      copy: "Review mainnet, testnet, regnet, and prunetest identities, ports, and current availability.",
      hover: "Each mode has isolated identity, storage, ports, and genesis state. Software support does not imply a public network is online.",
      href: "./networks",
      actionLabel: "View networks"
    },
    {
      icon: "code",
      title: "Review the source",
      copy: "Browse Atho Labs projects and follow implementation work on GitHub.",
      hover: "Code is the final authority when a summary and the implementation disagree.",
      href: "https://github.com/Atho-Labs",
      actionLabel: "Open GitHub"
    }
  ],
  economics: [
    {
      label: "Target cadence",
      value: "35 seconds",
      badge: "Current",
      note: "900,820 protocol blocks/year.",
      hover: "The target cadence is used for issuance projections; actual wall-clock production can vary."
    },
    {
      label: "Bootstrap rewards",
      value: "8 / 4 / 2 / 1 / 0.5 / 0.25 / 0.125",
      badge: "Current",
      note: "ATHO per block.",
      hover: "Each finite era lasts 1,000,000 blocks."
    },
    {
      label: "Tail reward",
      value: "0.0625 ATHO",
      badge: "Current",
      note: "Height 7,000,001 onward.",
      hover: "The permanent tail provides a continuing base miner security budget while percentage inflation declines as supply grows."
    },
    {
      label: "Soft-cap milestone",
      value: "15,875,000 ATHO",
      badge: "Current",
      note: "No premine.",
      hover: "This is exact finite-era issuance through height 7,000,000."
    },
    {
      label: "Permanent tail",
      value: "56,301.25 ATHO/year",
      badge: "Current",
      note: "No hard maximum supply.",
      hover: "Absolute annual tail issuance stays constant at target cadence while its percentage of total supply declines forever."
    },
    {
      label: "Required fee",
      value: "Profile-aware, 600-atom floor",
      badge: "Current",
      note: "Optional tips above the floor.",
      hover: "Consensus amount arithmetic never uses floating-point values."
    }
  ],
  developerPoints: [
    "Focused crates separate consensus, cryptography, storage, P2P, RPC, node, wallet, GUI, GPU, and installer responsibilities.",
    "Public-network P2P requires encrypted authenticated sessions; RPC and HTTP remain loopback-only control boundaries.",
    "Normal sends use exact atom parsing, Lattice or Hash authorization, profile-aware fee policy, mempool validation, and block inclusion."
  ],
  developerCommands: [
    { kind: "comment", text: "Build the operator and wallet binaries" },
    { kind: "command", prompt: "$", text: "cargo build --release -p atho-node -p atho-wallet -p atho-qt" },
    { kind: "command", prompt: "$", text: "./target/release/athod --network regnet" },
    { kind: "command", prompt: "$", text: "./target/release/atho-cli --network regnet getblockchaininfo" },
    { kind: "comment", text: "Use regnet for disposable local work" }
  ],
  statusCards: [
    {
      label: "Protocol",
      title: "Launch V1 implementation",
      copy: "The current code implements the public UTXO chain, 15.875M soft-cap schedule, transaction authorization, and encrypted P2P.",
      hover: "Atho Core v1.0.1 is available as a signed source release with synchronization and explorer responsiveness fixes. Verify the release materials before building."
    },
    {
      label: "Network",
      title: "Mainnet is online",
      copy: "Explore mainnet from its genesis block. Public testnet is offline.",
      hover: "Follow live blocks in the Explorer. Private testnets remain available from the Atho-Core repository."
    },
    {
      label: "Documentation",
      title: "Source-grounded references",
      copy: "The website tracks current consensus constants, privacy boundaries, and shipped binaries.",
      hover: "Protocol documentation is reviewed against the current source before publication."
    }
  ],
  communityActions: [
    { label: "Read the docs", href: "./docs", variant: "primary", external: false },
    { label: "View GitHub", href: "https://github.com/Atho-Labs", variant: "secondary", external: true },
    { label: "Join Discord", href: "https://discord.gg/W5fV4aGcUR", variant: "secondary", external: true },
    { label: "Follow @AthoHQ", href: "https://x.com/AthoHQ", variant: "tertiary", external: true }
  ],
  footerColumns: [
    {
      title: "Documentation",
      links: [
        { label: "Overview", href: "./docs#overview", badge: "Current" },
        { label: "Protocol", href: "./docs#protocol" },
        { label: "White paper", href: "./whitepaper" },
        { label: "Encrypted P2P", href: "./docs#encrypted-p2p" },
        { label: "Headless Binaries", href: "./docs#headless-binaries" },
        { label: "Open Your Node", href: "./public-node" },
        { label: "RPC and API", href: "./docs#rpc-api" }
      ]
    },
    {
      title: "Project",
      links: [
        { label: "Releases & Patch Notes", href: "./releases" },
        { label: "Monetary Simulator", href: "./simulator" },
        { label: "Current Status", href: "./roadmap" },
        { label: "Network Modes", href: "./networks" },
        { label: "Build Atho", href: "./join" },
        { label: "Documentation", href: "./docs" },
        { label: "Contact", href: "./contact" }
      ]
    },
    {
      title: "Wallets & Tools",
      links: [
        { label: "Web Wallet", href: "https://webwallet.atho.io/", badge: "Beta" },
        { label: "Wallet Guide", href: "./wallet-guide" },
        { label: "Web Wallet Education", href: "./webwallet/education/" },
        { label: "Explorer", href: "https://explorer.atho.io/" }
      ]
    },
    {
      title: "Source",
      links: [
        { label: "Atho Labs", href: "https://github.com/Atho-Labs", external: true, badge: "GitHub" },
        { label: "Website Repository", href: "https://github.com/Atho-Labs/website", external: true },
        { label: "Developer Reference", href: "./docs#developer-reference" },
        { label: "Apache 2.0", href: "./docs#license" }
      ]
    },
    {
      title: "Community",
      links: [
        { label: "Discord", href: "https://discord.gg/W5fV4aGcUR", external: true },
        { label: "X", href: "https://x.com/AthoHQ", external: true },
        { label: "Telegram", href: "https://t.me/atho_labs", external: true },
        { label: "Email", href: "mailto:genull@proton.me", external: true }
      ]
    }
  ]
};
