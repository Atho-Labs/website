// Decimal strings at the boundary; integer atoms everywhere else.
export const U64_MAX=18446744073709551615n;
export function parseAmount(value){
  if(typeof value!=='string'||!/^\d+(?:\.\d{0,8})?$/.test(value))throw new Error('Enter an amount with no more than 8 decimal places.');
  const [whole,fraction='']=value.split('.');const atoms=BigInt(whole)*100000000n+BigInt(fraction.padEnd(8,'0'));
  if(atoms<=0n||atoms>U64_MAX)throw new Error('Amount must be positive and within the network integer limit.');return atoms;
}
export function formatAtoms(value,{fixed=false}={}){
  const atoms=BigInt(value);const negative=atoms<0n;const n=negative?-atoms:atoms;
  const whole=(n/100000000n).toString().replace(/\B(?=(\d{3})+(?!\d))/g,',');
  const tail=(n%100000000n).toString().padStart(8,'0');const fraction=fixed?tail:tail.replace(/0+$/,'');
  return `${negative?'-':''}${whole}${fraction?`.${fraction}`:''}`;
}
export function decimalAtoms(value){return formatAtoms(value,{fixed:true}).replaceAll(',','');}
export function groupInput(value){const [whole,fraction]=value.replaceAll(',','').split('.');return whole.replace(/^0+(?=\d)/,'').replace(/\B(?=(\d{3})+(?!\d))/g,',')+(fraction!==undefined?`.${fraction}`:'');}
