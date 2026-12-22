// SPDX-License-Identifier: Apache-2.0
// Copyright (c) Atho contributors

//! A payment may span profiles, but every transaction remains homogeneous.
//! Adapted from Atho mobile's reviewed payment partitioner; canonical construction
//! and signing remain in atho-wallet. Keep the 60 KiB public API transport limit.
use super::*;

// Current public nodes cap preflight JSON at 128 KiB, including hex encoding.
// Keep headroom below that cap and bound one browser signing/relay operation.
// This is transport policy, not a change to consensus block/transaction limits.
pub(super) const WEB_RAW_PART_LIMIT: usize = 60_000;

fn checked_sum(mut values: impl Iterator<Item = u64>) -> Result<u64, String> {
    values.try_fold(0u64, |sum, value| {
        sum.checked_add(value)
            .ok_or("Payment amount overflow".into())
    })
}

fn normalized_plan(
    wallet: &Wallet,
    inputs: &[WalletSpendUtxo],
    recipient: &WalletSpendRecipient,
    amount: u64,
    inclusive: bool,
    rate: Option<u64>,
) -> Result<WalletSpendBatchPlan, String> {
    let mut plan = wallet
        .plan_single_recipient_batches_with_raw_limit(
            inputs,
            WalletSpendRecipient {
                locking_script: recipient.locking_script.clone(),
                amount_atoms: amount,
            },
            inclusive,
            rate,
            WEB_RAW_PART_LIMIT,
        )
        .map_err(|e| e.to_string())?;
    for chunk in &mut plan.chunks {
        let input = checked_sum(chunk.selected_utxos.iter().map(|u| u.value_atoms))?;
        let recipient_amount = if inclusive {
            chunk
                .requested_amount_atoms
                .checked_sub(chunk.estimate.estimated_fee_atoms)
                .ok_or("Amount cannot cover its fee")?
        } else {
            chunk.requested_amount_atoms
        };
        if recipient_amount < DUST_RELAY_VALUE_ATOMS {
            return Err("A payment part would be below the minimum output after fees".into());
        }
        if !chunk.change_required {
            let fee = input
                .checked_sub(recipient_amount)
                .ok_or("Invalid payment part")?;
            // Inclusive review subtracts the total fee from the total budget.
            // A dust remainder must therefore be counted in the part's budget.
            if inclusive {
                chunk.requested_amount_atoms = input;
                chunk.recipient.amount_atoms = input;
            }
            chunk.estimate.estimated_fee_atoms = fee;
        }
    }
    plan.requested_amount_atoms =
        checked_sum(plan.chunks.iter().map(|c| c.requested_amount_atoms))?;
    if plan.requested_amount_atoms != amount {
        return Err("Payment partition would exceed the reviewed budget".into());
    }
    plan.estimated_total_fee_atoms =
        checked_sum(plan.chunks.iter().map(|c| c.estimate.estimated_fee_atoms))?;
    Ok(plan)
}

fn minimum_budget(
    wallet: &Wallet,
    inputs: &[WalletSpendUtxo],
    recipient: &WalletSpendRecipient,
    inclusive: bool,
    rate: Option<u64>,
) -> Option<u64> {
    let mut amount = DUST_RELAY_VALUE_ATOMS;
    for _ in 0..64 {
        if normalized_plan(wallet, inputs, recipient, amount, inclusive, rate).is_ok() {
            return Some(amount);
        }
        if !inclusive {
            return None;
        }
        let plan = wallet
            .plan_single_recipient_batches_with_raw_limit(
                inputs,
                WalletSpendRecipient {
                    locking_script: recipient.locking_script.clone(),
                    amount_atoms: amount,
                },
                true,
                rate,
                WEB_RAW_PART_LIMIT,
            )
            .ok()?;
        let next = plan
            .estimated_total_fee_atoms
            .checked_add(DUST_RELAY_VALUE_ATOMS.checked_mul(plan.chunks.len() as u64)?)?;
        if next <= amount {
            // A tiny profile can be spendable only as an exact sweep: it has
            // enough for a payment, but not for both payment and change.
            let total = checked_sum(inputs.iter().map(|u| u.value_atoms)).ok()?;
            return normalized_plan(wallet, inputs, recipient, total, inclusive, rate)
                .ok()
                .map(|_| total);
        }
        amount = next;
    }
    None
}

pub(super) fn plan_combined(
    wallet: &Wallet,
    candidates: &[WalletSpendUtxo],
    recipient: WalletSpendRecipient,
    inclusive: bool,
    rate: Option<u64>,
) -> Result<WalletSpendBatchPlan, String> {
    let mut seen = HashSet::new();
    if candidates
        .iter()
        .any(|candidate| !seen.insert((candidate.previous_txid, candidate.output_index)))
    {
        return Err("Duplicate wallet outpoint in payment candidates".into());
    }
    let mut sources = Vec::new();
    for profile in [
        WalletProfile::StandardFalcon512,
        WalletProfile::HashSlhDsaShake128s,
    ] {
        let Some(branch) = wallet.branch(profile) else {
            continue;
        };
        let inputs = candidates
            .iter()
            .filter(|c| {
                atho_core::address::authorization_profile_from_locking_script(&c.locking_script)
                    == Some(profile.authorization_profile())
            })
            .cloned()
            .collect::<Vec<_>>();
        if !inputs.is_empty() {
            sources.push((branch, inputs));
        }
    }
    let mut options = Vec::new();
    for (branch, inputs) in &sources {
        if let Ok(plan) = normalized_plan(
            branch,
            inputs,
            &recipient,
            recipient.amount_atoms,
            inclusive,
            rate,
        ) {
            options.push(plan);
        }
    }
    if sources.len() == 2 {
        for order in [[0usize, 1usize], [1, 0]] {
            let (first, first_inputs) = &sources[order[0]];
            let (last, last_inputs) = &sources[order[1]];
            let capacity = |branch: &Wallet, inputs: &[WalletSpendUtxo]| -> Option<u64> {
                let total = checked_sum(inputs.iter().map(|u| u.value_atoms)).ok()?;
                let sweep = normalized_plan(branch, inputs, &recipient, total, true, rate).ok()?;
                if inclusive {
                    Some(total)
                } else {
                    total.checked_sub(sweep.estimated_total_fee_atoms)
                }
            };
            let (Some(first_cap), Some(last_cap), Some(first_min), Some(last_min)) = (
                capacity(first, first_inputs),
                capacity(last, last_inputs),
                minimum_budget(first, first_inputs, &recipient, inclusive, rate),
                minimum_budget(last, last_inputs, &recipient, inclusive, rate),
            ) else {
                continue;
            };
            let low = first_min.max(recipient.amount_atoms.saturating_sub(last_cap));
            let Some(high) = recipient
                .amount_atoms
                .checked_sub(last_min)
                .map(|v| v.min(first_cap))
            else {
                continue;
            };
            if low > high {
                continue;
            }
            let mut allocations = vec![high, low, low + (high - low) / 2];
            allocations.sort_unstable();
            allocations.dedup();
            for allocation in allocations {
                let Ok(mut a) =
                    normalized_plan(first, first_inputs, &recipient, allocation, inclusive, rate)
                else {
                    continue;
                };
                let Ok(b) = normalized_plan(
                    last,
                    last_inputs,
                    &recipient,
                    recipient.amount_atoms - allocation,
                    inclusive,
                    rate,
                ) else {
                    continue;
                };
                a.chunks.extend(b.chunks);
                a.requested_amount_atoms = recipient.amount_atoms;
                a.total_input_atoms = a
                    .total_input_atoms
                    .checked_add(b.total_input_atoms)
                    .ok_or("Payment amount overflow")?;
                a.estimated_total_fee_atoms = a
                    .estimated_total_fee_atoms
                    .checked_add(b.estimated_total_fee_atoms)
                    .ok_or("Payment fee overflow")?;
                options.push(a);
            }
        }
    }
    options.into_iter().min_by_key(|plan| (plan.estimated_total_fee_atoms, plan.chunks.iter().map(|c| c.estimate.signer_group_count).sum::<usize>(), plan.chunks.len(), plan.chunks.iter().filter(|c| c.change_required).count(), plan.total_input_atoms)).ok_or_else(|| "The available coins cannot cover this payment and its fees with valid minimum-size outputs. Try Max (fees included), a smaller amount, or Advanced coin control.".into())
}

pub(super) fn chunk_profile(
    chunk: &atho_wallet::wallet::WalletSpendBatchChunk,
) -> Result<WalletProfile, String> {
    let profile = chunk
        .selected_utxos
        .first()
        .and_then(|u| {
            atho_core::address::authorization_profile_from_locking_script(&u.locking_script)
        })
        .ok_or("Payment part has no valid inputs")?;
    let profile = [
        WalletProfile::StandardFalcon512,
        WalletProfile::HashSlhDsaShake128s,
    ]
    .into_iter()
    .find(|p| p.authorization_profile() == profile)
    .ok_or("Unsupported payment profile")?;
    if chunk.selected_utxos.iter().any(|u| {
        atho_core::address::authorization_profile_from_locking_script(&u.locking_script)
            != Some(profile.authorization_profile())
    }) {
        return Err("Mixed profiles in one transaction are not permitted".into());
    }
    Ok(profile)
}
