import assert from 'node:assert/strict';
import {walletHostDecision as decide} from '../webwallet/assets/host-migration.mjs';
assert.equal(decide({hostname:'explorer.atho.io',vaults:[]}).redirect,'https://webwallet.atho.io/');
assert.equal(decide({hostname:'atho.io',vaults:[]}).redirect,'https://webwallet.atho.io/');
assert.equal(decide({hostname:'atho.io',search:'?network=testnet',hash:'#receive',vaults:[]}).redirect,'https://webwallet.atho.io/?network=testnet#receive');
assert.equal(decide({hostname:'atho.io',search:'?legacy=1',vaults:[]}).redirect,undefined);
for (const hostname of ['atho.io','www.atho.io','explorer.atho.io']) {
  const vaults=Object.freeze([Object.freeze({id:'saved',network:'testnet'})]);
  assert.equal(decide({hostname,vaults}).redirect,undefined);
  assert.equal(vaults.length,1);
}
assert.equal(decide({hostname:'webwallet.atho.io',vaults:[]}).href,'https://atho.io/webwallet/?legacy=1');
assert.equal(decide({hostname:'localhost',vaults:[]}),null);
assert.throws(()=>decide({hostname:'atho.io'}));
console.log('PASS: saved wallets in either network stay on their original origin; empty origins redirect with deep links; legacy override and unknown inventory stay safe.');
