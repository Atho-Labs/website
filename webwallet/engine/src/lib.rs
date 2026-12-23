//! Non-custodial browser adapter. Core defines every address, fee and signed byte.
//! No API accepts a seed, password, private key or arbitrary signing digest.
use atho_core::{
    address::{address_typo_check, decode_payment_address, encode_payment_lock},
    consensus::{rules, tx_policy::minimum_required_fee_atoms},
    constants::DUST_RELAY_VALUE_ATOMS,
    crypto::hash::sha3_384,
    genesis,
    network::Network,
    transaction::Transaction,
};
use atho_wallet::{
    hd::{AddressKind, DerivationPath},
    mnemonic::{MnemonicLength, MnemonicPhrase},
    wallet::{
        Wallet, WalletProfile, WalletSpendBatchPlan, WalletSpendRecipient, WalletSpendRequest,
        WalletSpendUtxo,
    },
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::{BTreeMap, HashSet};
use wasm_bindgen::prelude::*;
use zeroize::{Zeroize, Zeroizing};
mod combined;
mod light;
mod vault;

type Result<T, E = String> = std::result::Result<T, E>;
const PROFILES: [WalletProfile; 2] = [
    WalletProfile::StandardFalcon512,
    WalletProfile::HashSlhDsaShake128s,
];
const MAX_GENERATED: u32 = 100;
const MAX_RECOVERY: u32 = 5000;

#[derive(Serialize, Deserialize, Zeroize)]
#[zeroize(drop)]
struct Secret {
    phrase: String,
    passphrase: String,
    network: String,
    // [profile][receive/change]. Counters never authorize generating index 100.
    next: [[u32; 2]; 2],
    scan_to: [[u32; 2]; 2],
    backup_verified: bool,
    best_work: String,
    #[serde(default = "both_scope")]
    scope: String,
    #[serde(default)]
    #[zeroize(skip)]
    signing: Option<vault::Envelope>,
    #[serde(default)]
    cached_addresses: Vec<(usize, usize, u32, String)>,
}
#[derive(Serialize, Deserialize, Zeroize)]
#[zeroize(drop)]
struct SigningSecret {
    phrase: String,
    passphrase: String,
    network: String,
    scope: String,
}
fn both_scope() -> String {
    "both".into()
}
fn scoped_wallet(
    phrase: MnemonicPhrase,
    passphrase: &str,
    network: Network,
    scope: &str,
) -> Result<Wallet> {
    let (profile, single) = match scope {
        "both" => (PROFILES[0], false),
        "lattice" => (PROFILES[0], true),
        "hash" => (PROFILES[1], true),
        _ => return Err("Unsupported recovery profile".into()),
    };
    Ok(Wallet::from_mnemonic_with_scope_and_progress(
        phrase,
        passphrase,
        network,
        profile,
        single,
        |_, _| {},
    ))
}
struct Draft {
    id: String,
    requests: Vec<(usize, WalletSpendRequest)>,
    fee: u64,
    received: u64,
    tip: String,
}

#[wasm_bindgen]
pub struct Engine {
    network: Network,
    chain: light::Chain,
    wallet: Option<Wallet>,
    secret: Option<Secret>,
    key: Option<Zeroizing<[u8; 32]>>,
    metadata: Option<vault::Metadata>,
    addresses: BTreeMap<String, (usize, usize, u32)>,
    owned: Vec<WalletSpendUtxo>,
    snapshot_tip: Option<String>,
    draft: Option<Draft>,
    challenge: Vec<(usize, Vec<String>)>,
    cached_paths: BTreeMap<(usize, usize, u32), String>,
    pending_protection: Option<vault::Envelope>,
}

fn network(name: &str) -> Result<Network> {
    match name {
        "mainnet" => Ok(Network::Mainnet),
        "testnet" => Ok(Network::Testnet),
        _ => Err("Unsupported network".into()),
    }
}
fn name(n: Network) -> &'static str {
    if n == Network::Mainnet {
        "mainnet"
    } else {
        "testnet"
    }
}
fn field<'a>(v: &'a Value, key: &str) -> Result<&'a str> {
    v[key].as_str().ok_or_else(|| format!("Missing {key}"))
}
fn sum(values: impl IntoIterator<Item = u64>) -> Result<u64> {
    values.into_iter().try_fold(0u64, |a, b| {
        a.checked_add(b).ok_or("Amount overflow".into())
    })
}
fn integer(v: &Value) -> Result<u64> {
    if let Some(s) = v.as_str() {
        if s.is_empty() || !s.bytes().all(|b| b.is_ascii_digit()) {
            return Err("Invalid integer amount".into());
        }
        s.parse().map_err(|_| "Amount exceeds integer limit".into())
    } else {
        v.as_u64().ok_or("Invalid integer amount".into())
    }
}
fn slot(v: &Value) -> Result<usize> {
    match integer(v)? {
        0 => Ok(0),
        1 => Ok(1),
        _ => Err("Unsupported profile or branch".into()),
    }
}

#[wasm_bindgen]
impl Engine {
    #[wasm_bindgen(constructor)]
    pub fn new(selected: &str) -> std::result::Result<Engine, JsValue> {
        Self::create_engine(selected).map_err(|e| JsValue::from_str(&e))
    }
    /// Only JSON results and sanitized error descriptions leave the worker.
    pub fn call(&mut self, operation: &str, encoded: &str) -> std::result::Result<String, JsValue> {
        self.execute(operation, encoded)
            .and_then(|v| serde_json::to_string(&v).map_err(|_| "Response encoding failed".into()))
            .map_err(|e| JsValue::from_str(&e))
    }
}

impl Engine {
    fn create_engine(selected: &str) -> Result<Self> {
        let network = network(selected)?;
        if hex::encode(sha3_384(b"")) != "0c63a75b845e4f7d01107d852e4c2485c51a50aaaa94fc61995e71bbee983a2ac3713831264adb47fb6bd1e058d5f004" { return Err("Cryptographic self-test failed".into()); }
        let _ = vault::random::<32>()?;
        Ok(Self {
            network,
            chain: light::Chain::new(network),
            wallet: None,
            secret: None,
            key: None,
            metadata: None,
            addresses: BTreeMap::new(),
            owned: vec![],
            snapshot_tip: None,
            draft: None,
            challenge: vec![],
            cached_paths: BTreeMap::new(),
            pending_protection: None,
        })
    }
    fn execute(&mut self, operation: &str, encoded: &str) -> Result<Value> {
        if encoded.len() > 10 * 1024 * 1024 {
            return Err("Operation exceeds browser limits".into());
        }
        let mut v: Value = serde_json::from_str(encoded).map_err(|_| "Invalid operation data")?;
        let result = (|| match operation {
            "config" => Ok(
                json!({"network":name(self.network), "genesis":hex::encode(genesis::genesis_hash(self.network)), "decimals":8,"blockSeconds":atho_core::constants::BLOCK_TIME_SECONDS,"generationLimit":MAX_GENERATED,"recoveryLimit":MAX_RECOVERY,"profiles":["lattice","hash"],"version":"1.0.0","mnemonicScheme":atho_wallet::mnemonic::MNEMONIC_SCHEME}),
            ),
            "create" | "restore" => self.initialize(operation, &v),
            "unlock" => self.unlock(&v),
            "confirm_backup" => self.confirm_backup(&v),
            "public" => self.public(),
            "seal" => Ok(json!({"envelope":self.seal()?})),
            "validate_address" => {
                let a = field(&v, "address")?;
                let d = decode_payment_address(a, self.network)
                    .map_err(|_| "Address is invalid or belongs to another network")?;
                Ok(
                    json!({"address":a,"check":address_typo_check(a).map_err(|_| "Invalid address")?,"profile":if d.locking_script[0] == 1 {"lattice"} else {"hash"}}),
                )
            }
            "derive" => self.derive(&v),
            "generate" => self.with_signer(&v, |engine| engine.generate(&v)),
            "mark_used" => self.mark_used(&v),
            "headers_begin" => {
                Ok(json!({"from":self.chain.begin(v["reset"].as_bool().unwrap_or(false))}))
            }
            "headers_append" => {
                self.chain.append(
                    v["headers"].as_array().ok_or("Missing headers")?,
                    integer(&v["now"])?,
                )?;
                Ok(json!({"ok":true}))
            }
            "headers_finish" => {
                let previous_index = self.chain.headers.len() - 1;
                let previous_hash = self.chain.headers[previous_index].block_hash();
                let minimum = self
                    .secret
                    .as_ref()
                    .map(|s| s.best_work.as_str())
                    .unwrap_or("");
                let result = self.chain.finish(field(&v, "tip")?, minimum)?;
                if let Some(s) = self.secret.as_mut() {
                    s.best_work = result["work"].as_str().unwrap().into();
                }
                self.finish_review_chain_update(previous_index, previous_hash);
                Ok(result)
            }
            "tip" => Ok(self.chain.tip()),
            "proof_known" => Ok(json!({"known":self.chain.proofs.contains_key(field(&v,"txid")?)})),
            "proof" => self.chain.proof(field(&v, "txid")?, &v["proof"]),
            "inventory" => self.inventory(&v),
            "prepare" => self.with_signer(&v, |engine| engine.prepare(&v)),
            "sign" => self.with_signer(&v, |engine| engine.sign(field(&v, "id")?)),
            "cancel_draft" => {
                self.draft = None;
                Ok(json!({"ok":true}))
            }
            "open_outbox" => self.open_outbox(&v),
            "change_password" => self.change_password(&v),
            "authenticate" => {
                self.authenticate(field(&v, "password")?)?;
                Ok(json!({"ok":true}))
            }
            "configure_send" => self.configure_send(&v),
            "discover" => self.with_signer(&v, |engine| {
                let limit =
                    u32::try_from(integer(&v["limit"])?).map_err(|_| "Invalid recovery range")?;
                if ![100, 200, 500, 1000, 5000].contains(&limit) {
                    return Err("Choose a supported recovery range".into());
                }
                let scope = engine
                    .secret
                    .as_ref()
                    .ok_or("Wallet is locked")?
                    .scope
                    .clone();
                for p in 0..2 {
                    if scope != "both" && scope != if p == 0 { "lattice" } else { "hash" } {
                        continue;
                    }
                    for k in 0..2 {
                        for index in 0..limit {
                            if !engine.cached_paths.contains_key(&(p, k, index)) {
                                engine.address(p, k, index)?;
                            }
                        }
                    }
                }
                Ok(json!({"ok":true}))
            }),
            "reveal" => {
                self.authenticate(field(&v, "password")?)?;
                if self.protected() {
                    Ok(json!({"phrase":self.open_signing(field(&v,"send_password")?)?.phrase}))
                } else {
                    Ok(json!({"phrase":self.secret.as_ref().ok_or("Wallet is locked")?.phrase}))
                }
            }
            "qr" => qr(field(&v, "text")?),
            "payment_uri" => {
                let mut uri = atho_wallet::payment_uri::PaymentUri::new(field(&v, "address")?)
                    .map_err(|e| e.to_string())?;
                if uri.network != self.network {
                    return Err("Wrong payment network".into());
                }
                if !v["amount"].is_null() {
                    uri.amount_atoms = Some(integer(&v["amount"])?);
                }
                Ok(json!({"uri":uri.to_string()}))
            }
            "parse_uri" => {
                let uri = atho_wallet::payment_uri::PaymentUri::parse(field(&v, "uri")?)
                    .map_err(|e| e.to_string())?;
                if uri.network != self.network {
                    return Err("Payment request belongs to another network".into());
                }
                Ok(
                    json!({"address":uri.address,"amount":uri.amount_atoms.map(|a|a.to_string()),"check":uri.typo_check}),
                )
            }
            _ => Err("Unsupported wallet operation".into()),
        })();
        for field in [
            "password",
            "old",
            "phrase",
            "passphrase",
            "send_password",
            "new_send_password",
        ] {
            if let Some(Value::String(value)) = v.get_mut(field) {
                value.zeroize();
            }
        }
        result
    }
    fn initialize(&mut self, op: &str, v: &Value) -> Result<Value> {
        if self.secret.is_some() {
            return Err("Lock the current wallet first".into());
        }
        let phrase = if op == "create" {
            if v.get("words").is_some_and(|n| n.as_u64() != Some(12)) {
                return Err("New web wallets use 12 recovery words".into());
            }
            let words = MnemonicLength::from_word_count(12).unwrap();
            let mut entropy = Zeroizing::new(vec![0; words.entropy_bytes()]);
            getrandom::getrandom(&mut entropy).map_err(|_| "Secure randomness failed")?;
            MnemonicPhrase::from_entropy(&entropy, words)
                .map_err(|_| "Could not generate phrase")?
        } else {
            MnemonicPhrase::parse(field(v, "phrase")?).map_err(|e| e.to_string())?
        };
        let metadata = vault::Metadata {
            version: 1,
            purpose: "wallet".into(),
            id: hex::encode(vault::random::<16>()?),
            name: v["name"].as_str().unwrap_or("My wallet").to_owned(),
            network: name(self.network).into(),
            genesis: hex::encode(genesis::genesis_hash(self.network)),
            kdf: "argon2id-v19".into(),
            memory_kib: vault::MEMORY_KIB,
            passes: vault::PASSES,
            lanes: 1,
            salt: hex::encode(vault::random::<16>()?),
        };
        let key = vault::key(field(v, "password")?, &metadata)?;
        let passphrase = v["passphrase"].as_str().unwrap_or("");
        if passphrase.len() > 1024 {
            return Err("Recovery passphrase is too long".into());
        }
        let scope = if op == "create" {
            "both"
        } else {
            v["scope"].as_str().unwrap_or("both")
        };
        self.wallet = Some(scoped_wallet(
            phrase.clone(),
            passphrase,
            self.network,
            scope,
        )?);
        self.secret = Some(Secret {
            phrase: phrase.as_sentence(),
            passphrase: passphrase.into(),
            network: name(self.network).into(),
            next: [[1, 0], [1, 0]],
            scan_to: if op == "create" {
                [[1, 0], [1, 0]]
            } else {
                [[5, 5], [5, 5]]
            },
            backup_verified: op == "restore",
            best_work: String::new(),
            scope: scope.into(),
            signing: None,
            cached_addresses: vec![],
        });
        self.metadata = Some(metadata);
        self.key = Some(key);
        if let Some(password) = v["send_password"].as_str().filter(|s| !s.is_empty()) {
            self.validate_send_password(password)?;
            let protected = self.encrypt_signing(password, &self.signing_plain()?)?;
            if op == "restore" {
                self.install_protection(protected)?;
            } else {
                self.pending_protection = Some(protected);
            }
        }
        if op == "restore" {
            return Ok(json!({"public":self.public()?,"envelope":self.seal()?}));
        }
        let words: Vec<String> = phrase
            .as_sentence()
            .split_whitespace()
            .map(str::to_owned)
            .collect();
        let mut positions = HashSet::new();
        while positions.len() < 3 {
            positions.insert(u32::from_le_bytes(vault::random::<4>()?) as usize % words.len());
        }
        self.challenge.zeroize();
        for position in positions {
            let mut choices = vec![words[position].clone()];
            while choices.len() < 4 {
                let i = u32::from_le_bytes(vault::random::<4>()?) as usize
                    % atho_wallet::mnemonic::wordlist::WORDLIST.len();
                let w = atho_wallet::mnemonic::wordlist::WORDLIST[i].to_owned();
                if !choices.contains(&w) {
                    choices.push(w);
                }
            }
            for i in (1..choices.len()).rev() {
                let j = u32::from_le_bytes(vault::random::<4>()?) as usize % (i + 1);
                choices.swap(i, j);
            }
            self.challenge.push((position, choices));
        }
        Ok(
            json!({"phrase":phrase.as_sentence(),"questions":self.challenge.iter().map(|(index,choices)|json!({"index":index,"choices":choices})).collect::<Vec<_>>()}),
        )
    }
    fn confirm_backup(&mut self, v: &Value) -> Result<Value> {
        let secret = self.secret.as_mut().ok_or("Wallet is locked")?;
        let words = secret.phrase.split_whitespace().collect::<Vec<_>>();
        let answers = v["answers"].as_array().ok_or("Choose each recovery word")?;
        if self.challenge.len() != 3
            || answers.len() != 3
            || self
                .challenge
                .iter()
                .zip(answers)
                .any(|((i, _), a)| a.as_str() != Some(words[*i]))
        {
            return Err("One or more words are incorrect. Check your saved phrase.".into());
        }
        secret.backup_verified = true;
        self.challenge.zeroize();
        if let Some(protection) = self.pending_protection.take() {
            self.install_protection(protection)?;
        }
        Ok(json!({"public":self.public()?,"envelope":self.seal()?}))
    }
    fn unlock(&mut self, v: &Value) -> Result<Value> {
        if self.secret.is_some() {
            return Err("Wallet already unlocked".into());
        }
        let envelope: vault::Envelope =
            serde_json::from_value(v["envelope"].clone()).map_err(|_| "Invalid wallet backup")?;
        if envelope.metadata.purpose != "wallet"
            || envelope.metadata.network != name(self.network)
            || envelope.metadata.genesis != hex::encode(genesis::genesis_hash(self.network))
            || envelope.ciphertext.len() > 8 * 1024 * 1024 + 32
        {
            return Err("Wallet is for another network or format".into());
        }
        let key = vault::key(field(v, "password")?, &envelope.metadata)?;
        let plain = vault::open(&envelope, &key)?;
        let secret: Secret =
            serde_json::from_slice(&plain).map_err(|_| "Invalid wallet payload")?;
        if !secret.backup_verified
            || secret.network != name(self.network)
            || secret.best_work.len() > 128
            || secret.next.iter().flatten().any(|n| *n > MAX_GENERATED)
            || secret.scan_to.iter().flatten().any(|n| *n > MAX_RECOVERY)
            || !matches!(secret.scope.as_str(), "both" | "lattice" | "hash")
            || secret.cached_addresses.len() > 20_000
        {
            return Err("Invalid wallet counters or backup state".into());
        }
        let mut paths = BTreeMap::new();
        let mut reverse = BTreeMap::new();
        if let Some(inner) = &secret.signing {
            if !secret.phrase.is_empty()
                || !secret.passphrase.is_empty()
                || inner.metadata.purpose != "signer"
                || inner.metadata.id != envelope.metadata.id
                || inner.metadata.network != envelope.metadata.network
                || inner.metadata.genesis != envelope.metadata.genesis
                || inner.ciphertext.len() > 8192
            {
                return Err("Invalid protected signing payload".into());
            }
            for (p, k, index, address) in &secret.cached_addresses {
                if *p >= 2
                    || *k >= 2
                    || *index >= MAX_RECOVERY
                    || (secret.scope != "both"
                        && secret.scope != if *p == 0 { "lattice" } else { "hash" })
                {
                    return Err("Invalid public address catalogue".into());
                }
                let decoded = decode_payment_address(address, self.network)
                    .map_err(|_| "Invalid public address catalogue")?;
                if decoded.locking_script[0] != if *p == 0 { 1 } else { 2 }
                    || paths.insert((*p, *k, *index), address.clone()).is_some()
                    || reverse.insert(address.clone(), (*p, *k, *index)).is_some()
                {
                    return Err("Invalid public address catalogue".into());
                }
            }
        } else {
            let phrase =
                MnemonicPhrase::parse(&secret.phrase).map_err(|_| "Invalid recovery phrase")?;
            self.wallet = Some(scoped_wallet(
                phrase,
                &secret.passphrase,
                self.network,
                &secret.scope,
            )?);
        }
        self.cached_paths = paths;
        self.addresses = reverse;
        self.secret = Some(secret);
        self.metadata = Some(envelope.metadata);
        self.key = Some(key);
        self.public()
    }
    fn protected(&self) -> bool {
        self.secret.as_ref().is_some_and(|s| s.signing.is_some())
    }
    fn signing_plain(&self) -> Result<SigningSecret> {
        let s = self.secret.as_ref().ok_or("Wallet is locked")?;
        Ok(SigningSecret {
            phrase: s.phrase.clone(),
            passphrase: s.passphrase.clone(),
            network: s.network.clone(),
            scope: s.scope.clone(),
        })
    }
    fn validate_send_password(&self, password: &str) -> Result<()> {
        if password.chars().count() < 12 || password.len() > 1024 {
            return Err("Use a separate send passphrase of at least 12 characters; several random words are recommended".into());
        }
        let m = self.metadata.as_ref().ok_or("Wallet is locked")?;
        let candidate = vault::key(password, m)?;
        let probe = vault::seal(
            m,
            self.key.as_ref().ok_or("Wallet is locked")?,
            b"separate-send-passphrase",
        )?;
        if vault::open(&probe, &candidate).is_ok() {
            return Err("The send passphrase must differ from the vault password".into());
        }
        Ok(())
    }
    fn encrypt_signing(&self, password: &str, secret: &SigningSecret) -> Result<vault::Envelope> {
        let mut m = self.metadata.clone().ok_or("Wallet is locked")?;
        m.purpose = "signer".into();
        m.salt = hex::encode(vault::random::<16>()?);
        let key = vault::key(password, &m)?;
        let bytes = Zeroizing::new(
            serde_json::to_vec(secret).map_err(|_| "Signing payload encoding failed")?,
        );
        vault::seal(&m, &key, &bytes)
    }
    fn open_signing(&self, password: &str) -> Result<SigningSecret> {
        let s = self.secret.as_ref().ok_or("Wallet is locked")?;
        let e = s
            .signing
            .as_ref()
            .ok_or("Separate send protection is not enabled")?;
        let m = self.metadata.as_ref().ok_or("Wallet is locked")?;
        if e.metadata.purpose != "signer"
            || e.metadata.id != m.id
            || e.metadata.network != m.network
            || e.metadata.genesis != m.genesis
            || e.ciphertext.len() > 8192
        {
            return Err("Invalid protected signing payload".into());
        }
        let key = vault::key(password, &e.metadata)?;
        let bytes =
            vault::open(e, &key).map_err(|_| "Wrong send passphrase or damaged signing payload")?;
        let payload: SigningSecret =
            serde_json::from_slice(&bytes).map_err(|_| "Invalid protected signing payload")?;
        if payload.network != name(self.network)
            || payload.scope != s.scope
            || payload.passphrase.len() > 1024
        {
            return Err("Signing payload belongs to another wallet scope".into());
        }
        Ok(payload)
    }
    fn with_signer(
        &mut self,
        v: &Value,
        action: impl FnOnce(&mut Self) -> Result<Value>,
    ) -> Result<Value> {
        if !self.protected() {
            return action(self);
        }
        let payload = self.open_signing(field(v, "send_password")?)?;
        let phrase = MnemonicPhrase::parse(&payload.phrase)
            .map_err(|_| "Invalid protected recovery phrase")?;
        self.wallet = Some(scoped_wallet(
            phrase,
            &payload.passphrase,
            self.network,
            &payload.scope,
        )?);
        // Re-register only the distinct input paths needed by this operation.
        // Cached public data is never trusted to define a signing/change key.
        let outputs = if let Some(draft) = &self.draft {
            draft
                .requests
                .iter()
                .flat_map(|(_, r)| r.selected_utxos.iter())
                .collect::<Vec<_>>()
        } else {
            self.owned.iter().collect::<Vec<_>>()
        };
        let paths = outputs
            .into_iter()
            .map(|u| {
                let address = encode_payment_lock(self.network, &u.locking_script)
                    .ok_or("Unsupported input owner")?;
                self.addresses
                    .get(&address)
                    .copied()
                    .ok_or_else(|| "Input owner is absent from the address catalogue".to_owned())
            })
            .collect::<Result<HashSet<_>>>();
        let result = (|| {
            for (p, k, index) in paths? {
                self.address(p, k, index)?;
            }
            action(self)
        })();
        if self.protected() {
            self.wallet = None;
        }
        result
    }
    fn cache_discovery_gap(&mut self) -> Result<()> {
        let s = self.secret.as_ref().ok_or("Wallet is locked")?;
        let scope = s.scope.clone();
        let ranges = std::array::from_fn::<_, 2, _>(|p| {
            std::array::from_fn::<_, 2, _>(|k| {
                s.scan_to[p][k]
                    .max(s.next[p][k])
                    .saturating_add(5)
                    .min(MAX_RECOVERY)
            })
        });
        for p in 0..2 {
            if scope != "both" && scope != if p == 0 { "lattice" } else { "hash" } {
                continue;
            }
            for k in 0..2 {
                for i in 0..ranges[p][k] {
                    if !self.cached_paths.contains_key(&(p, k, i)) {
                        self.address(p, k, i)?;
                    }
                }
            }
        }
        Ok(())
    }
    fn install_protection(&mut self, envelope: vault::Envelope) -> Result<()> {
        self.cache_discovery_gap()?;
        let s = self.secret.as_mut().ok_or("Wallet is locked")?;
        s.cached_addresses = self
            .cached_paths
            .iter()
            .map(|(&(p, k, i), a)| (p, k, i, a.clone()))
            .collect();
        s.signing = Some(envelope);
        s.phrase.zeroize();
        s.passphrase.zeroize();
        self.wallet = None;
        self.draft = None;
        Ok(())
    }
    fn configure_send(&mut self, v: &Value) -> Result<Value> {
        self.authenticate(field(v, "password")?)?;
        if self.draft.is_some() {
            return Err("Cancel the payment review before changing send protection".into());
        }
        let payload = if self.protected() {
            self.open_signing(field(v, "send_password")?)?
        } else {
            self.signing_plain()?
        };
        let next = field(v, "new_send_password")?;
        if next.is_empty() {
            if !self.protected() {
                return Err("Separate send protection is already off".into());
            }
            let phrase = MnemonicPhrase::parse(&payload.phrase)
                .map_err(|_| "Invalid protected recovery phrase")?;
            let wallet = scoped_wallet(phrase, &payload.passphrase, self.network, &payload.scope)?;
            let s = self.secret.as_mut().unwrap();
            s.phrase = payload.phrase.clone();
            s.passphrase = payload.passphrase.clone();
            s.signing = None;
            s.cached_addresses.clear();
            self.wallet = Some(wallet);
            self.cached_paths.clear();
            self.addresses.clear();
        } else {
            self.validate_send_password(next)?;
            let encrypted = self.encrypt_signing(next, &payload)?;
            // Current protected catalogues already cover their scanned ranges.
            if self.protected() {
                self.secret.as_mut().unwrap().signing = Some(encrypted);
            } else {
                self.install_protection(encrypted)?;
            }
        }
        self.owned.clear();
        self.snapshot_tip = None;
        Ok(json!({"public":self.public()?,"envelope":self.seal()?}))
    }
    fn address_value(&self, address: &str, p: usize, k: usize, index: u32) -> Result<Value> {
        let decoded =
            decode_payment_address(address, self.network).map_err(|_| "Invalid cached address")?;
        Ok(
            json!({"address":address,"profile":if p==0{"lattice"}else{"hash"},"kind":if k==0{"receive"}else{"change"},"index":index,"lock":hex::encode(decoded.locking_script),"check":address_typo_check(address).map_err(|_|"Address self-check failed")?}),
        )
    }
    fn seal(&self) -> Result<vault::Envelope> {
        let secret = self
            .secret
            .as_ref()
            .filter(|s| s.backup_verified)
            .ok_or("Confirm your recovery backup first")?;
        let plain =
            Zeroizing::new(serde_json::to_vec(secret).map_err(|_| "Wallet encoding failed")?);
        vault::seal(
            self.metadata.as_ref().ok_or("Wallet is locked")?,
            self.key.as_ref().ok_or("Wallet is locked")?,
            &plain,
        )
    }
    fn authenticate(&self, password: &str) -> Result<()> {
        let m = self.metadata.as_ref().ok_or("Wallet is locked")?;
        let candidate = vault::key(password, m)?;
        let e = self.seal()?;
        vault::open(&e, &candidate).map(|_| ())
    }
    fn change_password(&mut self, v: &Value) -> Result<Value> {
        self.authenticate(field(v, "old")?)?;
        if self.protected() {
            self.open_signing(field(v, "send_password")?)?;
            if field(v, "send_password")? == field(v, "password")? {
                return Err("The vault password must differ from the send passphrase".into());
            }
        }
        let mut metadata = self.metadata.clone().ok_or("Wallet is locked")?;
        metadata.salt = hex::encode(vault::random::<16>()?);
        let key = vault::key(field(v, "password")?, &metadata)?;
        self.metadata = Some(metadata);
        self.key = Some(key);
        Ok(json!({"envelope":self.seal()?}))
    }
    fn public(&mut self) -> Result<Value> {
        let metadata = self.metadata.clone().ok_or("Wallet is locked")?;
        let mut addresses = vec![];
        for profile in 0..2 {
            addresses.push(
                if self.secret.as_ref().unwrap().scope == "both"
                    || self.secret.as_ref().unwrap().scope
                        == if profile == 0 { "lattice" } else { "hash" }
                {
                    self.address(profile, 0, 0)?
                } else {
                    Value::Null
                },
            );
        }
        let secret = self.secret.as_ref().ok_or("Wallet is locked")?;
        Ok(
            json!({"id":metadata.id,"name":metadata.name,"network":metadata.network,"addresses":addresses,"next":secret.next,"scanTo":secret.scan_to,"scope":secret.scope,"sendProtected":secret.signing.is_some()}),
        )
    }
    fn address(&mut self, p: usize, k: usize, index: u32) -> Result<Value> {
        if p >= 2 || k >= 2 || index >= MAX_RECOVERY {
            return Err("Address index exceeds recovery limit".into());
        }
        let cached = self.cached_paths.get(&(p, k, index)).cloned();
        if let Some(address) = &cached {
            if self.wallet.is_none() || !self.protected() {
                return self.address_value(address, p, k, index);
            }
        }
        if self.wallet.is_none() && self.protected() {
            return Err("Protected address discovery needs the separate send passphrase. Use Unlock address discovery in Settings.".into());
        }
        let branch = self
            .wallet
            .as_ref()
            .and_then(|w| w.branch(PROFILES[p]))
            .ok_or("Wallet is locked")?;
        let a = branch.address_for_path(DerivationPath {
            account: 0,
            kind: if k == 0 {
                AddressKind::Receive
            } else {
                AddressKind::Change
            },
            index,
        });
        if cached.as_ref().is_some_and(|old| old != &a.address) {
            return Err("Public address catalogue does not match the signing secret".into());
        }
        self.addresses.insert(a.address.clone(), (p, k, index));
        if self
            .cached_paths
            .insert((p, k, index), a.address.clone())
            .is_none()
            && self.protected()
        {
            self.secret
                .as_mut()
                .unwrap()
                .cached_addresses
                .push((p, k, index, a.address.clone()));
        }
        self.address_value(&a.address, p, k, index)
    }
    fn derive(&mut self, v: &Value) -> Result<Value> {
        let p = slot(&v["profile"])?;
        let k = slot(&v["kind"])?;
        let start = integer(&v["start"])?;
        let count = integer(&v["count"])?;
        let end = start
            .checked_add(count)
            .filter(|end| *end <= MAX_RECOVERY as u64)
            .ok_or("Address derivation batch exceeds limit")?;
        if count == 0 || count > 8 {
            return Err("Address derivation batch exceeds limit".into());
        }
        if self.protected() && v["send_password"].is_string() {
            return self.with_signer(v, |engine| {
                engine.derive(&json!({"profile":p,"kind":k,"start":start,"count":count}))
            });
        }
        let rows = (start..end)
            .map(|i| self.address(p, k, i as u32))
            .collect::<Result<Vec<_>>>()?;
        Ok(json!({"addresses":rows}))
    }
    fn generate(&mut self, v: &Value) -> Result<Value> {
        let p = slot(&v["profile"])?;
        let index = self.secret.as_ref().ok_or("Wallet is locked")?.next[p][0];
        if index >= MAX_GENERATED {
            return Err("Web address generation stops at index 99. Use a native wallet for new higher indexes.".into());
        }
        let address = self.address(p, 0, index)?;
        let s = self.secret.as_mut().unwrap();
        s.next[p][0] += 1;
        s.scan_to[p][0] = s.scan_to[p][0].max(index + 5).min(MAX_RECOVERY);
        if self.protected() {
            self.cache_discovery_gap()?;
        }
        Ok(json!({"address":address,"envelope":self.seal()?}))
    }
    fn mark_used(&mut self, v: &Value) -> Result<Value> {
        let rows = v["addresses"].as_array().ok_or("Missing usage rows")?;
        if rows.len() > 20_000 {
            return Err("Too many usage rows".into());
        }
        for row in rows {
            if let Some(&(p, k, index)) = row.as_str().and_then(|a| self.addresses.get(a)) {
                let s = self.secret.as_mut().ok_or("Wallet is locked")?;
                if index < 100 {
                    s.next[p][k] = s.next[p][k].max(index + 1);
                }
                s.scan_to[p][k] = s.scan_to[p][k]
                    .max(index.saturating_add(6))
                    .min(MAX_RECOVERY);
            }
        }
        Ok(json!({"envelope":self.seal()?,"public":self.public()?}))
    }
    fn inventory(&mut self, v: &Value) -> Result<Value> {
        if field(v, "tip")? != self.chain.tip()["hash"].as_str().unwrap() {
            return Err("Wallet inventory is not at the verified tip".into());
        }
        let rows = v["utxos"]
            .as_array()
            .filter(|r| r.len() <= 4096)
            .ok_or("Inventory exceeds browser limits")?;
        let mut seen = HashSet::new();
        let mut owned = vec![];
        let mut confirmed = vec![];
        let mut immature = vec![];
        let height = self.chain.headers.last().unwrap().height;
        for row in rows {
            let txid = field(row, "txid")?;
            let n = usize::try_from(
                u32::try_from(integer(&row["vout"])?).map_err(|_| "Output index overflow")?,
            )
            .map_err(|_| "Output index overflow")?;
            if !seen.insert((txid.to_owned(), n)) {
                return Err("Duplicate wallet outpoint".into());
            }
            let (tx, created, hash) = self
                .chain
                .proofs
                .get(txid)
                .ok_or("A confirmed output is missing its verified transaction proof")?;
            if self
                .chain
                .headers
                .get(*created as usize)
                .map(|h| h.block_hash())
                != Some(*hash)
            {
                return Err("Output proof was reorganized".into());
            }
            let output = tx.outputs.get(n).ok_or("Output index does not exist")?;
            let address = encode_payment_lock(self.network, &output.locking_script)
                .ok_or("Unsupported wallet output")?;
            if !self.addresses.contains_key(&address)
                || output.value_atoms != integer(&row["value_atoms_exact"])?
                || hex::encode(&output.locking_script) != field(row, "locking_script_hex")?
            {
                return Err("Output amount or owner disagrees with verified proof".into());
            }
            let confirmations = height
                .checked_sub(*created)
                .ok_or("Output is above verified tip")?
                + 1;
            confirmed.push(output.value_atoms);
            let mature = !tx.is_coinbase()
                || confirmations >= atho_core::constants::COINBASE_MATURITY_BLOCKS;
            if !mature {
                immature.push(output.value_atoms);
            }
            if mature && confirmations >= 6 {
                owned.push(WalletSpendUtxo {
                    previous_txid: tx.txid(),
                    output_index: u32::try_from(n).map_err(|_| "Output index overflow")?,
                    value_atoms: output.value_atoms,
                    locking_script: output.locking_script.clone(),
                });
            }
        }
        let available = sum(owned.iter().map(|u| u.value_atoms))?;
        self.owned = owned;
        self.snapshot_tip = Some(field(v, "tip")?.to_owned());
        self.draft = None;
        Ok(
            json!({"available":available.to_string(),"confirmed":sum(confirmed)?.to_string(),"immature":sum(immature)?.to_string(),"utxoCount":self.owned.len()}),
        )
    }
    fn prepare(&mut self, v: &Value) -> Result<Value> {
        if !self.secret.as_ref().is_some_and(|s| s.backup_verified) {
            return Err("Recovery backup is not confirmed".into());
        }
        let tip = self
            .snapshot_tip
            .clone()
            .ok_or("Finish verified synchronization before sending")?;
        if self.chain.headers.last().unwrap().timestamp + 600 < integer(&v["now"])? {
            return Err("Chain data is stale; wait for a fresh network tip".into());
        }
        let recipient = decode_payment_address(field(v, "address")?, self.network)
            .map_err(|_| "Invalid recipient or wrong network")?
            .locking_script;
        let inclusive = v["inclusive"].as_bool().unwrap_or(false);
        let amount = integer(&v["amount"])?;
        if amount < DUST_RELAY_VALUE_ATOMS {
            return Err("Amount is below the network minimum output".into());
        }
        let plan = combined::plan_combined(
            self.wallet.as_ref().ok_or("Wallet is locked")?,
            &self.owned,
            WalletSpendRecipient {
                locking_script: recipient.clone(),
                amount_atoms: amount,
            },
            inclusive,
            Some(1),
        )?;
        if plan.chunks.len() > 32 {
            return Err(
                "Payment needs too many parts for the web wallet; use a native wallet".into(),
            );
        }
        let mut next = self.secret.as_ref().unwrap().next;
        let mut requests = vec![];
        for chunk in &plan.chunks {
            let profile = combined::chunk_profile(chunk)?;
            let p = if profile == PROFILES[0] { 0 } else { 1 };
            let change = if chunk.change_required {
                let i = next[p][1];
                if i >= 100 {
                    return Err(
                        "Change-address generation limit reached; use a native wallet".into(),
                    );
                }
                next[p][1] += 1;
                Some(hex::decode(self.address(p, 1, i)?["lock"].as_str().unwrap()).unwrap())
            } else {
                None
            };
            let req = WalletSpendRequest {
                selected_utxos: chunk.selected_utxos.clone(),
                recipient_digest: [0; 32],
                recipient_outputs: vec![WalletSpendRecipient {
                    locking_script: recipient.clone(),
                    amount_atoms: chunk.requested_amount_atoms,
                }],
                amount_atoms: chunk.requested_amount_atoms,
                include_fee_in_total: inclusive,
                fee_rate_atoms_per_vbyte: Some(1),
                transaction_version: rules::transaction_version_at_height(
                    self.chain.headers.last().unwrap().height + 1,
                ),
                lock_time: 0,
                change_address: None,
                change_locking_script: change,
                change_locking_scripts: vec![],
            };
            requests.push((p, req));
        }
        let wallet = self.wallet.as_ref().unwrap();
        let mut fees = vec![];
        let mut received = vec![];
        for (p, req) in &requests {
            let unsigned = wallet
                .branch(PROFILES[*p])
                .unwrap()
                .build_unsigned_payment_transaction(req.clone())
                .map_err(|e| e.to_string())?;
            fees.push(unsigned.fee_atoms);
            received.extend(
                unsigned
                    .transaction
                    .outputs
                    .iter()
                    .take(req.recipient_outputs.len())
                    .map(|o| o.value_atoms),
            );
        }
        let fee = sum(fees)?;
        let received = sum(received)?;
        let debit = received.checked_add(fee).ok_or("Amount overflow")?;
        if (inclusive && debit != amount) || (!inclusive && received != amount) {
            return Err("Payment partition does not match the requested total".into());
        }
        let id = hex::encode(vault::random::<16>()?);
        let inputs = requests
            .iter()
            .flat_map(|(_, r)| {
                r.selected_utxos.iter().map(
                    |u| json!({"txid":hex::encode(u.previous_txid),"output_index":u.output_index}),
                )
            })
            .collect::<Vec<_>>();
        let result = json!({"id":id,"recipient":field(v,"address")?,"check":address_typo_check(field(v,"address")?).ok(),"received":received.to_string(),"fee":fee.to_string(),"debit":debit.to_string(),"parts":requests.len(),"network":name(self.network),"inputs":inputs,"tip":tip});
        self.draft = Some(Draft {
            id,
            requests,
            fee,
            received,
            tip,
        });
        Ok(result)
    }
    fn finish_review_chain_update(&mut self, previous_index: usize, previous_hash: [u8; 48]) {
        // A validated extension does not change the approved outputs or fee.
        // The worker rechecks every input at the updated tip before signing.
        let keep = self.draft.as_ref().is_some_and(|d| self.snapshot_tip.as_ref() == Some(&d.tip))
            && self.chain.headers.get(previous_index).is_some_and(|h| h.block_hash() == previous_hash);
        if !keep {
            self.owned.clear();
            self.snapshot_tip = None;
            self.draft = None;
        }
    }
    fn sign(&mut self, id: &str) -> Result<Value> {
        let draft = self
            .draft
            .take()
            .ok_or("Review the payment before signing")?;
        if draft.id != id || self.snapshot_tip.as_ref() != Some(&draft.tip) {
            return Err("Payment review expired; synchronize and review again".into());
        }
        let wallet = self.wallet.as_ref().ok_or("Wallet is locked")?;
        let mut parts = vec![];
        let mut fees = vec![];
        let mut received = vec![];
        let session = wallet
            .signing_session_for_requests(
                draft.requests.iter().map(|(_, r)| r),
                atho_wallet::wallet::PaymentControl::default(),
            )
            .map_err(|e| e.to_string())?;
        for (p, req) in draft.requests {
            let built = wallet
                .branch(PROFILES[p])
                .unwrap()
                .build_signed_payment_transaction_with_session(
                    req.clone(),
                    &session,
                    |_| {},
                    |_| {},
                )
                .map_err(|e| e.to_string())?;
            if built.fee_atoms < minimum_required_fee_atoms(self.network, &built.transaction)
                || built.transaction.full_bytes().len() > combined::WEB_RAW_PART_LIMIT
            {
                return Err("Signed payment failed local fee/size checks".into());
            }
            fees.push(built.fee_atoms);
            received.extend(
                built
                    .transaction
                    .outputs
                    .iter()
                    .take(req.recipient_outputs.len())
                    .map(|o| o.value_atoms),
            );
            if built.change_used {
                let s = self.secret.as_mut().unwrap();
                if s.next[p][1] >= 100 {
                    return Err("Change-address limit reached".into());
                }
                s.next[p][1] += 1;
                s.scan_to[p][1] = s.scan_to[p][1].max(s.next[p][1] + 5).min(MAX_RECOVERY);
            }
            parts.push(json!({"txid":hex::encode(built.transaction.txid()),"raw":hex::encode(built.transaction.full_bytes())}));
        }
        drop(session); // Repeated-key reuse is confined to this approved send.
        if sum(fees)? != draft.fee || sum(received)? != draft.received {
            return Err("Signed fee or recipient differs from the approved review".into());
        }
        let bundle = json!({"id":draft.id,"network":name(self.network),"parts":parts,"received":draft.received.to_string(),"fee":draft.fee.to_string()});
        let mut m = self.metadata.clone().unwrap();
        m.purpose = "outbox".into();
        let encrypted = vault::seal(
            &m,
            self.key.as_ref().unwrap(),
            &serde_json::to_vec(&bundle).map_err(|_| "Outbox encoding failed")?,
        )?;
        self.owned.clear();
        self.snapshot_tip = None;
        if self.protected() {
            self.cache_discovery_gap()?;
        }
        Ok(json!({"bundle":bundle,"envelope":self.seal()?,"outbox":encrypted}))
    }
    fn open_outbox(&self, v: &Value) -> Result<Value> {
        if self.protected() {
            self.open_signing(field(v, "send_password")?)?;
        }
        let e: vault::Envelope =
            serde_json::from_value(v["envelope"].clone()).map_err(|_| "Invalid pending payment")?;
        let m = self.metadata.as_ref().ok_or("Wallet is locked")?;
        if e.metadata.purpose != "outbox"
            || e.metadata.id != m.id
            || e.metadata.genesis != m.genesis
            || e.metadata.salt != m.salt
        {
            return Err("Pending payment belongs to another wallet/network".into());
        }
        let bytes = vault::open(&e, self.key.as_ref().unwrap())?;
        let bundle: Value =
            serde_json::from_slice(&bytes).map_err(|_| "Invalid pending payment")?;
        let parts = bundle["parts"]
            .as_array()
            .filter(|r| !r.is_empty() && r.len() <= 32)
            .ok_or("Invalid payment parts")?;
        for p in parts {
            let raw = field(p, "raw")?;
            if raw.len() > 120_000 {
                return Err("Payment part exceeds limit".into());
            }
            let tx = Transaction::from_full_bytes(
                &hex::decode(raw).map_err(|_| "Invalid payment bytes")?,
            )
            .ok_or("Invalid payment transaction")?;
            if hex::encode(tx.txid()) != field(p, "txid")? {
                return Err("Pending transaction hash mismatch".into());
            }
        }
        Ok(bundle)
    }
}

fn qr(text: &str) -> Result<Value> {
    if text.len() > 2048 {
        return Err("QR content exceeds limit".into());
    }
    let qr = qrcodegen::QrCode::encode_text(text, qrcodegen::QrCodeEcc::High)
        .map_err(|_| "QR content is too large")?;
    let n = qr.size();
    let mut paths = String::new();
    for y in 0..n {
        for x in 0..n {
            if qr.get_module(x, y) {
                paths.push_str(&format!("M{},{}h1v1h-1z", x + 4, y + 4));
            }
        }
    }
    Ok(
        json!({"svg":format!("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {0} {0}' shape-rendering='crispEdges'><path fill='white' d='M0 0h{0}v{0}H0z'/><path fill='black' d='{paths}'/></svg>",n+8)}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_integer_limits_and_no_float_acceptance() {
        assert_eq!(integer(&json!("18446744073709551615")).unwrap(), u64::MAX);
        for v in [
            json!("18446744073709551616"),
            json!("1.2"),
            json!(-1),
            json!(" 2"),
            json!("+1"),
        ] {
            assert!(integer(&v).is_err());
        }
        assert!(sum([u64::MAX, 1]).is_err());
    }
    #[test]
    fn no_wallet_cannot_sign_reveal_or_generate() {
        let mut e = Engine::create_engine("testnet").unwrap();
        for op in ["sign", "reveal", "generate", "seal"] {
            assert!(e.execute(op, "{}").is_err());
        }
        assert!(Engine::create_engine("regnet").is_err());
    }
    #[test]
    fn mainnet_config_is_the_current_core_anchor() {
        let mut e = Engine::create_engine("mainnet").unwrap();
        let c = e.execute("config", "{}").unwrap();
        assert_eq!(
            c["genesis"],
            hex::encode(genesis::genesis_hash(Network::Mainnet))
        );
        assert_eq!(c["decimals"], 8);
    }
    #[test]
    fn qr_has_no_logo_and_includes_quiet_zone() {
        let v = qr("ATHO test").unwrap();
        let s = v["svg"].as_str().unwrap();
        assert!(s.contains("crispEdges"));
        assert!(!s.contains("image"));
        assert!(qr(&"x".repeat(2049)).is_err());
    }
    fn fixture() -> Engine {
        let mut e = Engine::create_engine("testnet").unwrap();
        let phrase =
            MnemonicPhrase::from_entropy(&[37; 16], MnemonicLength::from_word_count(12).unwrap())
                .unwrap();
        e.initialize("restore",&json!({"phrase":phrase.as_sentence(),"password":"fixture-only-password","name":"Test"})).unwrap();
        let tip = e.chain.headers.last_mut().unwrap();
        tip.height = 250;
        tip.timestamp = 1_800_000_000;
        e.snapshot_tip = Some(hex::encode(tip.block_hash()));
        e
    }
    #[test]
    fn protected_view_has_no_plain_seed_and_requires_both_passwords() {
        let mut e = fixture();
        let original = e.public().unwrap();
        let phrase = e.secret.as_ref().unwrap().phrase.clone();
        assert!(e
            .configure_send(&json!({"password":"fixture-only-password","new_send_password":"0000"}))
            .is_err());
        assert!(e.configure_send(&json!({"password":"fixture-only-password","new_send_password":"fixture-only-password"})).is_err());
        let result=e.configure_send(&json!({"password":"fixture-only-password","new_send_password":"separate signing words 8347"})).unwrap();
        assert!(e.wallet.is_none());
        assert!(e.secret.as_ref().unwrap().phrase.is_empty());
        let outer = e.seal().unwrap();
        let plain = vault::open(&outer, e.key.as_ref().unwrap()).unwrap();
        let view: Secret = serde_json::from_slice(&plain).unwrap();
        assert!(view.phrase.is_empty() && view.passphrase.is_empty() && view.signing.is_some());
        assert!(vault::open(view.signing.as_ref().unwrap(), e.key.as_ref().unwrap()).is_err());
        let mut reopened = Engine::create_engine("testnet").unwrap();
        let public = reopened
            .unlock(&json!({"password":"fixture-only-password","envelope":result["envelope"]}))
            .unwrap();
        assert_eq!(public["addresses"], original["addresses"]);
        assert_eq!(public["sendProtected"], true);
        assert!(reopened.wallet.is_none());
        for input in [
            json!({"password":"fixture-only-password"}),
            json!({"password":"fixture-only-password","send_password":"incorrect signing passphrase"}),
            json!({"password":"incorrect-vault-password","send_password":"separate signing words 8347"}),
        ] {
            assert!(reopened.execute("reveal", &input.to_string()).is_err());
        }
        let revealed=reopened.execute("reveal",&json!({"password":"fixture-only-password","send_password":"separate signing words 8347"}).to_string()).unwrap();
        assert_eq!(revealed["phrase"], phrase);
        assert!(reopened
            .execute("generate", &json!({"profile":0}).to_string())
            .is_err());
        assert!(reopened
            .execute(
                "generate",
                &json!({"profile":0,"send_password":"separate signing words 8347"}).to_string()
            )
            .is_ok());
        assert!(reopened.wallet.is_none());
    }
    #[test]
    fn protected_send_drops_signer_after_preparation_and_signing() {
        for profile in 0..2 {
            let mut e = fixture();
            fund(&mut e, profile, 2);
            let owned = e.owned.clone();
            let tip = e.snapshot_tip.clone();
            let recipient = e.address(0, 0, 1).unwrap()["address"]
                .as_str()
                .unwrap()
                .to_owned();
            e.configure_send(&json!({"password":"fixture-only-password","new_send_password":"separate signing words 8347"})).unwrap();
            e.owned = owned;
            e.snapshot_tip = tip;
            let request = json!({"address":recipient,"amount":"25000000","inclusive":false,"now":1_800_000_000,"send_password":"separate signing words 8347"});
            let review = e.execute("prepare", &request.to_string()).unwrap();
            assert!(e.wallet.is_none());
            assert!(e
                .execute("sign", &json!({"id":review["id"]}).to_string())
                .is_err());
            assert!(e
                .execute(
                    "sign",
                    &json!({"id":review["id"],"send_password":"wrong signing words 0000"})
                        .to_string()
                )
                .is_err());
            assert!(e.draft.is_some());
            let result = e
                .execute(
                    "sign",
                    &json!({"id":review["id"],"send_password":"separate signing words 8347"})
                        .to_string(),
                )
                .unwrap();
            assert!(e.wallet.is_none() && e.secret.as_ref().unwrap().phrase.is_empty());
            assert!(e
                .open_outbox(&json!({"envelope":result["outbox"]}))
                .is_err());
            assert_eq!(e.open_outbox(&json!({"envelope":result["outbox"],"send_password":"separate signing words 8347"})).unwrap(),result["bundle"]);
        }
    }
    #[test]
    fn send_protection_rotation_disable_and_outer_password_change() {
        let mut e = fixture();
        e.configure_send(&json!({"password":"fixture-only-password","new_send_password":"separate signing words 8347"})).unwrap();
        assert!(e.configure_send(&json!({"password":"fixture-only-password","send_password":"wrong signing words 0000","new_send_password":""})).is_err());
        e.configure_send(&json!({"password":"fixture-only-password","send_password":"separate signing words 8347","new_send_password":"replacement signing words 9517"})).unwrap();
        assert!(e.open_signing("separate signing words 8347").is_err());
        assert!(e.open_signing("replacement signing words 9517").is_ok());
        assert!(e
            .change_password(
                &json!({"old":"fixture-only-password","password":"new viewing password 2815"})
            )
            .is_err());
        let result=e.change_password(&json!({"old":"fixture-only-password","password":"new viewing password 2815","send_password":"replacement signing words 9517"})).unwrap();
        let mut reopened = Engine::create_engine("testnet").unwrap();
        reopened
            .unlock(&json!({"password":"new viewing password 2815","envelope":result["envelope"]}))
            .unwrap();
        reopened.configure_send(&json!({"password":"new viewing password 2815","send_password":"replacement signing words 9517","new_send_password":""})).unwrap();
        assert!(!reopened.protected() && reopened.wallet.is_some());
        assert!(reopened
            .execute("generate", &json!({"profile":0}).to_string())
            .is_ok());
    }
    #[test]
    fn protected_catalogue_and_new_wallet_backup_gate_are_enforced() {
        let mut e = Engine::create_engine("testnet").unwrap();
        let result=e.initialize("create",&json!({"password":"viewing password 3816","send_password":"signing phrase words 2950"})).unwrap();
        assert!(e.seal().is_err());
        let words = result["phrase"]
            .as_str()
            .unwrap()
            .split_whitespace()
            .collect::<Vec<_>>();
        let answers = e
            .challenge
            .iter()
            .map(|(i, _)| words[*i])
            .collect::<Vec<_>>();
        assert!(e.confirm_backup(&json!({"answers":[]})).is_err());
        e.confirm_backup(&json!({"answers":answers})).unwrap();
        assert!(e.protected() && e.wallet.is_none());
        assert!(e
            .derive(&json!({"profile":0,"kind":0,"start":4999,"count":1}))
            .is_err());
        let wrong = e.address(0, 0, 0).unwrap()["address"]
            .as_str()
            .unwrap()
            .to_owned();
        e.cached_paths.insert((0, 0, 1), wrong);
        assert!(e
            .execute(
                "generate",
                &json!({"profile":0,"send_password":"signing phrase words 2950"}).to_string()
            )
            .is_err());
        assert!(e.wallet.is_none());
    }
    #[test]
    fn restore_scope_is_encrypted_enforced_and_backward_compatible() {
        let phrase =
            MnemonicPhrase::from_entropy(&[37; 16], MnemonicLength::from_word_count(12).unwrap())
                .unwrap();
        for scope in ["lattice", "hash", "both"] {
            let mut e = Engine::create_engine("testnet").unwrap();
            let result = e.initialize("restore", &json!({"phrase":phrase.as_sentence(),"password":"fixture-only-password","scope":scope})).unwrap();
            for p in 0..2 {
                let allowed = scope == "both" || scope == if p == 0 { "lattice" } else { "hash" };
                assert_eq!(!result["public"]["addresses"][p].is_null(), allowed);
                assert_eq!(e.address(p, 0, 1).is_ok(), allowed);
            }
            let envelope = result["envelope"].clone();
            let mut wrong_network = Engine::create_engine("mainnet").unwrap();
            assert!(wrong_network
                .unlock(&json!({"envelope":envelope,"password":"fixture-only-password"}))
                .is_err());
            let mut reopened = Engine::create_engine("testnet").unwrap();
            assert_eq!(
                reopened
                    .unlock(&json!({"envelope":envelope,"password":"fixture-only-password"}))
                    .unwrap()["scope"],
                scope
            );
            let mut old = serde_json::to_value(e.secret.as_ref().unwrap()).unwrap();
            old.as_object_mut().unwrap().remove("scope");
            let legacy: Secret = serde_json::from_value(old).unwrap();
            assert_eq!(legacy.scope, "both");
        }
        let mut e = Engine::create_engine("testnet").unwrap();
        assert!(e.initialize("restore",&json!({"phrase":phrase.as_sentence(),"password":"fixture-only-password","scope":"invalid"})).is_err());
    }
    #[test]
    fn new_web_wallets_are_twelve_word_dual_profile_and_minimal() {
        let mut e = Engine::create_engine("testnet").unwrap();
        assert!(e
            .initialize(
                "create",
                &json!({"words":24,"password":"fixture-only-password"})
            )
            .is_err());
        let result = e
            .initialize(
                "create",
                &json!({"password":"fixture-only-password","scope":"hash"}),
            )
            .unwrap();
        assert_eq!(
            result["phrase"]
                .as_str()
                .unwrap()
                .split_whitespace()
                .count(),
            12
        );
        assert_eq!(e.secret.as_ref().unwrap().scope, "both");
        assert_eq!(e.secret.as_ref().unwrap().scan_to, [[1, 0], [1, 0]]);
        e.public().unwrap();
        assert_eq!(e.addresses.len(), 2);
        assert!(e.seal().is_err());
    }
    fn fund(e: &mut Engine, profile: usize, count: usize) {
        let a = e.address(profile, 0, 0).unwrap();
        let lock = hex::decode(a["lock"].as_str().unwrap()).unwrap();
        for n in 0..count {
            let mut id = [profile as u8 + 1; 48];
            id[..8].copy_from_slice(&(n as u64).to_le_bytes());
            e.owned.push(WalletSpendUtxo {
                previous_txid: id,
                output_index: 0,
                value_atoms: 100_000_000,
                locking_script: lock.clone(),
            });
        }
    }
    #[test]
    fn stale_chain_cannot_prepare_a_payment() {
        let mut e = fixture();
        fund(&mut e, 0, 1);
        let address = e.address(0, 0, 1).unwrap()["address"]
            .as_str()
            .unwrap()
            .to_owned();
        let error = e
            .prepare(&json!({"address":address,"amount":"1000000","now":1_800_000_601u64}))
            .unwrap_err();
        assert!(error.contains("stale"));
        assert!(e.draft.is_none());
    }
    #[test]
    fn checked_derivation_ranges_do_not_wrap() {
        let mut e = Engine::create_engine("testnet").unwrap();
        for v in [
            json!({"profile":"4294967296","kind":0,"start":0,"count":1}),
            json!({"profile":0,"kind":0,"start":u64::MAX,"count":1}),
            json!({"profile":0,"kind":0,"start":4999,"count":2}),
            json!({"profile":0,"kind":0,"start":0,"count":0}),
        ] {
            assert!(e.derive(&v).is_err());
        }
    }
    #[test]
    fn generation_cap_is_independent_of_recovery_lookup() {
        let mut e = fixture();
        e.secret.as_mut().unwrap().next[0][0] = 99;
        assert_eq!(
            e.generate(&json!({"profile":0})).unwrap()["address"]["index"],
            99
        );
        assert!(e.generate(&json!({"profile":0})).is_err());
        assert_eq!(
            e.derive(&json!({"profile":0,"kind":0,"start":4999,"count":1}))
                .unwrap()["addresses"][0]["index"],
            4999
        );
        assert!(e.generate(&json!({"profile":0})).is_err());
    }
    #[test]
    fn approved_review_survives_extension_but_not_reorg() {
        let mut e = fixture();
        fund(&mut e, 0, 1);
        let recipient = e.address(0, 0, 1).unwrap()["address"].as_str().unwrap().to_owned();
        let review=e.prepare(&json!({"address":recipient,"amount":"1000000","inclusive":false,"now":1_800_000_000})).unwrap();
        let index=e.chain.headers.len()-1;
        let hash=e.chain.headers[index].block_hash();
        let mut extension=e.chain.headers[index].clone();extension.height+=1;
        e.chain.headers.push(extension);
        e.finish_review_chain_update(index,hash);
        assert_eq!(e.draft.as_ref().unwrap().id,review["id"].as_str().unwrap());
        assert!(!e.owned.is_empty());
        e.chain.headers[index].timestamp+=1;
        e.finish_review_chain_update(index,hash);
        assert!(e.draft.is_none());assert!(e.snapshot_tip.is_none());assert!(e.owned.is_empty());
    }
    #[test]
    fn both_profiles_and_mixed_max_preserve_review_and_saved_bytes() {
        for profiles in [vec![0], vec![1], vec![0, 1]] {
            let mut e = fixture();
            for p in &profiles {
                fund(&mut e, *p, 2);
            }
            let recipient = e.address(0, 0, 1).unwrap()["address"]
                .as_str()
                .unwrap()
                .to_owned();
            let amount = sum(e.owned.iter().map(|u| u.value_atoms)).unwrap();
            let r=e.prepare(&json!({"address":recipient,"amount":amount.to_string(),"inclusive":true,"now":1_800_000_000})).unwrap();
            assert_eq!(r["debit"], amount.to_string());
            assert!(r["parts"].as_u64().unwrap() >= profiles.len() as u64);
            let result = e.sign(r["id"].as_str().unwrap()).unwrap();
            assert_eq!(
                e.open_outbox(&json!({"envelope":result["outbox"]}))
                    .unwrap(),
                result["bundle"]
            );
            assert!(e.sign(r["id"].as_str().unwrap()).is_err());
            for part in result["bundle"]["parts"].as_array().unwrap() {
                let tx = Transaction::from_full_bytes(
                    &hex::decode(part["raw"].as_str().unwrap()).unwrap(),
                )
                .unwrap();
                assert_eq!(hex::encode(tx.txid()), part["txid"]);
                assert!(tx.full_bytes().len() <= combined::WEB_RAW_PART_LIMIT);
            }
        }
    }
    #[test]
    fn self_send_to_the_chosen_change_address_does_not_double_count() {
        let mut e = fixture();
        fund(&mut e, 0, 1);
        let recipient = e.address(0, 1, 0).unwrap()["address"]
            .as_str()
            .unwrap()
            .to_owned();
        let r=e.prepare(&json!({"address":recipient,"amount":"25000000","inclusive":false,"now":1_800_000_000})).unwrap();
        assert_eq!(r["received"], "25000000");
        assert!(e.sign(r["id"].as_str().unwrap()).is_ok());
    }
    #[test]
    fn large_hash_sweep_is_split_without_changing_the_approved_total() {
        let mut e = fixture();
        fund(&mut e, 1, 800);
        let recipient = e.address(0, 0, 1).unwrap()["address"]
            .as_str()
            .unwrap()
            .to_owned();
        let total = sum(e.owned.iter().map(|u| u.value_atoms)).unwrap();
        let r=e.prepare(&json!({"address":recipient,"amount":total.to_string(),"inclusive":true,"now":1_800_000_000})).unwrap();
        assert!(r["parts"].as_u64().unwrap() > 1);
        let signed = e.sign(r["id"].as_str().unwrap()).unwrap();
        assert_eq!(r["received"], signed["bundle"]["received"]);
        assert_eq!(r["fee"], signed["bundle"]["fee"]);
        for p in signed["bundle"]["parts"].as_array().unwrap() {
            assert!(p["raw"].as_str().unwrap().len() <= 120_000);
        }
    }
}
