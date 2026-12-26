"""Non-spending live checks for the deployed wallet gateway."""
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
config=(Path(__file__).resolve().parents[1]/'assets/js/mainnet-network.mjs').read_text()
GENESIS=re.search(r'MAINNET_GENESIS\s*=\s*[\'"]([0-9a-f]{96})',config).group(1)
ORIGINS=re.findall(r'https://[0-9-]+\.sslip\.io',config)
BASE=''
def request(path, method='GET', origin='https://atho.io', body=None):
    req=Request(BASE+path,data=body,method=method,headers={'Origin':origin,'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=30) as response:return response.status,response.headers,response.read()
    except HTTPError as response:return response.code,response.headers,response.read()
assert len(ORIGINS)==4
for origin in ORIGINS:
    BASE=origin+'/wallet-api'
    status,headers,raw=request('/mainnet/v1/capabilities')
    assert status==200 and headers.get('Access-Control-Allow-Origin')=='https://atho.io'
    data=json.loads(raw)
    assert data['network_id']=='atho-mainnet' and data['genesis_hash']==GENESIS
    assert data['data']['transaction_broadcast'] is True and data['data']['mining_submit'] is False
    assert request('/testnet/v1/tip')[0]==503
    assert request('/mainnet/v1/tx/broadcast','POST','https://evil.example',b'{}')[0]==403
    assert request('/mainnet/v1/tx/broadcast','POST',body=b'{}')[0]==400
    assert request('/mainnet/v1/admin/shutdown','POST',body=b'{}')[0]==405
    status,_,raw=request('/mainnet/v1/tx/test-accept','POST',body=b'{"raw_tx_hex":"00"}')
    assert status in (400,409,502), (origin,status)
    assert json.loads(raw)['success'] is False
    print('PASS:',origin,'HTTPS, CORS, mainnet identity, relay capability, offline testnet and rejected invalid/admin requests',flush=True)
print('No valid transaction was submitted or broadcast.')
