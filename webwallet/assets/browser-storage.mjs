export const RECOVERY_COPY='Your wallet. Your keys. Your recovery phrase. Your encrypted wallet is saved in this browser, not in an Atho account. Clearing site data, removing this browser profile, private browsing, or history cleanup that includes site data can remove it. Keep your recovery phrase offline so you can restore your wallet. Atho cannot recover it for you.';
export async function storageProtection(request=false){
  if(!navigator.storage?.persisted)return {protected:false,supported:false};
  try{let protectedStorage=await navigator.storage.persisted();if(request&&!protectedStorage&&navigator.storage.persist)protectedStorage=await navigator.storage.persist();return {protected:!!protectedStorage,supported:true};}catch{return {protected:false,supported:false};}
}
