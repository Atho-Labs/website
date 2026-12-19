// Deterministic, bounded layout math. No chart library or cryptographic work.
export function blockAge(timestamp, now = Date.now()/1000) {
  if(timestamp == null || !Number.isFinite(Number(timestamp))) return "Time unavailable";
  const delta=Math.floor(now-Number(timestamp)), seconds=Math.abs(delta);
  let text;
  if(seconds<60) text=`${seconds} sec`;
  else if(seconds<3600) text=`${Math.floor(seconds/60)} min${seconds%60>=10?` ${seconds%60} sec`:""}`;
  else if(seconds<86400) text=`${Math.floor(seconds/3600)} hr ${Math.floor(seconds%3600/60)} min`;
  else text=`${Math.floor(seconds/86400)} ${seconds>=172800?"days":"day"} ${Math.floor(seconds%86400/3600)} hr`;
  return delta<0 ? `In ${text}` : `${text} ago`;
}

export function layoutTreemap(transactions, budget=0, totalPending=0) {
  const items=transactions.slice(0,500).filter(tx=>Number.isFinite(Number(tx.vsize_bytes))&&Number(tx.vsize_bytes)>0)
    .map(tx=>({tx,weight:Number(tx.vsize_bytes)})).sort((a,b)=>b.weight-a.weight||a.tx.txid.localeCompare(b.tx.txid));
  const shown=items.reduce((sum,item)=>sum+item.weight,0),pending=Math.max(shown,Number(totalPending)||0);
  if(pending>shown)items.push({tx:{txid:"other",kind:"other"},weight:pending-shown});
  if(Number(budget)>pending)items.push({tx:{txid:"capacity",kind:"capacity"},weight:Number(budget)-pending});
  items.sort((a,b)=>b.weight-a.weight);
  const rectangles=[];
  function split(group,x,y,w,h,total) {
    if(!group.length)return;
    if(group.length===1){rectangles.push({...group[0],x,y,w,h});return;}
    let sum=0,cut=0;
    while(cut<group.length-1 && sum<total/2){sum+=group[cut++].weight;}
    const fraction=sum/total;
    if(w>=h){split(group.slice(0,cut),x,y,w*fraction,h,sum);split(group.slice(cut),x+w*fraction,y,w*(1-fraction),h,total-sum);}
    else {split(group.slice(0,cut),x,y,w,h*fraction,sum);split(group.slice(cut),x,y+h*fraction,w,h*(1-fraction),total-sum);}
  }
  split(items,0,0,100,100,items.reduce((sum,item)=>sum+item.weight,0));
  return rectangles;
}
