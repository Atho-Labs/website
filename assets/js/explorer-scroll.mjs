// Per-history-entry viewport state only. No wallet, peer or account data is stored.
const field='athoExplorerViewport';
let pending=history.state?.[field]||null,timer=0;
history.scrollRestoration='manual';
export function captureViewport(){
  const panel=document.querySelector('.ex-node-panel'),rect=panel?.getBoundingClientRect();
  return {y:scrollY,mapOffset:rect&&rect.top<innerHeight&&rect.bottom>0?rect.top:null};
}
export function restoreViewport(position){
  if(!position)return;
  const panel=document.querySelector('.ex-node-panel');
  const y=Number.isFinite(position.mapOffset)&&panel?scrollY+panel.getBoundingClientRect().top-position.mapOffset:position.y;
  if(Number.isFinite(y))window.scrollTo({top:Math.max(0,y),behavior:'instant'});
}
export function saveViewport(){
  if(pending||document.querySelector('.ex-node-dialog[open]'))return;
  const position=captureViewport(),old=history.state?.[field];
  if(old?.y===position.y&&old?.mapOffset===position.mapOffset)return;
  // History writes are rate-limited in browsers. Keep scrolling lightweight;
  // navigation/pagehide still take an exact final snapshot.
  try{history.replaceState({...history.state,[field]:position},'');}catch{}
}
export function restoreLoadedViewport(){
  if(!pending)return;
  const position=pending;pending=null;
  restoreViewport(position);saveViewport();
}
export function beginViewportNavigation(){saveViewport();pending=null;}
export function restoreHistoryViewport(){pending=history.state?.[field]||{y:0,mapOffset:null};}
// Never fight a person who scrolls while a slow response is still loading.
for(const type of ['wheel','touchstart','pointerdown','keydown'])addEventListener(type,()=>{pending=null;},{passive:true});
addEventListener('scroll',()=>{if(!timer){saveViewport();timer=setTimeout(()=>{timer=0;saveViewport();},1000);}},{passive:true});
addEventListener('pagehide',saveViewport);
