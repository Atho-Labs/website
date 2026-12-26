import assert from 'node:assert/strict';
import { nonceText } from '../assets/js/explorer-integers.mjs';

for (const value of [0, 208198, Number.MAX_SAFE_INTEGER, '0', '208198', '9007199254740992', '18446744073709551615', 18446744073709551615n]) {
  assert.equal(nonceText(value), String(value));
}
assert.equal(nonceText('0001'), '1');
for (const value of [null, undefined, true, false, -1, -1n, 1.5, NaN, Infinity, 9007199254740992, '', '-1', '1e10', ' 1', '18446744073709551616', '0'.repeat(21), '<script>']) {
  assert.equal(nonceText(value), null);
}
console.log('PASS: exact u64 nonce display; zero and maximum value; unsafe numbers and malformed values rejected.');
