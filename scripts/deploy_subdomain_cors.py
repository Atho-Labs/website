#!/usr/bin/env python3
"""Gracefully add exact app origins at Caddy; no node/gateway restarts.

Backs up and validates each configuration before an atomic replacement and
Caddy admin reload. Existing service PIDs must stay unchanged. Uses existing
SSH identities; never reads or copies their contents. Run --apply to deploy.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
HOSTS=[
 ('74.208.219.116','root',Path.home()/'.ssh/atho_vps_ed25519'),
 ('74.208.148.79','root',Path.home()/'.ssh/atho_vps_ed25519'),
 ('18.226.219.140','ubuntu',Path.home()/'Downloads/LightsailDefaultKey-us-east-2.pem'),
 ('18.226.188.182','ubuntu',Path.home()/'Downloads/LightsailDefaultKey-us-east-2 (1).pem'),
]

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--apply',action='store_true')
 parser.add_argument('--host',choices=[h[0] for h in HOSTS])
 args=parser.parse_args()
 template=(ROOT/'server/Caddyfile').read_text()
 additions=template.split('    encode gzip\n',1)[1].split('    header {',1)[0]
 remote='''import json,os,shutil,subprocess,time
from pathlib import Path
APPLY=APPLY_VALUE
ADDITIONS=ADDITIONS_VALUE
path=Path('/etc/caddy/Caddyfile')
old=path.read_text()
if 'atho_wallet_origin' in old:
 print('Exact subdomain origin bridge already installed');raise SystemExit(0)
assert old.count('    encode gzip\\n')==1
assert old.count('reverse_proxy 127.0.0.1:8091 {')==1
assert old.count('reverse_proxy 127.0.0.1:8090 {')==1
new=old.replace('    encode gzip\\n','    encode gzip\\n'+ADDITIONS)
new=new.replace('reverse_proxy 127.0.0.1:8091 {','reverse_proxy 127.0.0.1:8091 {\\n            header_up Origin {atho_wallet_origin}')
new=new.replace('reverse_proxy 127.0.0.1:8090 {','reverse_proxy 127.0.0.1:8090 {\\n            header_up Origin {atho_explorer_origin}')
services=['caddy','atho-mainnet-node','atho-explorer-gateway','atho-web-wallet-gateway']
def pids():
 return {s:subprocess.check_output(['systemctl','show','-p','MainPID','--value',s],text=True).strip() for s in services}
before=pids();assert all(p!='0' for p in before.values())
staged=path.with_name('Caddyfile.subdomains-staged')
staged.write_text(new);staged.chmod(0o600)
try:
 result=subprocess.run(['caddy','validate','--config',str(staged),'--adapter','caddyfile'],capture_output=True,text=True)
 if result.returncode:raise RuntimeError(result.stderr)
 if not APPLY:
  print('VALIDATED: exact CORS origins; no changes applied');raise SystemExit(0)
 backup=Path('/var/backups')/time.strftime('atho-app-subdomains-%Y%m%d-%H%M%S',time.gmtime())
 backup.mkdir(mode=0o700)
 shutil.copy2(path,backup/'Caddyfile')
 assert path.read_text()==old,'Configuration changed during validation'
 os.replace(staged,path)
 result=subprocess.run(['caddy','reload','--config',str(path),'--adapter','caddyfile'],capture_output=True,text=True)
 if result.returncode:
  shutil.copy2(backup/'Caddyfile',path)
  subprocess.run(['caddy','reload','--config',str(path),'--adapter','caddyfile'],check=True,capture_output=True)
  raise RuntimeError('Reload failed and previous configuration restored: '+result.stderr)
 assert pids()==before,'Unexpected service process change'
 print(json.dumps({'result':'graceful reload; all service PIDs unchanged','backup':str(backup)}))
finally:
 if staged.exists():staged.unlink()
'''.replace('APPLY_VALUE',repr(args.apply)).replace('ADDITIONS_VALUE',repr(additions))
 for host,user,key in HOSTS:
  if args.host and args.host!=host:continue
  ssh=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','-i',str(key),user+'@'+host]
  command='python3 -' if user=='root' else 'sudo -n python3 -'
  print(host,flush=True)
  subprocess.run([*ssh,command],input=remote,text=True,check=True,timeout=60)

if __name__=='__main__':main()
