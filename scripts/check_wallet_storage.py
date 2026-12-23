"""Real IndexedDB failure/atomicity checks; ciphertext fixtures, no keys or sends."""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    page=browser.new_page();page.goto('http://127.0.0.1:8081/webwallet/')
    result=page.evaluate('''async()=>{
      const {WalletStorage}=await import('/webwallet/assets/storage.mjs');
      const db=new WalletStorage('atho-storage-fixture'),passed=[];
      const check=(ok,name)=>{if(!ok)throw new Error(name);passed.push(name);};
      const a={metadata:{id:'fixture',network:'testnet'},nonce:'aa',ciphertext:'encrypted-fixture-a'},b={...a,nonce:'bb'},outbox={ciphertext:'encrypted-payment-fixture'};
      const original=IDBDatabase.prototype.transaction,put=IDBObjectStore.prototype.put;let strict=0;
      IDBDatabase.prototype.transaction=function(stores,mode,options){if(options?.durability==='strict')strict++;return original.call(this,stores,mode,options);};
      try{
        await db.write('vaults','fixture',a);
        check(JSON.stringify(await db.read('vaults','fixture'))===JSON.stringify(a)&&strict>0,'critical write requests strict durability and verifies readback');
        IDBObjectStore.prototype.put=function(value,key){if(this.name==='outbox')throw new DOMException('Synthetic quota failure','QuotaExceededError');return put.call(this,value,key);};
        let failed=false;try{await db.savePayment('fixture',b,outbox);}catch(e){failed=e.code==='wallet_storage_unavailable';}
        IDBObjectStore.prototype.put=put;
        check(failed&&(await db.read('vaults','fixture')).nonce==='aa'&&!await db.read('outbox','fixture'),'failed outbox write rolls back vault and never permits relay');
        await db.savePayment('fixture',b,outbox);
        check((await db.read('vaults','fixture')).nonce==='bb'&&(await db.read('outbox','fixture')).ciphertext===outbox.ciphertext,'payment and counter envelope commit together');
        IDBDatabase.prototype.transaction=function(stores,mode,options){if(options?.durability==='strict')throw new TypeError('Synthetic older-browser option rejection');return original.call(this,stores,mode);};
        await db.write('vaults','legacy',a);
        check(!!await db.read('vaults','legacy'),'older-browser option fallback still verifies completed writes');
        IDBDatabase.prototype.transaction=original;
        const handle=await db.open();await new Promise((resolve,reject)=>{const tx=handle.transaction('vaults','readwrite');tx.objectStore('vaults').delete('fixture');tx.oncomplete=resolve;tx.onabort=reject;});
        for(const operation of [()=>db.write('vaults','fixture',a,true),()=>db.savePayment('fixture',a,outbox)]){let lost=false;try{await operation();}catch(e){lost=e.code==='wallet_storage_lost';}check(lost&&!await db.read('vaults','fixture'),'deleted wallet is not silently recreated');}
        handle.dispatchEvent(new Event('versionchange'));
        check((await db.open())!==handle&&!!await db.read('vaults','legacy'),'version-change closes cached handle and reopens safely');
        const storage=await import('/webwallet/assets/browser-storage.mjs');
        check(storage.RECOVERY_COPY.includes('site data')&&storage.RECOVERY_COPY.includes('recovery phrase'),'recovery copy explains site-data removal');
        const descriptor=Object.getOwnPropertyDescriptor(navigator,'storage');
        try{
          Object.defineProperty(navigator,'storage',{configurable:true,value:{persisted:async()=>false,persist:async()=>false}});
          const denied=await storage.storageProtection(true);check(!denied.protected&&denied.supported,'denied persistence is not reported as protected');
          Object.defineProperty(navigator,'storage',{configurable:true,value:undefined});
          const unsupported=await storage.storageProtection(true);check(!unsupported.protected&&!unsupported.supported,'unsupported persistence remains an explicit best-effort limitation');
        }finally{if(descriptor)Object.defineProperty(navigator,'storage',descriptor);else delete navigator.storage;}
      }finally{IDBObjectStore.prototype.put=put;IDBDatabase.prototype.transaction=original;db.handle?.close();}
      return passed;
    }''')
    browser.close();print('PASS:', '; '.join(result))
