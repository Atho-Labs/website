//! Stateful SPV verifier: no server-provided checkpoint or chainwork is trusted.
use atho_core::{
    block::{Block, BlockHeader},
    consensus::{pow, rules},
    crypto::hash::sha3_384,
    genesis,
    network::Network,
    transaction::Transaction,
};
use num_bigint::BigUint;
use serde_json::{json, Value};
use std::collections::BTreeMap;

pub struct Chain {
    network: Network,
    pub headers: Vec<BlockHeader>,
    candidate: Vec<BlockHeader>,
    pub proofs: BTreeMap<String, (Transaction, u64, [u8; 48])>,
    proof_bytes: usize,
}

fn header(encoded: &str) -> Result<BlockHeader, String> {
    if encoded.len() != atho_core::block::BLOCK_HEADER_CANONICAL_SIZE * 2 {
        return Err("Invalid canonical header length".into());
    }
    BlockHeader::from_canonical_bytes(&hex::decode(encoded).map_err(|_| "Invalid header encoding")?)
        .ok_or_else(|| "Invalid canonical header".into())
}

impl Chain {
    pub fn new(network: Network) -> Self {
        Self {
            network,
            headers: vec![genesis::genesis_block(network).header],
            candidate: vec![],
            proofs: BTreeMap::new(),
            proof_bytes: 0,
        }
    }
    pub fn tip(&self) -> Value {
        let h = self.headers.last().unwrap();
        json!({"height": h.height, "hash": hex::encode(h.block_hash()), "timestamp": h.timestamp})
    }
    pub fn begin(&mut self, reset: bool) -> usize {
        self.candidate = if reset {
            vec![genesis::genesis_block(self.network).header]
        } else {
            self.headers.clone()
        };
        self.candidate.len()
    }
    pub fn append(&mut self, rows: &[Value], now: u64) -> Result<(), String> {
        if rows.len() > 512
            || self.candidate.is_empty()
            || self.candidate.len() + rows.len() > 250_000
        {
            return Err("Header range exceeds browser limits".into());
        }
        for raw in rows {
            let h = header(raw.as_str().ok_or("Missing canonical header")?)?;
            let previous = self.candidate.last().unwrap();
            let context = self
                .candidate
                .iter()
                .rev()
                .take(256)
                .rev()
                .map(|header| Block {
                    header: header.clone(),
                    ..Default::default()
                })
                .collect::<Vec<_>>();
            if h.network_id != self.network
                || h.height != previous.height + 1
                || h.previous_block_hash != previous.block_hash()
                || !rules::is_supported_block_version(h.version, h.height)
                || !h.has_consensus_founders_hashes()
                || !pow::target_within_bounds(&h.difficulty_target_or_bits)
                || h.difficulty_target_or_bits
                    != pow::target_for_next_block_with_timestamp(
                        self.network,
                        &context,
                        h.timestamp,
                    )
                || !pow::next_block_timestamp_is_valid(&context, h.timestamp)
                || h.timestamp
                    > now
                        .saturating_add(atho_core::constants::MAX_FUTURE_BLOCK_TIMESTAMP_DRIFT_SECS)
                || !pow::meets_target(&h.block_hash(), &h.difficulty_target_or_bits)
            {
                self.candidate.clear();
                return Err("Header chain validation failed; sending is disabled".into());
            }
            self.candidate.push(h);
        }
        Ok(())
    }
    pub fn finish(&mut self, expected: &str, minimum_work: &str) -> Result<Value, String> {
        let tip = self.candidate.last().ok_or("No verified candidate chain")?;
        if hex::encode(tip.block_hash()) != expected {
            return Err("Header tip changed while syncing".into());
        }
        let work = |headers: &[BlockHeader]| {
            headers.iter().fold(BigUint::from(0u8), |sum, h| {
                sum + pow::block_proof(&h.difficulty_target_or_bits)
            })
        };
        let candidate_work = work(&self.candidate);
        let minimum = if minimum_work.is_empty() {
            BigUint::from(0u8)
        } else {
            BigUint::parse_bytes(minimum_work.as_bytes(), 16).ok_or("Invalid saved chainwork")?
        };
        if candidate_work < work(&self.headers) || candidate_work < minimum {
            return Err("Endpoint offered a lower-work chain".into());
        }
        self.headers = std::mem::take(&mut self.candidate);
        self.proofs.retain(|_, (_, height, hash)| {
            self.headers
                .get(*height as usize)
                .is_some_and(|h| h.block_hash() == *hash)
        });
        self.proof_bytes = self
            .proofs
            .values()
            .map(|(tx, _, _)| tx.full_bytes().len())
            .sum();
        let mut tip = self.tip();
        tip["work"] = json!(candidate_work.to_str_radix(16));
        Ok(tip)
    }
    pub fn proof(&mut self, txid: &str, proof: &Value) -> Result<Value, String> {
        if txid.len() != 96 {
            return Err("Invalid transaction ID".into());
        }
        let h = header(
            proof["raw_header_hex"]
                .as_str()
                .ok_or("Missing proof header")?,
        )?;
        if h.network_id != self.network || self.headers.get(h.height as usize) != Some(&h) {
            return Err("Transaction proof is outside the verified chain".into());
        }
        let encoded = proof["raw_transaction_hex"]
            .as_str()
            .ok_or("Missing proof transaction")?;
        if encoded.len() > atho_core::constants::MAX_TRANSACTION_RAW_BYTES * 2 {
            return Err("Proof transaction exceeds limit".into());
        }
        let tx =
            Transaction::from_full_bytes(&hex::decode(encoded).map_err(|_| "Invalid proof hex")?)
                .ok_or("Invalid canonical transaction")?;
        if hex::encode(tx.txid()) != txid {
            return Err("Transaction ID does not match proof".into());
        }
        let index = proof["transaction_index"]
            .as_u64()
            .ok_or("Invalid proof position")?;
        let count = proof["transaction_count"]
            .as_u64()
            .filter(|n| *n > index && *n <= 1_000_000)
            .ok_or("Invalid proof width")?;
        branch(tx.txid(), index, count, &proof["branch"], h.merkle_root)?;
        branch(
            tx.witness_commitment_hash(),
            index,
            count,
            &proof["witness_branch"],
            h.witness_root,
        )?;
        let summary = json!({"height": h.height, "coinbase": tx.is_coinbase(), "outputs": tx.outputs.iter().map(|o| json!({"atoms": o.value_atoms.to_string(), "lock": hex::encode(&o.locking_script)})).collect::<Vec<_>>()});
        if !self.proofs.contains_key(txid) {
            self.proof_bytes += tx.full_bytes().len();
        }
        if self.proof_bytes > 32 * 1024 * 1024 || self.proofs.len() > 8192 {
            return Err(
                "Proof cache exceeds browser limit; use a native wallet for this inventory".into(),
            );
        }
        self.proofs
            .insert(txid.to_owned(), (tx, h.height, h.block_hash()));
        Ok(summary)
    }
}

fn branch(
    mut root: [u8; 48],
    mut index: u64,
    mut width: u64,
    branch: &Value,
    expected: [u8; 48],
) -> Result<(), String> {
    let rows = branch
        .as_array()
        .filter(|b| b.len() <= 32)
        .ok_or("Invalid Merkle branch")?;
    for row in rows {
        if width <= 1 {
            return Err("Extra Merkle proof node".into());
        }
        let raw = row["hash"]
            .as_str()
            .filter(|s| s.len() == 96)
            .ok_or("Invalid proof hash")?;
        let hash: [u8; 48] = hex::decode(raw)
            .map_err(|_| "Invalid proof hash")?
            .try_into()
            .map_err(|_| "Invalid proof hash")?;
        let right = index % 2 == 0;
        if row["sibling_position"].as_str() != Some(if right { "right" } else { "left" })
            || (right && index + 1 == width && hash != root)
        {
            return Err("Invalid Merkle direction or odd leaf".into());
        }
        let mut bytes = Vec::with_capacity(96);
        bytes.extend(if right { root } else { hash });
        bytes.extend(if right { hash } else { root });
        root = sha3_384(&bytes);
        index /= 2;
        width = width.div_ceil(2);
    }
    if width != 1 || root != expected {
        return Err("Transaction inclusion proof does not match header".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_genesis_anchors_and_wrong_chain_fail_closed() {
        for network in [Network::Mainnet, Network::Testnet] {
            let mut c = Chain::new(network);
            c.begin(false);
            let anchor = hex::encode(genesis::genesis_hash(network));
            assert!(c.finish(&anchor, "").is_ok());
            c.begin(false);
            assert!(c.append(&[json!("00")], 0).is_err());
            c.begin(false);
            assert!(c.finish(&"00".repeat(48), "").is_err());
        }
    }
    #[test]
    fn merkle_shape_direction_and_root_are_enforced() {
        let leaf = [7; 48];
        assert!(branch(leaf, 0, 1, &json!([]), leaf).is_ok());
        assert!(branch(leaf, 0, 2, &json!([]), leaf).is_err());
        assert!(branch(
            leaf,
            0,
            1,
            &json!([{"hash":hex::encode(leaf),"sibling_position":"right"}]),
            leaf
        )
        .is_err());
        let mut bytes = leaf.to_vec();
        bytes.extend(leaf);
        let root = sha3_384(&bytes);
        let row = json!([{"hash":hex::encode(leaf),"sibling_position":"right"}]);
        assert!(branch(leaf, 0, 2, &row, root).is_ok());
        assert!(branch(leaf, 1, 2, &row, root).is_err());
    }
}
