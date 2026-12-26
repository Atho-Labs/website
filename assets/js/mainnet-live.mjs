import {MAINNET_GENESIS, MAINNET_API_ORIGINS} from './mainnet-network.mjs';

const label = document.querySelector('[data-live-height]');
let preferred = 0, busy = false, updated = 0;
export function validatedHeight(envelope) {
  const height = envelope?.data?.height;
  if (!envelope?.success || envelope.network_id !== 'atho-mainnet' || envelope.genesis_hash !== MAINNET_GENESIS || !Number.isSafeInteger(height) || height < 0) throw new Error('Invalid mainnet status');
  return height;
}
async function refresh() {
  if (!label || busy || document.hidden) return;
  busy = true;
  try {
    for (let n = 0; n < MAINNET_API_ORIGINS.length; n++) {
      const index = (preferred + n) % MAINNET_API_ORIGINS.length;
      const controller = new AbortController(), timer = setTimeout(()=>controller.abort(), 4000);
      try {
        const response = await fetch(`${MAINNET_API_ORIGINS[index]}/api/v1/status`, {signal:controller.signal, credentials:'omit', redirect:'error', referrerPolicy:'no-referrer', cache:'no-store', headers:{Accept:'application/json'}});
        if (!response.ok) throw new Error('Unavailable');
        const text = await response.text();
        if (text.length > 65536) throw new Error('Oversized status');
        const height = validatedHeight(JSON.parse(text));
        label.textContent = `· #${height.toLocaleString('en-US')}`;
        label.title = 'Latest reported mainnet block · updated automatically';
        label.parentElement.classList.remove('is-delayed');
        preferred = index; updated = Date.now();
        return;
      } catch { /* Try another pinned mainnet gateway; never substitute testnet. */ }
      finally { clearTimeout(timer); }
    }
    label.textContent = updated ? `${label.textContent.replace(' · delayed','')} · delayed` : '· Status unavailable';
    label.parentElement.classList.add('is-delayed');
    label.title = 'Live status unavailable. Open the Explorer to check the network.';
  } finally { busy = false; }
}
if (label) {
  refresh();
  let timer = setInterval(refresh, 30000);
  document.addEventListener('visibilitychange', refresh);
  window.addEventListener('online', refresh);
  window.addEventListener('pagehide',()=>clearInterval(timer));
  window.addEventListener('pageshow',event=>{if(event.persisted){clearInterval(timer);timer=setInterval(refresh,30000);refresh();}});
}
