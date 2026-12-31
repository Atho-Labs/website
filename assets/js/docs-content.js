export const docsSectionOrder = [
  "overview",
  "protocol",
  "cryptography",
  "monetary-policy",
  "transactions-fees",
  "wallets",
  "web-wallet",
  "headless-binaries",
  "nodes-mining",
  "encrypted-p2p",
  "rpc-api",
  "network-status",
  "storage-sync",
  "security",
  "operations",
  "developer-reference",
  "faq"
];

export const docsNavGroups = [
  {
    title: "Start Here",
    ids: ["overview", "protocol", "cryptography", "monetary-policy", "transactions-fees"]
  },
  {
    title: "Wallets and Tools",
    ids: ["wallets", "web-wallet", "headless-binaries"]
  },
  {
    title: "Nodes and Network",
    ids: ["nodes-mining", "encrypted-p2p", "rpc-api", "network-status", "storage-sync"]
  },
  {
    title: "Build and Review",
    ids: ["security", "operations", "developer-reference", "faq"]
  }
];

export const docsSections = {
  "web-wallet": {
    title: "Web Wallet Beta",
    eyebrow: "Wallets and Tools",
    summary: "Browser-local keys, simple payments, and verified light-wallet synchronization.",
    keywords: ["browser", "web wallet", "beta", "recovery", "password", "profiles"],
    topics: [{id:"web-wallet-start",title:"Getting started"},{id:"web-wallet-security",title:"Security and connections"}],
    related: [{label:"Wallet Guide",href:"./wallet-guide"},{label:"Wallet Education",href:"./webwallet/education/"},{label:"Wallets",href:"#wallets"},{label:"Security",href:"#security"}],
    content: `
      <section class="docs-section" id="web-wallet-start"><h2>A wallet in your browser</h2>
      <p>New here? Follow the <a href="./wallet-guide">step-by-step Wallet Guide</a> for creating or importing, receiving, sending, saving a backup and handling interrupted payments. For everyday safety habits, read <a href="./webwallet/education/">Web Wallet Education</a>.</p>
      <p>The <a href="https://webwallet.atho.io/">Web Wallet Beta</a> creates and signs locally. First read <a href="./webwallet/education/">Web Wallet Education</a>: practical browser, backup, payment and connection safety. Use a small spending balance; prefer independently verified desktop software or an Atho-compatible offline-signing workflow for substantial holdings. Choose Create or Import. New wallets use 12 recovery words, both Lattice and Hash profiles, and one initial receive address per profile. Choose a unique password of at least eight characters (a much longer passphrase is recommended), save the recovery phrase offline, and complete the backup check.</p>
      <p>Import supports 12, 24 or 48 recovery words, a choice of both profiles or either profile, and an optional original seed passphrase. The seed passphrase and the browser-vault password are different. An incorrect seed passphrase opens a different wallet.</p>
      <p>Receive lets you copy an address, save its QR, share a payment request, or add a fresh address. New receive and change addresses are limited to indexes 0–99 per profile and branch. Bounded recovery can inspect older addresses through index 4999; balances cover the scanned ranges, not undiscovered higher-index funds.</p>
      <p>Send displays the recipient, total fees and wallet debit before approval. A payment may require several profile-specific transactions. Signed payment bytes are encrypted and saved before broadcast so interrupted payments can be reconciled without blindly creating replacements. Mainnet and testnet have separate wallet scopes and addresses.</p>
      <p>On the recipient screen, Scan offers camera scanning or a local PNG, JPEG or WebP QR image. Camera access requires HTTPS (or localhost), browser support and your permission; no microphone is requested. Frames and selected images are decoded locally without upload. Unsupported or restricted browsers can use an image or paste an address instead. A QR can only fill a validated recipient: it cannot open links, approve payments or change security settings. Check the address, network and amount before approving. Report issues through <a href="./contact">Contact</a>; never share recovery words or passwords.</p></section>
      <section class="docs-section" id="web-wallet-security"><h2>Security and connections</h2>
      <p>The local vault uses Argon2id (64 MiB, three passes) and AES-256-GCM. Passwords and recovery words are not sent to the gateway. Keep an offline recovery phrase and an encrypted backup: clearing browser data can remove the vault. Browser malware, extensions or a compromised site can still steal secrets while unlocked.</p>
      <p>Your wallet. Your keys. Your recovery phrase. Normal locking, browser restarts and cache-only clearing retain the encrypted wallet in the same browser profile. The wallet requests persistent storage where supported to reduce automatic eviction, not to prevent deletion. Clearing site data, removing a profile, private browsing or history cleanup that includes site data can remove the wallet. Keep your recovery phrase offline; Atho cannot recover it for you. Changing your IP address does not change your saved wallet.</p>
      <p>Local signing is not air-gapped: this is an online website. Use a trusted browser and device, and a verified offline or native workflow for substantial holdings. Critical encrypted writes must complete and pass readback before relay; storage failures pause the operation rather than reporting a successful save. The wallet locks after inactivity and reopening requires your password.</p>
      <p>Optional Send protection is available during creation/import or in Settings. A separate strong passphrase (at least 12 characters; several random words recommended) encrypts the signing secret inside the vault with an independent salt, key and authenticated encryption. Normal unlock opens viewing and existing receive addresses; the send passphrase is needed before payment preparation and again at final signing, and for new address derivation, extended recovery or revealing the recovery phrase. It is not two-factor authentication. There is no automatic wipe. Wrong attempts have a session-only doubling cooldown; browser tampering or reload can bypass that limiter, not the encryption. Keep your recovery phrase offline. Old backups retain their previous protection; download a fresh backup after changes.</p>
      <p>The unlocked Refresh wallet icon updates network data without reopening the vault. It does not bypass inactivity locks and is unavailable while payment review/signing is in progress. Browser reload still locks the wallet and requires the vault password.</p>
      <p>The wallet validates headers from a pinned genesis, proof of work, target changes, and transaction/witness inclusion proofs. It is a verified light wallet, not a full node: unspent-state and history completeness depend on the indexed service. Sending is disabled for unavailable, wrong-network or stale data.</p>
      <p>Browsers cannot open Atho’s native TCP P2P connections. This preview uses a restricted same-origin HTTPS gateway with fixed, operator-configured upstreams; it never falls back from mainnet to testnet. Native bootstrap DNS/IP peers belong in the full-node gateway configuration, not a browser password field. Arbitrary browser-selected proxy hosts and node administration passwords are intentionally not exposed.</p>
      <p>Settings provides a copyable or downloadable diagnostic log containing only the last five major event categories, timestamps and selected network. It stays in tab memory and excludes wallet names, identifiers, addresses, amounts, secrets and raw errors.</p>
      <p>Testnet uses the same fixed bootstrap API and DNS endpoints as the mobile app, with connection reuse, endpoint cooldowns and bounded failover. The direct testnet bootstrap currently uses HTTP between the gateway and bootstrap: public address queries are not transport-private on that leg, while wallet secrets stay in the browser. Working authenticated HTTPS upstreams are required for mainnet deployment. No HTTPS certificate checks are disabled.</p>
      <p>This is experimental beta software. The current header verifier has a 250,000-header bound; larger-chain storage and independent unspent-state cross-checking remain release work. Use a trusted device and a verified native or offline wallet for substantial holdings.</p></section>`
  },
  overview: {
    title: "Overview",
    eyebrow: "Atho Docs",
    summary: "Current, source-grounded documentation for the Atho pre-mainnet reference implementation.",
    keywords: ["overview", "start", "status", "whitepaper", "documentation"],
    topics: [
      { id: "overview", title: "Documentation Overview" },
      { id: "current-state", title: "Current Project State", aliases: ["testnet-status"] },
      { id: "current-documentation", title: "Current Documentation", aliases: ["overview-downloads", "downloads"] }
    ],
    related: [
      { label: "Protocol", href: "#protocol" },
      { label: "Encrypted P2P", href: "#encrypted-p2p" },
      { label: "Headless Binaries", href: "#headless-binaries" },
      { label: "Network Status", href: "#network-status" }
    ],
    content: `
      <section class="docs-section docs-callout" id="current-state">
        <span class="docs-callout-label">Current state</span>
        <h2>Launch V1. Testnet available now.</h2>
        <p>Atho Launch V1 is experimental software. The public Explorer and Web Wallet now default to mainnet. Public testnet is offline; run a private testnet with explicitly configured peers from Atho-Core. Use published releases and their matching documentation when installing or upgrading.</p>
        <p>Use <strong>regnet</strong> for disposable local development. Development-network coins have no monetary value.</p>
      </section>
      <section class="docs-section" id="overview-routing">
        <h2>Choose a Path</h2>
        <div class="docs-overview-grid" data-docs-overview-grid></div>
      </section>
      <section class="docs-section" id="source-of-truth">
        <h2>Source of Truth</h2>
        <p>These pages summarize the current repository, but consensus code remains authoritative. Monetary values, network identities, validation rules, and transport behavior should be checked against the matching release before real-value use.</p>
        <ul>
          <li>Current software status: experimental Launch V1 implementation.</li>
          <li>Current public network status: mainnet is live and producing blocks; public testnet is offline.</li>
          <li>Current implemented ledger: transparent public UTXOs.</li>
          <li>Research-only private transaction and channel designs are not described here as shipped functionality.</li>
        </ul>
      </section>
      <section class="docs-section" id="current-documentation">
        <h2>Current Documentation</h2>
        <p>These source-grounded pages cover the current cadence, transaction authorization, monetary schedule, architecture, consensus, networking, wallet behavior, operations, and limitations.</p>
        <p>Read the <a href="./whitepaper">Version 1.0 white paper</a> in a dark, accessible web edition or <a href="./assets/files/atho-whitepaper.pdf" download>download the matching PDF</a>. The <a href="./assets/files/source-manifest.json">document source manifest</a> records the source revision and checksums for the published papers. Atho Launch V1 is experimental software.</p>
        <p>Follow current testnet blocks, transactions, addresses and statistics in the <a href="https://explorer.atho.io/">live Explorer</a>. Explore the issuance schedule in the <a href="./simulator">Monetary Policy Lab</a>. Testnet activity is separate from mainnet, and test coins have no monetary value.</p>
      </section>
    `
  },

  protocol: {
    title: "Protocol",
    eyebrow: "Core Rules",
    summary: "Atho is a payment-focused proof-of-work Layer 1 with public UTXOs, exact atom accounting, and deterministic node validation.",
    keywords: ["what is atho", "protocol", "utxo", "consensus", "architecture", "design philosophy"],
    aliases: ["what-is-atho", "design-philosophy", "core-network-summary"],
    topics: [
      { id: "protocol", title: "Protocol Summary" },
      { id: "protocol-constants", title: "Core Constants" },
      { id: "responsibility-boundaries", title: "Responsibility Boundaries" },
      { id: "implemented-scope", title: "Implemented Scope" }
    ],
    related: [
      { label: "Cryptography", href: "#cryptography" },
      { label: "Transactions and Fees", href: "#transactions-fees" },
      { label: "Nodes and Mining", href: "#nodes-mining" },
      { label: "Security", href: "#security" }
    ],
    content: `
      <section class="docs-section" id="protocol-summary">
        <h2>Payment-First Layer 1</h2>
        <p>Atho focuses its base layer on ownership, payments, proof-of-work ordering, and deterministic settlement. Wallets construct and authorize transactions; miners propose blocks; full nodes independently validate every accepted state transition.</p>
        <p>The current implementation does not ship a general-purpose virtual machine, shielded transaction pool, or payment-channel system. Those ideas may exist in separate research, but they are not part of the implemented public payment chain described here.</p>
      </section>
      <section class="docs-section" id="protocol-constants">
        <h2>Core Constants</h2>
        <div class="docs-table-wrap">
          <table>
            <tbody>
              <tr><th>Ledger</th><td>Public UTXO chain</td></tr>
              <tr><th>Target block time</th><td>35 seconds</td></tr>
              <tr><th>Block proof of work</th><td>SHA3-384</td></tr>
              <tr><th>Transaction authorization</th><td>Lattice: Falcon-512; Hash: SLH-DSA-SHAKE-128s</td></tr>
              <tr><th>Smallest unit</th><td>1 atom; 100,000,000 atoms = 1 ATHO</td></tr>
              <tr><th>Genesis subsidy</th><td>0 ATHO at height 0</td></tr>
              <tr><th>Normal spendability</th><td>1 confirmation at consensus; official wallet default 6</td></tr>
              <tr><th>Coinbase maturity</th><td>200 blocks</td></tr>
              <tr><th>Adaptive block budget</th><td>1,000,000 to 3,000,000 vbytes</td></tr>
              <tr><th>Block resource bounds</th><td>12,000,000 weight units and raw bytes; parent-derived ASWB work budget of 31,000–93,000 (Lattice group: 1; Hash group: 64)</td></tr>
              <tr><th>Standard transaction bounds</th><td>250,000 bytes/vbytes, 1,024 inputs, 64 outputs</td></tr>
              <tr><th>Pre-mainnet V1 boundary</th><td>Software 1.0.0; peer protocol, storage schema, wallet writer, PSAT, ruleset, block and transaction formats: 1. Old namespaces are explicitly separated, not silently reinterpreted.</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="responsibility-boundaries">
        <h2>Capacity work-budget candidate</h2>
        <p>ASWB-01 is integrated in the reset pre-mainnet namespace. Validation, mining and replay use <code>floor(31,000 × active vbytes / 1,000,000)</code> shared work units (31,000–93,000), retaining Lattice 1 / Hash 64 charges and existing byte, weight, fee and signature rules. Exact epoch state is persisted with UTXOs and undo records. New P2P magic and ASW1 storage reject the incompatible old chain namespace; wallet keys and address derivation are unchanged.</p>
        <p>Epoch demand takes the maximum of byte and work utilization for each block before summing the 864-block epoch. Existing 85% growth / 35% shrink thresholds and bucket steps are preserved. The cap is not independent CPU protection for current modeled shapes. Cold full-block and multi-node stress/relay qualification remain mainnet release gates, not completed by development activation. See <a href="./whitepaper#71-capacity-proportional-signature-work-candidate">the white paper</a> and <a href="./assets/files/atho-technical-specification.pdf">technical specification §11.3</a>.</p>
        <h2>Responsibility Boundaries</h2>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Component</th><th>Owns</th><th>Does not own</th></tr></thead>
            <tbody>
              <tr><td>Wallet</td><td>Keys, derivation, local signing, coin selection, fee planning</td><td>Consensus truth or block acceptance</td></tr>
              <tr><td>Full node</td><td>Mempool admission, chain validation, storage, peer sync, canonical state</td><td>User recovery secrets</td></tr>
              <tr><td>Miner</td><td>Template work, nonce search, candidate block submission</td><td>A bypass around full block validation</td></tr>
              <tr><td>Desktop client</td><td>User interface over wallet and node state</td><td>A second consensus engine</td></tr>
              <tr><td>Explorer</td><td>Read-only presentation of indexed node data</td><td>Spendability or chain authority</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="implemented-scope">
        <h2>Implemented Scope</h2>
        <ul>
          <li>Four isolated network modes: mainnet, testnet, regnet, and prunetest.</li>
          <li>Headers-first sync, compact-block relay, reorg handling, pruning, and archive operation.</li>
          <li>Desktop and headless wallet workflows, local message signing, mining, RPC, and HTTP reads.</li>
          <li>Mandatory authenticated encrypted P2P transport on public network modes.</li>
          <li>Public transaction amounts and a visible UTXO graph; P2P encryption does not turn the ledger private.</li>
        </ul>
      </section>
    `
  },

  cryptography: {
    title: "Cryptography",
    eyebrow: "Core Rules",
    summary: "Two implemented, user-selected signature profiles authorize the same ATHO ledger: Lattice Falcon-512 and Hash SLH-DSA-SHAKE-128s. Both profiles are available on mainnet.",
    keywords: ["falcon", "slh-dsa", "sphincs", "crypto agility", "sha3", "post quantum", "ml-kem", "x25519", "chacha20"],
    aliases: ["falcon-512-and-quantum-security", "falcon-512", "quantum-security"],
    topics: [
      { id: "cryptography", title: "Cryptographic Roles" },
      { id: "falcon-512", title: "Falcon-512 Authorization" },
      { id: "crypto-agility", title: "Mainnet Crypto Agility" },
      { id: "quantum-scope", title: "Post-Quantum Scope" }
    ],
    related: [
      { label: "Encrypted P2P", href: "#encrypted-p2p" },
      { label: "Wallets", href: "#wallets" },
      { label: "Security", href: "#security" }
    ],
    content: `
      <section class="docs-section" id="cryptographic-roles">
        <h2>Different Jobs, Different Primitives</h2>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Role</th><th>Current primitive</th></tr></thead>
            <tbody>
              <tr><td>Transaction and wallet message authorization</td><td>Lattice Falcon-512 or Hash SLH-DSA-SHAKE-128s</td></tr>
              <tr><td>Block proof of work and block identifiers</td><td>SHA3-384</td></tr>
              <tr><td>Transaction admission anti-spam</td><td>Profile-aware fee floor</td></tr>
              <tr><td>P2P hybrid key establishment</td><td>Ephemeral X25519 + ML-KEM-768</td></tr>
              <tr><td>P2P key derivation</td><td>HKDF-SHA3-256</td></tr>
              <tr><td>P2P record protection</td><td>ChaCha20-Poly1305</td></tr>
              <tr><td>Encrypted wallet datafile</td><td>PBKDF2-HMAC-SHA256 + AES-256-GCM</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="falcon-512">
        <h2>Transaction Authorization</h2>
        <p>Lattice (Falcon-512) and Hash (SLH-DSA-SHAKE-128s) signatures prove control of spend keys and local address-ownership messages. The protocol binds authorization to the selected network and transaction context.</p>
        <p>Validators enforce the output's chosen profile, exact key and signature encodings, byte limits, weight and signer-group budgets. Both profiles have the key sizes and resource costs listed below. Transaction keys remain separate from the automatic node identity used for P2P authentication.</p>
      </section>
      <section class="docs-section docs-callout" id="crypto-agility">
        <span class="docs-callout-label">Implemented in Launch V1 · mainnet live</span>
        <h2>Falcon-512 + SLH-DSA-SHAKE-128s</h2>
        <p>Both profiles are implemented from genesis in Launch V1. Lattice uses Atho’s frozen Falcon-512 profile; Hash uses Pure FIPS 205 SLH-DSA-SHAKE-128s. Both target NIST Category 1 with different assumptions, signature sizes, and processing costs. Neither is a premium tier or a recovery key for the other. This is not a claim of a FIPS-validated module or final FIPS 206 compatibility.</p>
        <p>This is profile agility, not a two-signature requirement. Each output commits to exactly one profile through a typed lock, and validators must enforce the profile selected when that output was created. A wallet may manage both families from one recovery seed using separate domain-separated HD branches.</p>
        <div class="docs-table-wrap"><table><thead><tr><th>Property</th><th>Falcon-512</th><th>SLH-DSA-SHAKE-128s</th></tr></thead><tbody><tr><td>Foundation</td><td>NTRU lattice</td><td>Stateless hash-based, FIPS 205</td></tr><tr><td>Public key</td><td>897 bytes</td><td>32 bytes</td></tr><tr><td>Private key (encoded)</td><td>1,281 bytes</td><td>64 bytes</td></tr><tr><td>Signature</td><td>666 bytes</td><td>7,856 bytes</td></tr><tr><td>Signature encoding</td><td>Canonical padded Falcon</td><td>Exact FIPS 205</td></tr><tr><td>Security target</td><td>NIST Category 1</td><td>NIST Category 1</td></tr><tr><td>Persistent signing counter</td><td>None (stateless)</td><td>None (stateless)</td></tr><tr><td>Signing randomness</td><td>OS-seeded RNG, including salt</td><td>16-byte OS hedging randomizer</td></tr><tr><td>Address / canonical lock</td><td>53 characters / 33 bytes</td><td>53 characters / 33 bytes</td></tr><tr><td>Human typo check</td><td>XX-XXXX-XXXX-XXXX</td><td>XX-XXXX-XXXX-XXXX</td></tr><tr><td>Work per signer group</td><td>1 unit</td><td>64 units</td></tr><tr><td>Required fee (atoms)</td><td>max(600, raw transaction bytes)</td><td>max(600, transaction vbytes)</td></tr><tr><td>Wallet profile</td><td>Lattice</td><td>Hash</td></tr><tr><td>Implementation status</td><td>Implemented</td><td>Implemented</td></tr></tbody></table></div>
        <p>Key sizes describe encoded cryptographic keys, not a recovery phrase or encrypted wallet file. Neither profile requires a persistent cryptographic signing counter; both still use fresh OS-provided signing randomness. These engineering differences are not a security ranking. The Rust implementation is not a FIPS-validated module.</p>
        <h3>Release assurance</h3>
        <ul><li>Both backends are native Rust with pinned dependencies and profile vectors. Published tests are evidence, not a guarantee of complete security.</li><li>Consensus-safe typed locks, fail-closed unknown profiles, exact size and fee vectors, and deterministic verification budgets.</li><li>Wallet derivation, restore, address-pool, QR, fee, cross-profile payment, reorg, and migration tests.</li><li>Worst-case validation and denial-of-service benchmarks on minimum supported hardware.</li><li>Independent security review before mainnet genesis.</li></ul>
        <p><a href="https://csrc.nist.gov/pubs/fips/205/final" target="_blank" rel="noopener noreferrer">NIST FIPS 205: Stateless Hash-Based Digital Signature Standard</a></p>
      </section>
      <section class="docs-section" id="quantum-scope">
        <h2>Post-Quantum Scope</h2>
        <p>"Post-quantum-aware" is a deliberately bounded claim. Falcon-512, SLH-DSA-SHAKE-128s, and ML-KEM-768 reduce dependence on classical-only public-key assumptions in their assigned roles. X25519 remains in the P2P handshake as a hybrid component, and no software can guarantee that every dependency, endpoint, password, operating system, or future cryptanalytic result is secure.</p>
        <p>Atho does not claim that encrypted P2P makes public transactions private or that implementation choices replace independent cryptographic review.</p>
      </section>
    `
  },

  "monetary-policy": {
    title: "Monetary Policy",
    eyebrow: "Core Rules",
    summary: "Seven finite reward eras issue 15.875 million ATHO, followed by a permanent 0.0625-ATHO miner-security tail.",
    keywords: ["reward", "supply", "soft cap", "tail", "halving", "issuance", "15.875 million", "permanent tail"],
    topics: [
      { id: "monetary-policy", title: "Emission Schedule" },
      { id: "tail-emission", title: "Tail Emission" },
      { id: "supply-cap", title: "Supply Model" }
    ],
    related: [
      { label: "Protocol", href: "#protocol" },
      { label: "Transactions and Fees", href: "#transactions-fees" },
      { label: "Documentation", href: "#current-documentation" }
    ],
    content: `
      <section class="docs-section" id="emission-schedule">
        <h2>Current Emission Schedule</h2>
        <p><a href="./simulator">Open the Monetary Policy Lab</a>: change assumptions and explore live supply, dilution, holdings, mining budgets and fees in one source-grounded page.</p>
        <p>Height 0 is a zero-emission genesis identity anchor. Each finite reward era contains 1,000,000 reward-bearing blocks.</p>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Heights</th><th>Reward</th><th>Era issuance</th><th>Cumulative</th></tr></thead>
            <tbody>
              <tr><td>1-1,000,000</td><td>8 ATHO</td><td>8,000,000</td><td>8,000,000</td></tr>
              <tr><td>1,000,001-2,000,000</td><td>4 ATHO</td><td>4,000,000</td><td>12,000,000</td></tr>
              <tr><td>2,000,001-3,000,000</td><td>2 ATHO</td><td>2,000,000</td><td>14,000,000</td></tr>
              <tr><td>3,000,001-4,000,000</td><td>1 ATHO</td><td>1,000,000</td><td>15,000,000</td></tr>
              <tr><td>4,000,001-5,000,000</td><td>0.5 ATHO</td><td>500,000</td><td>15,500,000</td></tr>
              <tr><td>5,000,001-6,000,000</td><td>0.25 ATHO</td><td>250,000</td><td>15,750,000</td></tr>
              <tr><td>6,000,001-7,000,000</td><td>0.125 ATHO</td><td>125,000</td><td>15,875,000 soft cap</td></tr>
              <tr><td>7,000,001 onward</td><td>0.0625 ATHO</td><td>56,301.25 per protocol year</td><td>Permanent tail</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="supply-projection"><h2>Supply over 100 years</h2><p>A deterministic projection at 900,820 whole blocks per 365-day protocol year, not a prediction of calendar mining. Genesis issues zero; seven finite eras lead to a 15.875-million soft cap, then the permanent tail continues. There is no hard maximum.</p><picture><source media="(max-width: 700px)" srcset="./assets/files/supply-100-years-mobile.svg"><img class="supply-chart" src="./assets/files/supply-100-years.svg" alt="ATHO supply rises through seven finite eras, reaches 15.875 million after approximately 7.77 protocol years, then grows slowly through the permanent tail to 21,067,625 ATHO at year 100." width="1000" height="400" loading="lazy"></picture><div data-supply-table></div><p><a href="./assets/files/supply-100-years.json" download>Download all 101 annual data points (JSON)</a>. Annual tail issuance is constant at 56,301.25 ATHO under this annualization; its percentage of outstanding supply declines.</p></section>
      <section class="docs-section" id="tail-emission">
        <h2>Permanent Tail Reward</h2>
        <p>At the 35-second target, protocol annualization uses 900,820 whole blocks per 365-day year. The 0.0625 ATHO tail therefore projects 56,301.25 ATHO of annual issuance. Actual calendar issuance follows blocks produced, not a wall-clock minting process.</p>
      </section>
      <section class="docs-section" id="supply-cap">
        <h2>No Premine, 15.875 Million Soft Cap</h2>
        <p>The finite eras issue exactly 15,875,000 ATHO through height 7,000,000. This is a soft-cap milestone, not a hard maximum. The permanent tail begins at height 7,000,001; its absolute target-cadence issuance remains constant while percentage inflation declines as the total supply grows.</p>
      </section>
    `
  },

  "transactions-fees": {
    title: "Transactions and Fees",
    eyebrow: "Payments",
    summary: "Atho transactions spend public UTXOs, use exact atom values, and pay a deterministic profile-aware fee floor.",
    keywords: ["transactions", "fees", "atoms", "utxo", "mempool", "dust"],
    aliases: ["units-and-fees", "transactions", "mempool", "utxo-model"],
    topics: [
      { id: "transactions-fees", title: "Transaction Lifecycle" },
      { id: "fee-rules", title: "Fee Rules" },
      { id: "transaction-admission", title: "Transaction Admission" },
      { id: "confirmation-policy", title: "Confirmation Policy" }
    ],
    related: [
      { label: "Wallets", href: "#wallets" },
      { label: "Monetary Policy", href: "#monetary-policy" },
      { label: "Nodes and Mining", href: "#nodes-mining" }
    ],
    content: `
      <section class="docs-section" id="transaction-lifecycle">
        <h2>Transaction Lifecycle</h2>
        <pre><code>wallet selects mature UTXOs
  -&gt; builds outputs and change
  -&gt; signs the network-bound transaction with the selected input profile
  -&gt; pays the deterministic profile-aware fee floor
  -&gt; submits through local RPC/API
  -&gt; node performs mempool validation
  -&gt; peers relay inside encrypted P2P sessions
  -&gt; miner includes the transaction
  -&gt; every node validates the containing block</code></pre>
        <p>Multi-recipient sends, custom or rotated change, coin control, optional tips, and dry-run workflows are available through the wallet stack.</p>
        <p>Normal desktop Send automatically considers both enabled profiles in the open wallet. If one profile cannot cover the payment and fees, one review can approve the required separate, profile-homogeneous transactions. Max uses the combined eligible fee-inclusive budget. Advanced Send retains source/profile and input controls. Change belongs to each part’s source profile. Independent parts are not atomic: check accepted transaction IDs and history before retrying an unpaid remainder.</p>
      </section>
      <section class="docs-section" id="fee-rules">
        <h2>Fee and Output Rules</h2>
        <ul>
          <li>Required fee: Lattice <code>max(600, raw transaction bytes)</code> atoms; Hash <code>max(600, transaction vbytes)</code> atoms. Hash vbytes apply the consensus witness discount; larger signatures still affect size and verification work.</li>
          <li>Optional miner tips may be added above the required floor.</li>
          <li>Standard output minimum: 100 atoms.</li>
          <li>Consensus amounts are integer atoms; clients must not use floating-point values for acceptance logic.</li>
          <li>Fees are paid to the miner and are not burned by the current rules.</li>
        </ul>
      </section>
      <section class="docs-section" id="transaction-admission">
        <h2>Transaction Admission</h2>
        <p>Atho does not require sender-side transaction proof of work. Non-coinbase transactions pay a profile-aware minimum of at least 600 atoms. Lattice uses raw serialized bytes; Hash uses consensus transaction vbytes. Nodes still enforce canonical encoding, signatures, UTXO ownership, maturity, conflicts, bounds, and mempool policy before relay.</p>
      </section>
      <section class="docs-section" id="confirmation-policy">
        <h2>Exact payment example</h2>
        <p>For one input, two outputs, and one owner group: Lattice serializes to 1,800 raw bytes / 595 vbytes and pays at least 1,800 atoms. Hash serializes to 8,125 raw bytes / 2,176 vbytes and pays at least 2,176 atoms. Optional tips are additional. Different transaction shapes change these numbers.</p>
        <p>The ASWB shared verification budget charges 1 unit per Lattice group and 64 per Hash group, within 31,000–93,000 units according to the active virtual limit. Cache hits still count. Equal feature support does not mean equal packing density or guaranteed inclusion priority.</p>
        <h3>Development capacity model</h3>
        <p>ASWB-01 models 1,669 / 5,009 Lattice, 458 / 1,375 Hash, or 718 / 2,158 equal-count mixed payments at 1M / 3M vbytes. Counts include canonical block overhead and exclude coinbase. These are packing ceilings, not measured throughput or latency guarantees. Development activation does not complete mainnet performance qualification.</p>
        <h3>Measured, not promised</h3>
        <p>The short 10 December 2026 development smoke benchmark on an Intel Core i3-2100 (2 cores / 4 threads, 7.7 GiB usable RAM, no AVX2) measured median signing of 4.636 ms / 4,280.086 ms and uncached verification of 0.120 ms / 3.358 ms for Lattice / Hash. It used three signs and 32 verifies with optimized vendored crypto, not a release full-node workload. Modern-system percentage improvement is not measured. Sustained network, adversarial-load, and platform testing remain release work.</p>
        <h2>Confirmation Policy</h2>
        <p>Consensus permits a normal UTXO to become spendable after one confirmation. The official wallet defaults to six confirmations; higher-value workflows can choose a stricter policy. Coinbase outputs require 200 blocks before spending.</p>
      </section>
    `
  },

  wallets: {
    title: "Wallets",
    eyebrow: "Wallets and Tools",
    summary: "Desktop and headless wallets derive addresses, protect local secrets, build transactions, sign messages, and query node-owned chain state.",
    keywords: ["wallet", "encryption", "aes", "pbkdf2", "mnemonic", "backup", "offline", "psat", "coin control", "message signing"],
    aliases: ["message-signing"],
    topics: [
      { id: "wallets", title: "Wallet Model" },
      { id: "wallet-encryption", title: "Wallet Encryption at Rest" },
      { id: "wallet-backups", title: "Recovery and Backups" },
      { id: "offline-signing", title: "Offline Signing and PSAT" },
      { id: "offline-addresses", title: "Offline Receive Addresses" },
      { id: "wallet-privacy", title: "Wallet Privacy Limits" }
    ],
    related: [
      { label: "Headless Binaries", href: "#headless-binaries" },
      { label: "Transactions and Fees", href: "#transactions-fees" },
      { label: "Security", href: "#security" }
    ],
    content: `
      <section class="docs-section" id="wallet-model">
        <h2>Wallet Model</h2>
        <p>Atho supports both Lattice and Hash wallets, HD receive and change paths, multiple named wallets, wallet-specific address books, coin control, multi-recipient sends, and local message signing. Wallets support 12-, 24-, and 48-word recovery phrases. The wallet owns keys and asks the node for validated UTXOs and activity instead of treating local UI state as chain truth.</p>
        <p>Both profiles use 53-character addresses with the same network prefixes and display-only typo-check format <code>XX-XXXX-XXXX-XXXX</code>. Software can decode the profile; the matching visual format does not make it secret. Both can pay either address type. Inputs in one transaction must use a single profile; separate owner groups require separate signatures.</p><p>Create Wallet defaults to <strong>Both profiles, one recovery phrase</strong>. Advanced creates a single-profile Lattice or Hash wallet. Import offers the same Both/Single choices; encrypted-file import preserves the recorded scope automatically. Existing dual-profile wallets stay dual.</p><p>Keep the mode, original network, phrase, and exact optional seed passphrase with your recovery instructions. The wallet-encryption password is separate. Words do not encode scope: restoring Both is the fallback if unsure. Wrong profile, network, passphrase, or insufficient scan coverage may show an empty wallet. A mnemonic restores keys, not labels or issued-index history; preserve encrypted backups and extend discovery across unused gaps when needed.</p>
      </section>
      <section class="docs-section" id="wallet-encryption">
        <h2>Wallet Encryption at Rest</h2>
        <div class="docs-table-wrap">
          <table>
            <tbody>
              <tr><th>Cipher</th><td>AES-256-GCM authenticated encryption</td></tr>
              <tr><th>Password derivation</th><td>PBKDF2-HMAC-SHA256, 600,000 iterations</td></tr>
              <tr><th>Per-file randomness</th><td>16-byte salt and 12-byte nonce</td></tr>
              <tr><th>Write behavior</th><td>Temporary file, sync, atomic rename, directory sync</td></tr>
              <tr><th>Unix permissions</th><td>Owner-only mode 0600</td></tr>
            </tbody>
          </table>
        </div>
        <p>The current desktop create/import flow requires a non-empty wallet password. Release-mode headless wallets also require encryption. The explicit <code>--allow-plaintext</code> escape hatch is restricted to regnet or developer builds and must never be used for funded wallets.</p>
        <p>Encryption protects a stolen file against offline reading only to the strength of the password and implementation. It cannot protect an unlocked wallet on a compromised running computer, screen capture, keylogging, memory extraction, or a stolen recovery phrase.</p>
      </section>
      <section class="docs-section" id="wallet-backups">
        <h2>Recovery and Backups</h2>
        <ul>
          <li>Record the recovery phrase offline and verify it before funding a wallet.</li>
          <li>Use a strong unique wallet password; it is not a replacement for the recovery phrase.</li>
          <li>Export an encrypted <code>wallet.datafile</code> backup for complete-state migration and verify it before relying on it.</li>
          <li>Keep encrypted backups on more than one device or medium. Restoring requires the existing password and never silently overwrites another wallet.</li>
          <li>Never place phrases, passwords, or decrypted wallet files in source control, chat, screenshots, shell history, or cloud notes.</li>
        </ul>
        <p>A recovery phrase reconstructs deterministic keys. An encrypted datafile also preserves wallet indexes, labels, address state, and settings, so both recovery paths are useful. The node continues validating and relaying while a wallet is locked; private-key operations require an unlock.</p>
      </section>
      <section class="docs-section" id="offline-signing">
        <h2>Offline Signing and PSAT</h2>
        <p>PSAT V1 lets an online coordinator prepare an unsigned payment, an offline wallet independently verify authenticated complete previous transactions and sign it, and the online system finalize and broadcast it. Files bind to the network, genesis, reference height, outputs, fees, and signer request.</p>
        <p>The desktop provides an offline mode with no Atho node backend or RPC polling. The headless wallet permits local PSAT inspection, signing, combining, and finalization under <code>--offline</code> while rejecting commands that require network access. Offline signing isolates keys; it does not hide public transaction data or disable unrelated operating-system networking.</p>
      </section>
      <section class="docs-section" id="offline-addresses">
        <h2>Offline Receive-Address Export</h2>
        <p>The desktop advanced wallet page can reserve and export numbered public receive-address batches as a checksummed, read-only text file. The wallet persists the advanced receive index and warns when a requested batch exceeds the configured recovery window. The file contains no private keys, but the updated encrypted wallet and an adequate recovery scan window remain important.</p>
      </section>
      <section class="docs-section" id="wallet-privacy">
        <h2>Wallet Privacy Limits</h2>
        <p>Receive/change rotation and coin control can reduce avoidable address reuse, but Atho currently settles on a transparent ledger. Amounts, output relationships, and confirmed transaction history remain public. P2P transport encryption hides wire content from passive observers; it does not hide the final chain graph.</p>
      </section>
    `
  },

  "headless-binaries": {
    title: "Headless Binaries",
    eyebrow: "Wallets and Tools",
    summary: "Seven focused binaries cover node, RPC, mining, wallet, address, snapshot-audit, and pool workflows without launching the desktop client.",
    keywords: ["headless", "binaries", "athod", "atho-cli", "atho-mine", "atho-wallet", "atho-address", "atho-snapshot", "atho-pool"],
    aliases: ["headless-wallet-and-cli", "command-catalog", "setup", "setup-launchers"],
    topics: [
      { id: "headless-binaries", title: "Binary Overview" },
      { id: "build-headless", title: "Build the Headless Stack" },
      { id: "athod", title: "athod Full Node" },
      { id: "atho-cli", title: "atho-cli RPC Client" },
      { id: "atho-mine", title: "atho-mine Miner" },
      { id: "atho-wallet", title: "atho-wallet" },
      { id: "atho-address", title: "atho-address" },
      { id: "atho-snapshot", title: "atho-snapshot" },
      { id: "atho-pool", title: "atho-pool" },
      { id: "headless-security", title: "Headless Security Boundaries" }
    ],
    related: [
      { label: "Nodes and Mining", href: "#nodes-mining" },
      { label: "RPC and API", href: "#rpc-api" },
      { label: "Operations", href: "#operations" }
    ],
    content: `
      <section class="docs-section" id="binary-overview">
        <h2>Binary Overview</h2>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Binary</th><th>Purpose</th><th>Typical host</th></tr></thead>
            <tbody>
              <tr><td><code>athod</code></td><td>Validation, storage, mempool, encrypted P2P, RPC, HTTP API, templates</td><td>Server or workstation</td></tr>
              <tr><td><code>atho-cli</code></td><td>Authenticated local RPC commands and formatted operator output</td><td>Same host as the node</td></tr>
              <tr><td><code>atho-mine</code></td><td>CPU/GPU template work and block submission</td><td>Miner host with protected node access</td></tr>
              <tr><td><code>atho-wallet</code></td><td>Create, restore, inspect, query, send, and sign without a GUI</td><td>Protected wallet workstation</td></tr>
              <tr><td><code>atho-address</code></td><td>Inspect or deterministically derive Base56 addresses</td><td>Offline or controlled tooling host</td></tr>
              <tr><td><code>atho-snapshot</code></td><td>Export, inspect, replay, and compare reproducible UTXO snapshot reports</td><td>Independent archive operator</td></tr>
              <tr><td><code>atho-pool</code></td><td>Encrypted authenticated pool jobs, shares, failover, and accounting input</td><td>Pool gateway or miner host</td></tr>
            </tbody>
          </table>
        </div>
        <p><code>atho-qt</code> is the desktop client and <code>atho-setup</code> is the graphical installer. Development-only attack and benchmark binaries require the <code>devtools</code> feature and are not normal operator tools.</p>
      </section>
      <section class="docs-section" id="build-headless">
        <h2>Build the Headless Stack</h2>
        <pre><code>cargo build --release -p atho-node -p atho-wallet

./target/release/athod --help
./target/release/atho-cli --help
./target/release/atho-mine --help
./target/release/atho-wallet --help
./target/release/atho-address --help
./target/release/atho-snapshot help
./target/release/atho-pool help</code></pre>
        <p>Use regnet for disposable local operation:</p>
        <pre><code>./target/release/athod --network regnet
./target/release/atho-cli --network regnet getblockchaininfo</code></pre>
      </section>
      <section class="docs-section" id="athod">
        <h2>athod: Full Node Runtime</h2>
        <pre><code>./target/release/athod \
  --network regnet \
  --data-dir /srv/atho/regnet \
  --rpc-addr 127.0.0.1:9210 \
  --p2p-addr 0.0.0.0:9200</code></pre>
        <p>Operator subcommands include <code>status</code>, <code>logs</code>, <code>verify</code>, and an explicit destructive <code>wipe</code> flow. <code>--archive</code> retains full historical block data. The obsolete <code>--public-rpc</code> flag is rejected.</p>
      </section>
      <section class="docs-section" id="atho-cli">
        <h2>atho-cli: Local RPC Control</h2>
        <pre><code>./target/release/atho-cli --network regnet --cookie-auth getblockchaininfo
./target/release/atho-cli --network regnet --cookie-auth getpeerinfo --format table
./target/release/atho-cli help getblocktemplate</code></pre>
        <p>The CLI supports cookie authentication or configured HMAC RPC credentials and can format results as JSON, pretty JSON, or tables. Keep it on the same trusted host or inside an encrypted operator tunnel.</p>
      </section>
      <section class="docs-section" id="atho-mine">
        <h2>atho-mine: Dedicated Miner</h2>
        <pre><code>./target/release/atho-mine \
  --network regnet \
  --rpc-addr 127.0.0.1:9210 \
  --reward-address &lt;REGNET_BASE56_ADDRESS&gt; \
  --backend auto \
  --cores 4 \
  --loop</code></pre>
        <p>Backends are <code>cpu</code>, <code>gpu</code>, and <code>auto</code>. GPU support depends on the matching build feature and compatible hardware. Mining still submits candidate blocks through the node's full validation path.</p>
      </section>
      <section class="docs-section" id="atho-wallet">
        <h2>atho-wallet: Headless Wallet</h2>
        <pre><code>read -rsp 'Wallet password: ' ATHO_WALLET_PASSWORD
export ATHO_WALLET_PASSWORD

./target/release/atho-wallet create regnet \
  --out ./regnet-wallet.datafile \
  --words 24 \
  --wallet-password-env ATHO_WALLET_PASSWORD

./target/release/atho-wallet receive \
  --wallet ./regnet-wallet.datafile \
  --wallet-password-env ATHO_WALLET_PASSWORD

./target/release/atho-wallet balance \
  --wallet ./regnet-wallet.datafile \
  --network regnet \
  --cookie-auth \
  --wallet-password-env ATHO_WALLET_PASSWORD</code></pre>
        <p>The wallet also supports encrypted backup/restore, offline PSAT V1 inspection and signing, address lists, UTXO lists, multi-recipient sends, oversized-payment planning, message signing/verification, custom inputs, optional tips, custom change, confirmation policy, and dry-run review.</p>
      </section>
      <section class="docs-section" id="atho-address">
        <h2>atho-address: Address Tooling</h2>
        <pre><code>./target/release/atho-address inspect &lt;BASE56_ADDRESS&gt;
./target/release/atho-address generate regnet \
  --phrase '&lt;MNEMONIC&gt;' \
  --count 5</code></pre>
        <p>Passing a mnemonic on the command line can expose it through process lists or shell history. Prefer a protected offline environment and clear history when sensitive material has been handled.</p>
      </section>
      <section class="docs-section" id="atho-snapshot">
        <h2>atho-snapshot: Independent Checkpoint Audit</h2>
        <p>Archive operators can export a full snapshot and signed review report, independently inspect it through full consensus replay, and compare reports for exact network, ruleset, height, tip, UTXO count, supply, and commitment agreement. No public checkpoint is active until independent operators reproduce and review the same commitment.</p>
      </section>
      <section class="docs-section" id="atho-pool">
        <h2>atho-pool: Mining Pool Gateway</h2>
        <p>Atho Pool Protocol v1 places a separate encrypted gateway above <code>getblocktemplate</code> and <code>submitblock</code>. It authenticates workers, assigns isolated nonce ranges, cancels stale jobs, rejects duplicate shares, independently checks shares on CPU, supports failover pools, and writes an atomic accounting ledger. It follows Stratum V2 security goals but is not Stratum V2 wire-compatible; custody and payouts remain a separate reviewed wallet process.</p>
      </section>
      <section class="docs-section" id="headless-security">
        <h2>Headless Security Boundaries</h2>
        <ul>
          <li>Bind raw RPC and the in-process HTTP API to loopback only.</li>
          <li>Use cookie auth locally; keep cookie and config files owner-only.</li>
          <li>Use SSH, WireGuard, or a same-host TLS gateway for remote administration.</li>
          <li>Run the wallet separately from public node infrastructure when operational risk justifies isolation.</li>
          <li>Use service users, explicit data directories, backups, log rotation, monitoring, and verified release hashes.</li>
        </ul>
      </section>
    `
  },

  "nodes-mining": {
    title: "Nodes and Mining",
    eyebrow: "Nodes and Network",
    summary: "athod owns validation and chain state; miners consume node templates and submit complete candidate blocks for validation.",
    keywords: ["node", "mining", "athod", "templates", "cpu", "gpu", "peers"],
    aliases: ["nodes", "mining", "mining-rpc-and-operator-endpoints", "configuration"],
    topics: [
      { id: "nodes-mining", title: "Node Responsibilities" },
      { id: "mining-flow", title: "Mining Flow" },
      { id: "pool-integration", title: "Pool Integration" },
      { id: "node-configuration", title: "Node Configuration" }
    ],
    related: [
      { label: "Headless Binaries", href: "#headless-binaries" },
      { label: "Encrypted P2P", href: "#encrypted-p2p" },
      { label: "Storage and Sync", href: "#storage-sync" }
    ],
    content: `
      <section class="docs-section" id="node-responsibilities">
        <h2>Full Node Responsibilities</h2>
        <ul>
          <li>Decode and validate canonical transactions and blocks.</li>
          <li>Maintain UTXO, transaction, block, peer, mempool, and chain indexes.</li>
          <li>Synchronize headers first, recover compact blocks, and fall back to full blocks safely.</li>
          <li>Enforce network identity, block proof of work, signatures, profile-aware fees, maturity, conflicts, and resource limits.</li>
          <li>Expose authenticated loopback RPC and a loopback HTTP API.</li>
        </ul>
      </section>
      <section class="docs-section" id="mining-flow">
        <h2>Mining Flow</h2>
        <pre><code>miner requests template
  -&gt; node selects validated mempool entries
  -&gt; miner searches SHA3-384 proof of work
  -&gt; miner submits candidate block
  -&gt; node performs complete block validation
  -&gt; accepted block updates durable state and relays</code></pre>
        <p>Mainnet and testnet mining require an explicit same-network reward address. The coinbase claims the scheduled subsidy plus included fees and matures after 200 blocks.</p>
      </section>
      <section class="docs-section" id="pool-integration">
        <h2>Production Pool Boundary</h2>
        <p><code>atho-pool</code> can run beside a synced <code>athod</code> node while keeping administrative RPC on loopback. Existing pool software can invoke the gateway or implement the bounded versioned messages documented in the source. Every network-target candidate still enters the node through <code>submitblock</code> and receives complete independent consensus validation.</p>
        <p>Worker accounting is not a payout wallet. Pool operators must reconcile immutable share intervals into reviewed payout batches and preserve transaction IDs before marking an interval paid.</p>
      </section>
      <section class="docs-section" id="node-configuration">
        <h2>Configuration Sources</h2>
        <p>Want other peers to connect to your desktop node? Follow the <a href="./public-node">illustrated public-node guide</a> for Portmap.io, OpenVPN, the mainnet P2P port, explicit endpoint advertisement and safe inbound verification. No mining is required.</p>
        <p>Atho accepts command-line flags, environment variables, and an optional owner-only <code>atho.conf</code>. Use explicit per-network data roots and never point two incompatible rule sets at the same storage.</p>
        <p>Public P2P may bind a reachable interface. RPC and HTTP control interfaces may not.</p>
      </section>
    `
  },

  "encrypted-p2p": {
    title: "Encrypted P2P",
    eyebrow: "Nodes and Network",
    summary: "Public network modes require authenticated PQC-hybrid transport for every direct Atho peer connection.",
    keywords: ["p2p", "end to end", "encryption", "ml-kem", "x25519", "chacha", "rekey", "peerauth"],
    aliases: ["peer-network", "p2p-encryption", "network-privacy"],
    topics: [
      { id: "encrypted-p2p", title: "Encrypted Transport" },
      { id: "p2p-handshake", title: "Handshake Sequence" },
      { id: "p2p-protections", title: "Transport Protections" },
      { id: "privacy-limits", title: "What Encryption Does Not Hide" },
      { id: "ip-privacy-deployment", title: "Optional IP-Privacy Layers" },
      { id: "p2p-policy", title: "Required Encryption Policy" }
    ],
    related: [
      { label: "Cryptography", href: "#cryptography" },
      { label: "RPC and API", href: "#rpc-api" },
      { label: "Security", href: "#security" }
    ],
    content: `
      <section class="docs-section docs-callout" id="encrypted-p2p-summary">
        <span class="docs-callout-label">Implemented</span>
        <h2>Protocol messages are encrypted before exchange.</h2>
        <p>A direct Atho node-to-node connection establishes transport keys first. Version negotiation, peer authentication, inventory, transactions, blocks, headers, compact relay, and sync messages then travel as authenticated encrypted records.</p>
      </section>
      <section class="docs-section" id="p2p-handshake">
        <h2>Handshake Sequence</h2>
        <pre><code>TCP connection
  -&gt; fixed-size X25519 + ML-KEM-768 transport handshake
  -&gt; network-bound HKDF-SHA3-256 key derivation
  -&gt; ChaCha20-Poly1305 encrypted records begin
  -&gt; encrypted Falcon-512 peerauth exchange
  -&gt; encrypted version / verack
  -&gt; encrypted sync and relay traffic</code></pre>
        <p>The initial fixed-size key-establishment records are not Atho application frames. They carry ephemeral public material and randomness needed to derive the encrypted session.</p>
      </section>
      <section class="docs-section" id="p2p-protections">
        <h2>Transport Protections</h2>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Layer</th><th>Current behavior</th></tr></thead>
            <tbody>
              <tr><td>Hybrid agreement</td><td>X25519 and ML-KEM-768 secrets are combined in a network-bound transcript.</td></tr>
              <tr><td>Authenticated records</td><td>ChaCha20-Poly1305 detects ciphertext modification and authenticates each record.</td></tr>
              <tr><td>Directional keys</td><td>Client-to-server and server-to-client keys, nonce prefixes, and length masks are separated.</td></tr>
              <tr><td>Node identity</td><td>Falcon-512 signs the transcript, role, feature block, and node fingerprint inside the encrypted session.</td></tr>
              <tr><td>Fingerprint reduction</td><td>No plaintext Atho frame header; encrypted lengths are masked and small records receive up to 31 bytes of random padding.</td></tr>
              <tr><td>Rekeying</td><td>Each direction rekeys after 1,000,000 records or 1 GiB.</td></tr>
              <tr><td>Origin timing</td><td>Small encrypted transaction-inventory batches reduce exact first-seen timing.</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="privacy-limits">
        <h2>What "End to End" Means Here</h2>
        <p>The transport is end-to-end for the <strong>two endpoints of one direct TCP peer connection</strong>. Every relay hop decrypts the message it received, validates it, and creates a separately encrypted connection to another peer. It is not origin-to-final-recipient onion encryption across the whole network.</p>
        <p>The transport hides message content from passive observers and detects tampering on that link. It does not hide:</p>
        <ul>
          <li>the IP addresses of directly connected peers;</li>
          <li>connection timing, duration, and total byte volume;</li>
          <li>data from the peer after that peer decrypts its own hop;</li>
          <li>public transaction amounts, addresses, or the confirmed UTXO graph;</li>
          <li>compromise of either endpoint, its memory, logs, or operating system.</li>
        </ul>
      </section>
      <section class="docs-section" id="ip-privacy-deployment">
        <h2>Optional IP-Privacy Layers</h2>
        <p>Atho protects P2P message content, but it does not include a built-in Tor, SOCKS, VPN, or proxy mode. Operators can add a deployment-layer boundary by running a public node on a VPS, or keeping it on a local machine and routing outbound TCP through an operator-managed VPN, TCP proxy, or properly configured Tor-compatible transparent gateway.</p>
        <p>Direct peers see the egress endpoint used for that connection. Confirm that listen, advertise, firewall, DNS, and routing settings do not reveal or bypass a protected home address. A VPS or VPN with controlled port forwarding is generally the clearest option for a publicly reachable node; transparent proxy or Tor gateway configurations require platform-specific testing before use.</p>
      </section>
      <section class="docs-section" id="p2p-policy">
        <h2>Required Encryption Policy</h2>
        <p>Mainnet, testnet, and prunetest require encrypted transport and ignore plaintext downgrade attempts. Only regnet protocol diagnostics can explicitly set <code>ATHO_P2P_TRANSPORT_ENCRYPTION=off</code>. Peers must advertise the full-block, full-witness, and <code>NODE_PQC_TRANSPORT</code> capabilities needed by the current protocol.</p>
      </section>
    `
  },

  "rpc-api": {
    title: "RPC and API",
    eyebrow: "Nodes and Network",
    summary: "RPC and HTTP are local control interfaces, not part of the encrypted P2P transport, and the runtime enforces loopback binding.",
    keywords: ["rpc", "api", "http", "tls", "loopback", "cookie", "authentication"],
    aliases: ["http-api", "api", "rpc"],
    topics: [
      { id: "rpc-api", title: "Control-Plane Boundary" },
      { id: "rpc-security", title: "RPC Security" },
      { id: "http-api", title: "HTTP API" },
      { id: "remote-operations", title: "Remote Operations" }
    ],
    related: [
      { label: "Headless Binaries", href: "#headless-binaries" },
      { label: "Encrypted P2P", href: "#encrypted-p2p" },
      { label: "Security", href: "#security" }
    ],
    content: `
      <section class="docs-section docs-callout" id="control-plane-boundary">
        <span class="docs-callout-label">Important boundary</span>
        <h2>P2P is encrypted; raw RPC and HTTP are not.</h2>
        <p>The runtime therefore refuses non-loopback RPC and in-process HTTP API binds. Password or cookie authentication controls who may issue RPC commands, but authentication by itself does not encrypt network traffic.</p>
      </section>
      <section class="docs-section" id="rpc-security">
        <h2>RPC Security</h2>
        <ul>
          <li>Default address: <code>127.0.0.1</code> with a network-specific RPC port.</li>
          <li>Cookie authentication or configured HMAC credentials protect local requests.</li>
          <li><code>--public-rpc</code> is no longer supported and is rejected.</li>
          <li>Wallet, admin, mining, and node commands must remain inside a trusted operator boundary.</li>
        </ul>
      </section>
      <section class="docs-section" id="http-api">
        <h2>HTTP API</h2>
        <p>The HTTP API defaults to <code>127.0.0.1:8080</code>. Read endpoints cover health, chain status, explorer indexes, mempool, fees, supply, peers, mining status, and metrics. Write routes are feature-gated, but the server remains loopback-only regardless of route selection.</p>
        <p>Mobile/light-client interfaces include canonical headers, inclusion proofs, batched outpoint status, matched raw blocks, tip-consistent wallet synchronization, persisted <code>atho-gcs-v1</code> compact filters, and the durable <code>/api/v1/network/changes</code> cursor. <code>/api/v1/events</code> provides WebSocket notifications; recover gaps through the durable cursor. Pruned nodes may lack old block bodies/proofs. Outpoint status is not an authenticated non-spend proof; informational checkpoints are not trusted consensus anchors. Compare independently operated nodes and use HTTPS with route and rate limits. Broadcast is opt-in with <code>ATHO_API_WALLET_ENABLED=1</code>.</p><p>The public website does not expose raw RPC, wallet writes, or mining routes. A production Explorer deployment must terminate TLS, apply request and connection limits, and forward only approved read routes to a loopback API.</p>
      </section>
      <section class="docs-section" id="remote-operations">
        <h2>Remote Operations</h2>
        <p>Use an encrypted boundary such as SSH port forwarding, WireGuard, or a same-host TLS reverse proxy that forwards only to loopback. Apply least privilege, rate limits, origin controls, and route restrictions at that boundary. Never expose raw Atho RPC directly to the public internet.</p>
      </section>
    `
  },

  "network-status": {
    title: "Network Status",
    eyebrow: "Nodes and Network",
    summary: "Network modes are isolated in code. The public Explorer currently follows testnet; mainnet remains a separate network.",
    keywords: ["network", "status", "mainnet", "testnet", "regnet", "prunetest", "ports"],
    aliases: ["mainnet-vs-testnet", "testnet", "getting-testnet-atho", "network-modes"],
    topics: [
      { id: "network-status", title: "Current Network Status" },
      { id: "network-modes", title: "Network Modes" },
      { id: "mainnet-explorer", title: "Public Explorer" }
    ],
    related: [
      { label: "Storage and Sync", href: "#storage-sync" },
      { label: "Operations", href: "#operations" },
      { label: "Explorer Status", href: "https://explorer.atho.io/" }
    ],
    content: `
      <section class="docs-section" id="current-network-status">
        <h2>Current Status</h2>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Mode</th><th>P2P / RPC</th><th>Current public status</th></tr></thead>
            <tbody>
              <tr><td>Mainnet</td><td>56000 / 9010</td><td>Mainnet live · Atho Core v1.0.1</td></tr>
              <tr><td>Testnet</td><td>9100 / 9110</td><td>Public testnet offline; configure explicit peers for private testing</td></tr>
              <tr><td>Regnet</td><td>9200 / 9210</td><td>Available for local deterministic development</td></tr>
              <tr><td>Prunetest</td><td>9300 / 9310</td><td>Available for isolated storage/pruning tests</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="network-modes">
        <h2>Isolation</h2>
        <p>Each mode has a distinct consensus ID, visible address prefix, P2P magic, genesis anchor, default ports, and storage root. Transactions and signatures bind to network identity so artifacts cannot be replayed as valid payments on another mode.</p>
      </section>
      <section class="docs-section" id="mainnet-explorer">
        <h2>Public Explorer</h2>
        <p><a href="https://explorer.atho.io/">Open the Atho Explorer</a> to search mainnet blocks, transactions and addresses, inspect the mempool, and follow indexed holder, mining and network statistics. Mainnet is live and producing blocks. The explorer uses validating archive nodes and read-only HTTPS gateways with bounded failover; its API checks the genesis and network identity. Public testnet is offline and never displays mainnet data under its label.</p>
      </section>
    `
  },

  "storage-sync": {
    title: "Storage and Sync",
    eyebrow: "Nodes and Network",
    summary: "Nodes validate before committing, isolate every network's data, and support pruned or archive operation.",
    keywords: ["storage", "sync", "lmdb", "pruning", "archive", "reorg", "data directory"],
    aliases: ["storage-and-sync"],
    topics: [
      { id: "storage-sync", title: "Storage Model" },
      { id: "sync-path", title: "Sync Path" },
      { id: "validated-snapshots", title: "Validated Snapshots" },
      { id: "data-safety", title: "Data Safety" }
    ],
    related: [
      { label: "Nodes and Mining", href: "#nodes-mining" },
      { label: "Network Status", href: "#network-status" },
      { label: "Operations", href: "#operations" }
    ],
    content: `
      <section class="docs-section" id="storage-model">
        <h2>Storage Model</h2>
        <p>Atho combines flat block archives with LMDB-backed indexed state for UTXOs, headers, blocks, transactions, peers, mempool data, and metadata. Archive mode retains full history; pruned operation can discard old block bodies while preserving current validated state and retained recent history.</p>
      </section>
      <section class="docs-section" id="sync-path">
        <h2>Validation-First Sync</h2>
        <p>Nodes synchronize contextual headers, adapt download windows to peer performance, request compact or full blocks, prepare bounded validation work in parallel, and commit chainstate in order. Full-history and limited-history signaling prevents pruned peers from receiving unavailable historical assignments. Peer messages are inputs to local validation, never authority by themselves.</p>
      </section>
      <section class="docs-section" id="validated-snapshots">
        <h2>Validated Snapshot Readiness</h2>
        <p>The code can reproduce, inspect, fully replay, and compare UTXO snapshot bundles. Public-network activation additionally requires a release-pinned file hash and a compiled audited height, tip, and UTXO commitment reproduced by independent archive operators. The current public checkpoint list is intentionally empty, so the website does not offer an active snapshot download yet.</p>
      </section>
      <section class="docs-section" id="data-safety">
        <h2>Data Safety</h2>
        <ul>
          <li>Use a different data root for every network and incompatible ruleset.</li>
          <li>Back up wallet files independently from replaceable chain data.</li>
          <li>Use <code>athod verify</code> and clean shutdowns before assuming local state is healthy.</li>
          <li>Use the explicit <code>athod wipe</code> flow only after checking network and data-directory targets.</li>
          <li>Do not reuse an earlier testnet database when a later network publishes incompatible chain rules.</li>
        </ul>
      </section>
    `
  },

  security: {
    title: "Security",
    eyebrow: "Build and Review",
    summary: "Atho layers strict validation, encrypted P2P, wallet datafile protection, network isolation, and conservative control-plane defaults without claiming perfect security.",
    keywords: ["security", "audit", "privacy", "replay", "threat model", "wallet theft"],
    aliases: ["replay-protection"],
    topics: [
      { id: "security", title: "Security Model" },
      { id: "replay-protection", title: "Replay Protection" },
      { id: "security-assurance", title: "Assurance Status" },
      { id: "responsible-disclosure", title: "Responsible Disclosure" }
    ],
    related: [
      { label: "Encrypted P2P", href: "#encrypted-p2p" },
      { label: "Wallets", href: "#wallets" },
      { label: "Operations", href: "#operations" }
    ],
    content: `
      <section class="docs-section" id="security-model">
        <h2>Layered Security Model</h2>
        <ul>
          <li>Canonical parsing and fail-closed transaction/block validation.</li>
          <li>Lattice or Hash authorization bound to transaction and network context; peer identity remains Falcon-512.</li>
          <li>SHA3-384 proof of work with contextual target and timestamp rules.</li>
          <li>Mandatory encrypted authenticated P2P on public network modes.</li>
          <li>Loopback-only RPC and HTTP control interfaces.</li>
          <li>Authenticated AES-256-GCM wallet files, password stretching, atomic writes, and owner-only permissions.</li>
          <li>Resource budgets for peers, messages, blocks, transactions, and expensive validation work.</li>
        </ul>
      </section>
      <section class="docs-section" id="replay-protection">
        <h2>Replay Protection</h2>
        <p>Network IDs, genesis anchors, domain tags, address prefixes, P2P magic, signatures, blocks, storage, and peer handshakes are network-scoped. A valid test artifact is not automatically valid on mainnet or another mode.</p>
      </section>
      <section class="docs-section" id="security-assurance">
        <h2>Assurance Status</h2>
        <p>Passing local tests, internal audits, fuzz targets, and a stable testnet run are useful evidence, but they are not the same as completed independent security assurance. Atho is pre-production software. Mainnet readiness should require reproducible releases, independent cryptographic and consensus review, hostile-network testing, incident procedures, and remediation of material findings.</p>
      </section>
      <section class="docs-section" id="responsible-disclosure">
        <h2>Responsible Disclosure</h2>
        <p>Do not post live exploit details or private keys in public channels. Send a concise report with affected version, reproduction steps, impact, and logs to <a href="mailto:genull@proton.me">genull@proton.me</a>.</p>
      </section>
    `
  },

  operations: {
    title: "Operations",
    eyebrow: "Build and Review",
    summary: "Build reproducibly, run locally on regnet, protect control interfaces, and treat mainnet launch as a gated release process.",
    keywords: ["build", "operations", "production", "release", "checksums", "deployment", "regnet"],
    aliases: ["production-deployment", "release-verification", "troubleshooting"],
    topics: [
      { id: "operations", title: "Local Build" },
      { id: "verification", title: "Verification" },
      { id: "launch-gates", title: "Launch Gates" }
    ],
    related: [
      { label: "Headless Binaries", href: "#headless-binaries" },
      { label: "Security", href: "#security" },
      { label: "Network Status", href: "#network-status" }
    ],
    content: `
      <section class="docs-section" id="local-build">
        <h2>Local Build</h2>
        <pre><code>cargo build --release --workspace
cargo test --workspace --no-fail-fast
cargo fmt --all --check
cargo clippy --workspace --all-targets -- -D warnings</code></pre>
        <p>Use the exact release commit and toolchain documented for a published artifact. Build output from an arbitrary development checkout should not be presented as an official release.</p>
      </section>
      <section class="docs-section" id="verification">
        <h2>Artifact Verification</h2>
        <p>Atho Core <a href="./releases">v1.0.1</a> is a source-only maintenance release for the v1.0.0 network. Download the signed source tag, source archive, SSH-signed checksums and <code>VERIFYING-RELEASE.md</code> from the <a href="https://github.com/Atho-Labs/Atho-Core/releases/tag/v1.0.1">official release</a>. Verify before building. No prebuilt installers or binary-signature catalog are included. Preserve wallet backups and the existing database when upgrading; no chain reset is needed.</p>
        <p>Binary distributions should include deterministic checksums, a signed release manifest, source revision, build environment, supported platforms, and upgrade notes. Verify signatures and hashes before running downloaded binaries.</p>
        <p>The current <code>scripts/release.py</code> workflow signs one manifest with both Falcon-512 and SLH-DSA-SHAKE-128s. Verification requires both signatures, a separately authenticated public trust bundle, artifact hashes and matching release metadata. Once trust is provisioned, run <code>python3 scripts/release.py verify /path/to/downloaded-atho</code>; verification does not execute or install the files. See the <a href="https://github.com/Atho-Labs/Atho-Alpha/blob/main/docs/release.md" target="_blank" rel="noopener noreferrer">dual-profile release guide</a> for trust setup and rollback-history requirements. Checksums alone do not authenticate a publisher.</p>
      </section>
      <section class="docs-section" id="launch-gates">
        <h2>Mainnet Launch Gates</h2>
        <ul>
          <li>Frozen consensus and genesis parameters with published test vectors.</li>
          <li>Independent review of cryptography, consensus, wallet storage, P2P, RPC, and release tooling.</li>
          <li>Fresh hostile public testnet evidence under the final compatible rules.</li>
          <li>Independent bootstrap/DNS infrastructure, monitoring, backups, and recovery drills.</li>
          <li>Signed reproducible releases and documented upgrade/rollback procedures.</li>
          <li>No unresolved critical or high-severity findings.</li>
        </ul>
      </section>
    `
  },

  "developer-reference": {
    title: "Developer Reference",
    eyebrow: "Build and Review",
    summary: "A concise map of the Rust workspace, network identifiers, public resources, and Apache-2.0 project terms.",
    keywords: ["developer", "crates", "github", "license", "apache", "source"],
    topics: [
      { id: "developer-reference", title: "Workspace Map" },
      { id: "network-identifiers", title: "Network Identifiers" },
      { id: "project-links", title: "Project Links" },
      { id: "license", title: "License" }
    ],
    related: [
      { label: "Protocol", href: "#protocol" },
      { label: "RPC and API", href: "#rpc-api" },
      { label: "Operations", href: "#operations" }
    ],
    content: `
      <section class="docs-section" id="workspace-map">
        <h2>Workspace Map</h2>
        <div class="docs-table-wrap">
          <table>
            <tbody>
              <tr><th><code>atho-core</code></th><td>Canonical objects, consensus constants, addresses, hashing, signatures</td></tr>
              <tr><th><code>atho-crypto</code></th><td>Falcon-512, SLH-DSA-SHAKE-128s, and hashing primitives</td></tr>
              <tr><th><code>atho-storage</code></th><td>Validated chainstate and persistent indexes</td></tr>
              <tr><th><code>atho-p2p</code></th><td>Wire protocol, encrypted transport, peers, identity, resource policy</td></tr>
              <tr><th><code>atho-rpc</code></th><td>Local command protocol and client/server types</td></tr>
              <tr><th><code>atho-node</code></th><td>Runtime composition, API, mining, synchronization, operator binaries</td></tr>
              <tr><th><code>atho-wallet</code></th><td>HD wallets, encrypted datafiles, transaction construction, wallet binaries</td></tr>
              <tr><th><code>atho-qt</code></th><td>Lightweight desktop client</td></tr>
              <tr><th><code>atho-gpu-native</code></th><td>Optional native GPU mining support</td></tr>
              <tr><th><code>atho-installer</code></th><td>Graphical installer</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="network-identifiers">
        <h2>Network Identifiers</h2>
        <div class="docs-table-wrap">
          <table>
            <thead><tr><th>Network</th><th>Consensus ID</th><th>Address prefix</th><th>P2P / RPC</th></tr></thead>
            <tbody>
              <tr><td>mainnet</td><td>1</td><td>A</td><td>56000 / 9010</td></tr>
              <tr><td>testnet</td><td>2</td><td>T</td><td>9100 / 9110</td></tr>
              <tr><td>regnet</td><td>3</td><td>R</td><td>9200 / 9210</td></tr>
              <tr><td>prunetest</td><td>4</td><td>P</td><td>9300 / 9310</td></tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="docs-section" id="project-links">
        <h2>Project Links</h2>
        <ul>
          <li><a href="https://atho.io/">atho.io</a></li>
          <li><a href="https://github.com/Atho-Labs" target="_blank" rel="noopener noreferrer">Atho Labs on GitHub</a></li>
          <li><a href="https://github.com/Atho-Labs/website" target="_blank" rel="noopener noreferrer">Website source</a></li>
          <li><a href="https://discord.gg/W5fV4aGcUR" target="_blank" rel="noopener noreferrer">Atho Discord</a></li>
          <li><a href="mailto:genull@proton.me">genull@proton.me</a></li>
        </ul>
      </section>
      <section class="docs-section" id="license">
        <h2>License</h2>
        <p>The Atho source workspace is licensed under Apache License 2.0. Review the license and each dependency's terms before redistributing binaries or derivative work. Project names and logos may have separate branding considerations from the source-code license.</p>
      </section>
    `
  },

  faq: {
    title: "FAQ",
    eyebrow: "Build and Review",
    summary: "Direct answers about launch status, encrypted traffic, wallet files, public transaction data, and research-only features.",
    keywords: ["faq", "testnet", "mainnet", "everything encrypted", "privacy", "audit", "wallet stolen"],
    topics: [
      { id: "faq", title: "Frequently Asked Questions" },
      { id: "faq-encryption", title: "Is Everything End-to-End Encrypted?" },
      { id: "faq-network", title: "Is a Public Network Live?" },
      { id: "faq-wallet", title: "Can a Stolen Wallet File Be Read?" }
    ],
    related: [
      { label: "Network Status", href: "#network-status" },
      { label: "Encrypted P2P", href: "#encrypted-p2p" },
      { label: "Wallets", href: "#wallets" },
      { label: "Security", href: "#security" }
    ],
    content: `
      <section class="docs-section" id="faq-encryption">
        <h2>Is Everything End-to-End Encrypted?</h2>
        <p>Every Atho P2P application message on mainnet, testnet, and prunetest is required to travel inside an authenticated encrypted session for that direct peer connection. This is per-hop link encryption, not onion encryption across multiple relays. Raw RPC and HTTP are separate local interfaces and stay loopback-only because they do not provide transport encryption themselves.</p>
        <p>Operators may add a VPS, VPN, TCP proxy, or tested Tor-compatible gateway to change the IP address visible to direct peers. That routing layer is external to Atho and does not make the public ledger private.</p>
      </section>
      <section class="docs-section" id="faq-network">
        <h2>Is Mainnet or Testnet Live?</h2>
        <p>Mainnet is live and producing blocks. Public testnet is offline. Configure explicit peers for a private testnet, or use regnet for disposable local work; test coins have no monetary value.</p>
      </section>
      <section class="docs-section" id="faq-ledger-privacy">
        <h2>Does P2P Encryption Hide Transactions on the Blockchain?</h2>
        <p>No. It protects network traffic while it crosses a direct peer connection. Atho currently uses a transparent UTXO ledger, so confirmed amounts and transaction relationships remain public.</p>
      </section>
      <section class="docs-section" id="faq-wallet">
        <h2>Can a Stolen Wallet File Be Read?</h2>
        <p>A password-encrypted datafile is protected with PBKDF2-HMAC-SHA256 and AES-256-GCM, so the file is not readable without attacking the password or implementation. A weak password can still be guessed offline, and an unlocked or compromised computer can expose secrets before disk encryption helps.</p>
      </section>
      <section class="docs-section" id="faq-research">
        <h2>Are Private Transactions or State Channels Implemented?</h2>
        <p>No. The current implementation is a transparent public UTXO payment chain. Separate research documents are not evidence that private transaction or channel systems ship in the current code.</p>
      </section>
      <section class="docs-section" id="faq-audit">
        <h2>Does a Stable Testnet Mean the Code Is Fully Audited?</h2>
        <p>No. Stable operation is valuable soak-test evidence, but it does not prove the absence of consensus, cryptographic, wallet, networking, or deployment defects. Independent review and remediation remain launch gates.</p>
      </section>
      <section class="docs-section" id="faq-fees">
        <h2>Do Wallet Transactions Perform Proof of Work?</h2>
        <p>No. Current Launch V1 transactions use a deterministic profile-aware fee floor for admission. SHA3-384 proof of work is performed by miners to produce blocks and order settlement.</p>
      </section>
    `
  }
};

const sectionGroupById = {};
docsNavGroups.forEach((group) => {
  group.ids.forEach((id) => {
    sectionGroupById[id] = group.title;
  });
});

Object.entries(docsSections).forEach(([id, section]) => {
  if (!section.eyebrow) {
    section.eyebrow = sectionGroupById[id] || "Atho Docs";
  }
});

export const docsAliasMap = Object.entries(docsSections).reduce((map, [sectionId, section]) => {
  map[sectionId] = { sectionId, anchorId: sectionId };
  (section.aliases || []).forEach((alias) => {
    map[alias] = { sectionId, anchorId: sectionId };
  });
  (section.topics || []).forEach((topic) => {
    map[topic.id] = { sectionId, anchorId: topic.id };
    (topic.aliases || []).forEach((alias) => {
      map[alias] = { sectionId, anchorId: topic.id };
    });
  });
  return map;
}, {});
