"""Non-spending live checks for the deployed wallet gateway."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
BASE='https://74-208-219-116.sslip.io/wallet-api'
def request(path, method='GET', origin='https://atho.io', body=None):
    req=Request(BASE+path,data=body,method=method,headers={'Origin':origin,'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=30) as response:return response.status,response.headers,response.read()
    except HTTPError as response:return response.code,response.headers,response.read()
status,headers,raw=request('/testnet/v1/capabilities')
assert status==200 and headers.get('Access-Control-Allow-Origin')=='https://atho.io'
data=json.loads(raw);assert data['network_id']=='atho-testnet' and data['data']['transaction_broadcast'] is True
assert data['data']['mining_submit'] is False
assert request('/mainnet/v1/tip')[0]==503
assert request('/testnet/v1/tx/broadcast','POST','https://evil.example',b'{}')[0]==403
assert request('/testnet/v1/tx/broadcast','POST',body=b'{}')[0]==400
assert request('/testnet/v1/admin/shutdown','POST',body=b'{}')[0]==405
status,_,raw=request('/testnet/v1/tx/test-accept','POST',body=b'{"raw_tx_hex":"00"}')
assert status in (400,409,502), (status,raw)
assert json.loads(raw)['success'] is False
print('PASS: HTTPS/CORS, testnet identity, broadcast capability, unavailable mainnet, forbidden origin/admin, malformed broadcast and invalid transaction preflight. No transaction broadcast.')
