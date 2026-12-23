//! Versioned authenticated vault. Only ciphertext crosses into persistent storage.
use aes_gcm::{
    aead::{Aead, Payload},
    Aes256Gcm, KeyInit, Nonce,
};
use argon2::{Algorithm, Argon2, Params, Version};
use serde::{Deserialize, Serialize};
use zeroize::Zeroizing;

pub const MEMORY_KIB: u32 = 65_536;
pub const PASSES: u32 = 3;

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Metadata {
    pub version: u32,
    pub purpose: String,
    pub id: String,
    pub name: String,
    pub network: String,
    pub genesis: String,
    pub kdf: String,
    pub memory_kib: u32,
    pub passes: u32,
    pub lanes: u32,
    pub salt: String,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Envelope {
    pub metadata: Metadata,
    pub nonce: String,
    pub ciphertext: String,
}

pub fn random<const N: usize>() -> Result<[u8; N], String> {
    let mut bytes = [0u8; N];
    getrandom::getrandom(&mut bytes).map_err(|_| "Secure random source unavailable")?;
    Ok(bytes)
}

pub fn key(password: &str, m: &Metadata) -> Result<Zeroizing<[u8; 32]>, String> {
    if m.version != 1
        || !matches!(m.purpose.as_str(), "wallet" | "outbox" | "signer")
        || m.kdf != "argon2id-v19"
        || m.memory_kib != MEMORY_KIB
        || m.passes != PASSES
        || m.lanes != 1
        || m.id.len() != 32
        || hex::decode(&m.id)
            .map_err(|_| "Invalid vault identifier")?
            .len()
            != 16
        || m.name.chars().count() > 48
        || m.genesis.len() != 96
        || !matches!(m.network.as_str(), "testnet" | "mainnet")
    {
        return Err("Unsupported or damaged vault metadata".into());
    }
    if password.chars().count() < 8 || password.len() > 1024 {
        return Err(
            "Use a password of at least 8 characters (a long unique phrase is stronger)".into(),
        );
    }
    let salt = hex::decode(&m.salt).map_err(|_| "Invalid vault salt")?;
    if salt.len() != 16 {
        return Err("Invalid vault salt".into());
    }
    let params = Params::new(MEMORY_KIB, PASSES, 1, Some(32)).map_err(|_| "KDF unavailable")?;
    let mut output = Zeroizing::new([0; 32]);
    Argon2::new(Algorithm::Argon2id, Version::V0x13, params)
        .hash_password_into(password.as_bytes(), &salt, output.as_mut())
        .map_err(|_| "Could not derive vault key")?;
    Ok(output)
}

pub fn seal(metadata: &Metadata, key: &[u8; 32], plain: &[u8]) -> Result<Envelope, String> {
    if plain.len() > 4 * 1024 * 1024 {
        return Err("Vault payload exceeds limit".into());
    }
    let nonce = random::<12>()?;
    let aad = serde_json::to_vec(metadata).map_err(|_| "Invalid vault metadata")?;
    let ciphertext = Aes256Gcm::new_from_slice(key)
        .map_err(|_| "Invalid vault key")?
        .encrypt(
            Nonce::from_slice(&nonce),
            Payload {
                msg: plain,
                aad: &aad,
            },
        )
        .map_err(|_| "Could not encrypt wallet")?;
    Ok(Envelope {
        metadata: metadata.clone(),
        nonce: hex::encode(nonce),
        ciphertext: hex::encode(ciphertext),
    })
}

pub fn open(envelope: &Envelope, key: &[u8; 32]) -> Result<Zeroizing<Vec<u8>>, String> {
    if envelope.ciphertext.len() > 8 * 1024 * 1024 + 32 {
        return Err("Vault exceeds size limit".into());
    }
    let nonce = hex::decode(&envelope.nonce).map_err(|_| "Invalid vault nonce")?;
    if nonce.len() != 12 {
        return Err("Invalid vault nonce".into());
    }
    let ciphertext = hex::decode(&envelope.ciphertext).map_err(|_| "Invalid vault ciphertext")?;
    let aad = serde_json::to_vec(&envelope.metadata).map_err(|_| "Invalid vault metadata")?;
    Aes256Gcm::new_from_slice(key)
        .map_err(|_| "Invalid vault key")?
        .decrypt(
            Nonce::from_slice(&nonce),
            Payload {
                msg: &ciphertext,
                aad: &aad,
            },
        )
        .map(Zeroizing::new)
        .map_err(|_| "Wrong password or damaged wallet backup".into())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn metadata() -> Metadata {
        Metadata {
            version: 1,
            purpose: "wallet".into(),
            id: "aa".repeat(16),
            name: "Test".into(),
            network: "testnet".into(),
            genesis: "bb".repeat(48),
            kdf: "argon2id-v19".into(),
            memory_kib: MEMORY_KIB,
            passes: PASSES,
            lanes: 1,
            salt: "cc".repeat(16),
        }
    }
    #[test]
    fn nonce_uniqueness_metadata_and_tags_are_authenticated() {
        let m = metadata();
        let k = [7; 32];
        let e = seal(&m, &k, b"private phrase").unwrap();
        let another = seal(&m, &k, b"private phrase").unwrap();
        assert_ne!(e.nonce, another.nonce);
        assert_eq!(open(&e, &k).unwrap().as_slice(), b"private phrase");
        assert!(open(&e, &[8; 32]).is_err());
        let mut changed = e.clone();
        changed.metadata.name.push('x');
        assert!(open(&changed, &k).is_err());
        let mut changed = e.clone();
        changed.metadata.network = "mainnet".into();
        assert!(open(&changed, &k).is_err());
        let mut changed = e.clone();
        let byte = u8::from_str_radix(&changed.ciphertext[..2], 16).unwrap() ^ 1;
        changed
            .ciphertext
            .replace_range(..2, &format!("{byte:02x}"));
        assert!(open(&changed, &k).is_err());
        let mut changed = e;
        changed.nonce = "00".into();
        assert!(open(&changed, &k).is_err());
    }
    #[test]
    fn hostile_kdf_parameters_and_short_password_fail_before_allocation() {
        let mut m = metadata();
        m.memory_kib = u32::MAX;
        assert!(key("correct horse", &m).is_err());
        assert!(key("short", &metadata()).is_err());
        m = metadata();
        m.passes = 0;
        assert!(key("correct horse", &m).is_err());
    }
    #[test]
    fn production_kdf_round_trip_and_wrong_password() {
        let m = metadata();
        let k = key("test-password-only", &m).unwrap();
        let e = seal(&m, &k, b"test-only payload").unwrap();
        let wrong = key("another-password", &m).unwrap();
        assert!(open(&e, &wrong).is_err());
        assert_eq!(open(&e, &k).unwrap().as_slice(), b"test-only payload");
    }
}
