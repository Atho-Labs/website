// Block nonces are unsigned 64-bit integers, not floating-point measurements.
export function nonceText(value) {
  if (typeof value === 'number') {
    if (!Number.isSafeInteger(value) || value < 0) return null;
    value = String(value);
  } else if (typeof value === 'bigint') {
    value = value.toString();
  }
  if (typeof value !== 'string' || !/^[0-9]{1,20}$/.test(value)) return null;
  const nonce = BigInt(value);
  return nonce <= 18446744073709551615n ? nonce.toString() : null;
}
