"""The ordinary site preview must include the wallet API, on any local port."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
class PreviewTests(unittest.TestCase):
    def test_cache_flags(self):
        from runweb import _build_parser
        parser=_build_parser()
        self.assertTrue(parser.parse_args([]).no_cache)
        self.assertTrue(parser.parse_args(['--no-cache']).no_cache)
        self.assertFalse(parser.parse_args(['--cache']).no_cache)
    def test_runweb_includes_wallet_gateway(self):
        process=subprocess.Popen([sys.executable,'-u','runweb.py','--port','0','--no-open'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            for _ in range(5):
                line=process.stdout.readline()
                if '[runweb] URL:' in line:
                    origin=line.split('URL:',1)[1].strip().rstrip('/');break
            else:
                process.terminate()
                _,error=process.communicate(timeout=5)
                self.fail('Preview did not announce a URL: '+error[-2000:])
            with urlopen(origin+'/webwallet/',timeout=5) as response:
                self.assertIn('frame-ancestors',response.headers['Content-Security-Policy'])
                self.assertIn(b'Web Wallet',response.read())
            try:urlopen(origin+'/wallet-api/testnet/v1/tip',timeout=5)
            except HTTPError as response:
                self.assertEqual(response.code,503)
                self.assertEqual(json.loads(response.read())['error']['code'],'testnet_offline')
            else:self.fail('Retired testnet must not return mainnet data')
            with urlopen(origin+'/',timeout=5) as response:self.assertEqual(response.status,200)
        finally:
            process.terminate();process.communicate(timeout=5)

if __name__=='__main__':unittest.main()
