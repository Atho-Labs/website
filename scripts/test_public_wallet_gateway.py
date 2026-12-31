"""Exercise the production handler without sending transactions or using secrets."""
import http.client
from pathlib import Path
import sys
import threading
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server.web_wallet_gateway import PublicHandler, Server

class GatewayTests(unittest.TestCase):
    def test_public_boundary(self):
        server=Server(('127.0.0.1',0),PublicHandler,{'testnet':[], 'mainnet':[]})
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def request(method,path,headers=None):
            connection=http.client.HTTPConnection('127.0.0.1',server.server_port)
            connection.request(method,path,headers=headers or {})
            response=connection.getresponse();result=(response.status,dict(response.getheaders()),response.read());connection.close();return result
        try:
            status,headers,_=request('OPTIONS','/wallet-api/testnet/v1/wallet/sync',{'Origin':'https://atho.io','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
            self.assertEqual(status,204);self.assertEqual(headers['Access-Control-Allow-Origin'],'https://atho.io')
            status,headers,_=request('OPTIONS','/wallet-api/mainnet/v1/wallet/sync',{'Origin':'https://webwallet.atho.io','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
            self.assertEqual(status,204);self.assertEqual(headers['Access-Control-Allow-Origin'],'https://webwallet.atho.io')
            for origin in ('https://webwallet.atho.io.evil.example','https://explorer.atho.io','http://webwallet.atho.io'):
                self.assertEqual(request('OPTIONS','/wallet-api/mainnet/v1/wallet/sync',{'Origin':origin,'Access-Control-Request-Method':'POST'})[0],403)
            self.assertEqual(request('POST','/wallet-api/testnet/v1/tx/broadcast',{'Origin':'https://evil.example'})[0],403)
            self.assertEqual(request('GET','/server/web_wallet_gateway.py')[0],404)
            self.assertEqual(request('GET','/wallet-api/mainnet/v1/tip')[0],503)
            self.assertEqual(request('GET','/wallet-api/testnet/v1/tip',{'Host':'evil.example'})[0],403)
        finally:
            server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main()
