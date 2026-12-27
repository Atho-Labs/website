"""Capture privacy-safe guide visuals in a fresh, unauthenticated browser.

The registration image is the empty public provider form. Other provider/status
images are explicitly labeled illustrations, not authenticated account captures.
The native Atho settings capture is supplied separately from an isolated offline
demo; this script never connects to an operator wallet or reads a VPN profile.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/media/node-guide'
STYLE = '''
*{box-sizing:border-box}body{margin:0;background:#eef2f7;font:17px/1.6 Arial,sans-serif;color:#1e2a3c}
.capture{width:1100px;padding:32px 40px;background:#f2f5fa}.top{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #d7dfeb;padding-bottom:20px;margin-bottom:24px}.brand{font-size:25px;font-weight:700;color:#215bb4}.tag{font-size:14px;color:#79571e;border:1px solid #e4ca8d;background:#fff8e6;padding:5px 10px;border-radius:5px}.card{background:white;border:1px solid #d4dfed;border-radius:10px;padding:30px;box-shadow:0 10px 24px #263b5a09}h1{font-size:29px;line-height:1.3;margin:0 0 12px}p{margin:0 0 20px;color:#506079}.eyebrow{font-size:14px;text-transform:uppercase;letter-spacing:1px;color:#597394;margin-bottom:8px}.field{margin:17px 0}.label{font-weight:600;font-size:16px;margin-bottom:7px}.input{padding:10px 14px;background:#fff;border:1px solid #aabbd2;border-radius:5px;min-height:46px}.hint{font-size:14px;color:#62738c;margin-top:5px}.row{display:grid;grid-template-columns:1fr 1fr;gap:24px}.button{display:inline-block;background:#1766cb;color:white;font-weight:600;padding:10px 24px;border-radius:6px;margin-top:8px}.note{border-left:3px solid #4797eb;background:#edf5ff;padding:12px 16px;font-size:15px;margin-top:20px}.foot{font-size:14px;color:#65748a;margin-top:18px}.success{color:#146344;background:#edf9f0;border:1px solid #a8d8b8;padding:5px 14px;border-radius:30px;font-size:16px;display:inline-block}.profile{display:flex;gap:20px;align-items:center;border:1px solid #d7e1ee;border-radius:10px;padding:22px;margin:20px 0}.vpn-icon{width:58px;height:58px;border-radius:50%;background:#e7f2ff;color:#1868bd;display:grid;place-items:center;font-size:28px;font-weight:bold}.profile strong{display:block;font-size:22px}.profile .success{margin-left:auto}.map{display:flex;gap:20px;align-items:center;margin-top:22px}.map>div{flex:1;padding:18px;border:1px solid #bdd3ed;border-radius:8px;background:#f5f9ff}.map strong{display:block;font-size:19px;overflow-wrap:anywhere}.map span{font-size:14px;color:#59708d}.connection{background:#deebfb;width:2px;height:46px}.sample-status{background:#081320;color:#d9e9ff}.sample-status .brand{color:#80bcff}.sample-status .card{background:#0d1e31;border-color:#35516f}.sample-status p,.sample-status .foot{color:#adbed3}.status-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:24px 0}.status-grid>div{padding:22px;border:1px solid #3b5776;border-radius:8px;background:#0b192a}.status-grid strong{display:block;font-size:29px;color:#d6ebff}.status-grid span{font-size:15px;color:#b5cce6}.checks{display:grid;gap:10px;color:#b9dfca}.checks div::before{content:'✓';margin-right:12px;color:#7ccba3}
'''

SCENES = {
    'portmap-configuration.png': (700, '''
      <div class="top"><span class="brand">Portmap.io · configuration</span><span class="tag">Illustrated example</span></div>
      <div class="card"><div class="eyebrow">Configurations</div><h1>Create new configuration</h1><p>A recognizable name for your Atho tunnel.</p>
      <div class="field"><div class="label">Name</div><div class="input">atho-node</div></div>
      <div class="row"><div class="field"><div class="label">Type</div><div class="input">OpenVPN</div></div><div class="field"><div class="label">Protocol (VPN transport)</div><div class="input">TCP</div></div></div>
      <span class="button">Generate</span><div class="note">Download your personal .ovpn file afterward. Keep its contents private.</div></div>
      <div class="foot">Example layout. Provider labels may change. No configuration file or keys are shown.</div>'''),
    'vpn-connected.png': (570, '''
      <div class="top"><span class="brand">Your VPN client · connection</span><span class="tag">Illustrated example</span></div>
      <div class="card"><div class="eyebrow">Import a profile from a file</div><h1>Keep the Atho tunnel connected.</h1><p>Import the .ovpn file you downloaded from your own provider account.</p>
      <div class="profile"><div class="vpn-icon">V</div><div><strong>atho-node</strong><span>Personal OpenVPN profile</span></div><span class="success">Connected</span></div>
      <div class="note">Connected is the first check—not proof of an incoming Atho peer.</div></div>
      <div class="foot">Illustration only. Windows, macOS and Linux clients have different layouts.</div>'''),
    'portmap-rule.png': (830, '''
      <div class="top"><span class="brand">Portmap.io · mapping rules</span><span class="tag">Illustrated example</span></div>
      <div class="card"><div class="eyebrow">New mapping rule</div><h1>One TCP rule. Two different ports.</h1>
      <div class="row"><div class="field"><div class="label">Configuration</div><div class="input">atho-node</div></div><div class="field"><div class="label">Protocol</div><div class="input">TCP</div></div></div>
      <div class="row"><div class="field"><div class="label">Port on Portmap</div><div class="input">Assigned by the provider</div><div class="hint">Use your assigned external port.</div></div><div class="field"><div class="label">Port on your PC</div><div class="input">56000</div><div class="hint">Atho mainnet P2P listener.</div></div></div>
      <div class="field"><div class="label">Allowed IPs</div><div class="input">Leave unrestricted for public peers</div></div>
      <div class="map"><div><span>Fictional public endpoint</span><strong>node.example.invalid:34567</strong></div><span>to</span><div><span>Your computer</span><strong>TCP 56000</strong></div></div></div>
      <div class="foot">Fictional example, not a working address. Copy the exact hostname and port from your saved rule.</div>'''),
    'verification-example.png': (570, '''
      <div class="top"><span class="brand">Atho · incoming connection checks</span><span class="tag">Illustrated example · not live</span></div>
      <div class="card"><div class="eyebrow">After an external peer test</div><h1>Check the peer—not just the tunnel.</h1>
      <div class="status-grid"><div><strong>Connected</strong><span>VPN tunnel</span></div><div><strong>Synced</strong><span>Mainnet node</span></div><div><strong>2 inbound</strong><span>Example peer count</span></div></div>
      <div class="checks"><div>A real Atho peer completes its handshake.</div><div>Your node stays synced and follows new blocks.</div><div>Wallet controls stay private.</div></div></div>
      <div class="foot">Example only. Portmap may present inbound peers using a private VPN source address.</div>'''),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        try:
            # A brand-new context: no operator cookies, account or browser profile.
            page = browser.new_page(viewport={'width': 1180, 'height': 1000}, device_scale_factor=1)
            page.goto('https://portmap.io/register', wait_until='load')
            form = page.locator('form[action="https://portmap.io/register"]')
            form.wait_for()
            assert form.locator('input:not([type=hidden])').evaluate_all(
                '(ns)=>ns.every(n=>n.type==="checkbox" || !n.value)')
            # Capture the real, empty form alone, not browser chrome or a desktop.
            form.screenshot(path=str(OUT / 'portmap-register.png'), animations='disabled')
            page.close()
            for filename, (height, body) in SCENES.items():
                page = browser.new_page(viewport={'width': 1100, 'height': height}, device_scale_factor=1)
                status = ' sample-status' if filename == 'verification-example.png' else ''
                page.set_content('<!doctype html><html><head><meta charset="utf-8"><style>' + STYLE
                    + f'</style></head><body><div class="capture{status}" style="height:{height}px">'
                    + body + '</div></body></html>')
                assert page.locator('.capture').evaluate('(e)=>e.scrollHeight<=e.clientHeight'), filename
                page.locator('.capture').screenshot(path=str(OUT / filename), animations='disabled')
                page.close()
                print('Captured labeled illustration:', filename)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
