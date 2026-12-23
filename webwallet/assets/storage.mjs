// Only encrypted vaults/outboxes and public chain caches belong in this database.
export function storageError(lost=false){return Object.assign(new Error(lost?'The saved wallet was removed from this browser. Restore your recovery phrase or encrypted backup.':'Browser storage could not safely save the encrypted wallet. Nothing new was broadcast. Keep your recovery phrase and free browser space before retrying.'),{code:lost?'wallet_storage_lost':'wallet_storage_unavailable'});}
export class WalletStorage{
  constructor(name='atho-web-wallet-v1'){this.name=name;this.handle=null;this.opening=null;}
  async open(){
    if(this.handle)return this.handle;
    if(this.opening)return this.opening;
    this.opening=new Promise((resolve,reject)=>{
      let settled=false;const request=indexedDB.open(this.name,1);
      request.onupgradeneeded=()=>{for(const name of ['vaults','outbox','headers','proofs'])request.result.createObjectStore(name);};
      request.onsuccess=()=>{
        const handle=request.result;if(settled){handle.close();return;}settled=true;this.handle=handle;
        handle.onversionchange=()=>{handle.close();if(this.handle===handle)this.handle=null;};
        handle.onclose=()=>{if(this.handle===handle)this.handle=null;};resolve(handle);
      };
      request.onerror=request.onblocked=()=>{settled=true;reject(storageError());};
    });
    try{return await this.opening;}finally{this.opening=null;}
  }
  transaction(handle,stores,critical=false){
    if(critical){try{return handle.transaction(stores,'readwrite',{durability:'strict'});}catch(error){if(!['TypeError','NotSupportedError'].includes(error.name))throw storageError();}}
    return handle.transaction(stores,'readwrite');
  }
  async read(store,key){
    const handle=await this.open();return new Promise((resolve,reject)=>{
      try{const request=handle.transaction(store).objectStore(store).get(key);request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(storageError());}catch{reject(storageError());}
    });
  }
  async write(store,key,value,mustExist=false){
    const critical=['vaults','outbox'].includes(store),handle=await this.open();
    await new Promise((resolve,reject)=>{
      let missing=false,tx;
      try{
        tx=this.transaction(handle,store,critical);const table=tx.objectStore(store);
        tx.oncomplete=resolve;tx.onabort=tx.onerror=()=>reject(storageError(missing));
        if(mustExist){const request=table.get(key);request.onsuccess=()=>{try{if(!request.result){missing=true;tx.abort();}else table.put(value,key);}catch{tx.abort();}};}
        else table.put(value,key);
      }catch{try{tx?.abort();}catch{}reject(storageError());}
    });
    if(critical&&JSON.stringify(await this.read(store,key))!==JSON.stringify(value))throw storageError();
  }
  async savePayment(id,envelope,outbox){
    const handle=await this.open();
    await new Promise((resolve,reject)=>{
      let missing=false,tx;
      try{
        tx=this.transaction(handle,['vaults','outbox'],true);const vaults=tx.objectStore('vaults');
        tx.oncomplete=resolve;tx.onabort=tx.onerror=()=>reject(storageError(missing));
        const request=vaults.get(id);request.onsuccess=()=>{try{if(!request.result){missing=true;tx.abort();return;}vaults.put(envelope,id);tx.objectStore('outbox').put(outbox,id);}catch{tx.abort();}};
      }catch{try{tx?.abort();}catch{}reject(storageError());}
    });
    // Both reads share one snapshot; a failed confirmation never permits relay.
    const stored=await new Promise((resolve,reject)=>{
      try{const tx=handle.transaction(['vaults','outbox']),a=tx.objectStore('vaults').get(id),b=tx.objectStore('outbox').get(id);tx.oncomplete=()=>resolve([a.result,b.result]);tx.onabort=tx.onerror=()=>reject(storageError());}catch{reject(storageError());}
    });
    if(JSON.stringify(stored)!==JSON.stringify([envelope,outbox]))throw storageError();
  }
}
