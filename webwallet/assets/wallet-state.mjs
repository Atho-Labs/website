// Connection health and payment readiness are different states. No secrets here.
export function connectionState(snapshot,error='',now=Date.now()){
  if(!snapshot)return {label:error?'Reconnecting':'Connecting',kind:error?'stale':'is-connecting'};
  if(snapshot.stale&&error===snapshot.warning)return {label:'Waiting for blocks',kind:'stale'};
  if(error||!Number.isFinite(snapshot.updated)||now-snapshot.updated>=90000)return {label:'Reconnecting',kind:'stale'};
  return {label:'Synced',kind:'is-synced'};
}
export function paymentBlockReason(snapshot,error='',now=Date.now()){
  if(!snapshot)return error||'Checking your wallet. Wait for a complete verified balance before continuing.';
  if(snapshot.outbox)return 'A signed payment is already saved. Check that payment before creating another.';
  if(snapshot.stale)return 'Waiting for a fresh network block. Sending is paused; your wallet remains connected.';
  if(error)return error;
  if(!Number.isFinite(snapshot.updated)||now-snapshot.updated>=90000)return 'Your balance needs a fresh network check. Reconnect before continuing.';
  if(!snapshot.relay)return 'Transaction relay is unavailable on this connection. You can still receive.';
  if(BigInt(snapshot.available)<=0n)return 'No available balance to spend. Pending funds need confirmations or mining maturity. If you restored an existing wallet, check Address recovery in Settings.';
  return '';
}
