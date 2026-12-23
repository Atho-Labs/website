// A saved signed payment is never discarded because of an outage or a 404.
function fail(message,code='wallet_error'){throw Object.assign(new Error(message),{code});}
export async function checkPaymentInputs(review,{api,verifyTip}){
  for(let attempt=0;attempt<3;attempt++){
    const tip=await verifyTip();let changed=false;
    for(let start=0;start<review.inputs.length;start+=64){
      const inputs=review.inputs.slice(start,start+64),data=await api('/outpoints/status/batch',{outpoints:inputs});
      if(!Array.isArray(data.results)||data.results.length!==inputs.length)fail('Incomplete input check. Nothing was signed.');
      if(data.tip_hash!==tip){changed=true;break;}
      for(let i=0;i<inputs.length;i++){const row=data.results[i];if(row.txid!==inputs[i].txid||row.output_index!==inputs[i].output_index||row.error||row.outpoint_status?.status?.status!=='unspent')fail('An input is spent, reserved or unknown. Sync and review again.','review_expired');}
    }
    if(!changed)return;
  }
  fail('The network is moving during input checks. Sync and review again; nothing was signed.','review_expired');
}
export async function paymentKnown(part,api){
  try{const status=await api(`/tx/${part.txid}/status`);if(status.txid!==part.txid||!['confirmed','unconfirmed'].includes(status.status))fail('Could not verify the saved transaction status.','unknown_outcome');return true;}
  catch(error){if(error.code==='not_found')return false;throw error;}
}
export async function deliverPayment(bundle,{api,progress,complete}){
  const accepted=[];
  for(const [i,part]of bundle.parts.entries()){
    progress('Broadcasting payment',i,bundle.parts.length);
    if(!await paymentKnown(part,api)){
      const preflight=await api('/tx/test-accept',{raw_tx_hex:part.raw});
      if(preflight.txid!==part.txid)fail('Payment preflight identity mismatch.','unknown_outcome');
      if(preflight.allowed!==true){if(!await paymentKnown(part,api))fail('The saved payment was rejected. Its signed bytes are retained for safe retry.','payment_not_accepted');}
      else{
        try{const result=await api('/tx/broadcast',{raw_tx_hex:part.raw});if(result.txid!==part.txid||result.accepted!==true)fail('Broadcast acceptance is unknown.','unknown_outcome');}
        catch(error){
          // Check once after an ambiguous response, but NEVER relay it again.
          if(!await paymentKnown(part,api))throw error;
        }
      }
    }
    accepted.push(part.txid);
  }
  await complete();return {txids:accepted,received:bundle.received,fee:bundle.fee};
}
