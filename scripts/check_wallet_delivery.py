"""Deterministic payment networking regressions. No real signing or broadcasts."""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    page=browser.new_page();page.goto('http://127.0.0.1:8081/webwallet/')
    assert page.evaluate('''async()=>{
      const {checkPaymentInputs,paymentKnown,deliverPayment}=await import('/webwallet/assets/payment-network.mjs');
      const assert=(ok,message)=>{if(!ok)throw Error(message);};
      const review={inputs:[{txid:'input',output_index:0}]};let checks=0,tips=0;
      await checkPaymentInputs(review,{verifyTip:async()=>String(++tips),api:async()=>({tip_hash:String(++checks),results:[{...review.inputs[0],outpoint_status:{status:{status:'unspent'}}}]})});
      assert(checks===1,'ordinary extension should pass');
      checks=0;tips=0;
      await checkPaymentInputs(review,{verifyTip:async()=>String(++tips),api:async()=>({tip_hash:++checks===1?'moved':String(tips),results:[{...review.inputs[0],outpoint_status:{status:{status:'unspent'}}}]})});
      assert(checks===2,'tip race should retry once');
      tips=0;let failed=false;
      try{await checkPaymentInputs(review,{verifyTip:async()=>String(++tips),api:async()=>({tip_hash:'always-moving',results:[{}]})});}catch(e){failed=e.code==='review_expired';}
      assert(failed&&tips===3,'moving chain must stop after bounded retries');
      failed=false;try{await checkPaymentInputs(review,{verifyTip:async()=>'tip',api:async()=>({tip_hash:'tip',results:[{...review.inputs[0],outpoint_status:{status:{status:'spent'}}}]})});}catch(e){failed=e.code==='review_expired';}assert(failed,'spent inputs must block');
      const bundle={parts:[{txid:'part-one',raw:'fixture'}],received:'1000',fee:'10'};
      let relays=0,cleared=0,known=false;
      const api=async(path)=>{
        if(path.endsWith('/status')){if(!known)throw Object.assign(Error('missing'),{code:'not_found'});return {txid:'part-one',status:'unconfirmed'};}
        if(path==='/tx/test-accept')return {allowed:true,txid:'part-one'};
        if(path==='/tx/broadcast'){relays++;known=true;throw Object.assign(Error('lost reply'),{code:'broadcast_outcome_unknown'});}
        throw Error('Unexpected route');
      };
      const deps={api,progress:()=>{},complete:async()=>cleared++};
      await deliverPayment(bundle,deps);assert(relays===1&&cleared===1,'unknown relay must reconcile without duplicate broadcast');
      await deliverPayment(bundle,deps);assert(relays===1&&cleared===2,'known payment clears without relay');
      cleared=0;failed=false;try{await deliverPayment(bundle,{...deps,api:async()=>{throw Object.assign(Error('offline'),{code:'network_unavailable'});}});}catch{failed=true;}
      assert(failed&&cleared===0,'offline payment must remain saved');
      known=false;failed=false;try{await deliverPayment(bundle,{...deps,api:async(path)=>path==='/tx/test-accept'?{allowed:false,txid:'part-one'}:api(path)});}catch(e){failed=e.code==='payment_not_accepted';}
      assert(failed&&cleared===0&&relays===1,'rejected preflight must not relay or erase saved bytes');
      return true;
    }''')
    browser.close()
print('PASS: normal block extension, bounded moving-tip retry, spent-input blocking, first-send lookup, ambiguous relay reconciliation, known-payment cleanup, outage/rejection retention; no live sends.')
