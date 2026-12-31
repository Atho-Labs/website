// Origin changes never transfer, delete or unlock browser wallet storage.
export function walletHostDecision({hostname,search='',hash='',vaults}) {
  if (!Array.isArray(vaults)) throw new Error('Wallet inventory is unavailable.');
  const legacy=['atho.io','www.atho.io','explorer.atho.io'].includes(hostname);
  const params=new URLSearchParams(search);
  if (legacy && vaults.length===0 && params.get('legacy')!=='1') {
    params.delete('legacy');
    const query=params.toString();
    return {redirect:`https://webwallet.atho.io/${query?'?'+query:''}${hash}`};
  }
  if (legacy) return {message:'Your saved wallets stay on this address. You can continue using them here. The new web wallet address has separate browser storage.',href:'https://webwallet.atho.io/',label:'Open the new web wallet'};
  if (hostname==='webwallet.atho.io') return {message:'Previously saved a wallet at atho.io or www.atho.io? It remains available at the original address. Browser wallet storage does not move between addresses.',href:'https://atho.io/webwallet/?legacy=1',label:'Open wallets saved at atho.io',otherHref:'https://www.atho.io/webwallet/?legacy=1',otherLabel:'Open wallets saved at www.atho.io'};
  return null;
}
