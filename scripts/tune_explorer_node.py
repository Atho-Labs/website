#!/usr/bin/env python3
"""Apply the native Lightweight limits to the dedicated validating explorer node.

Retains archive history, chain data, authentication and full consensus validation.
Requires the operator's existing SSH identity; never handles passwords or keys.
Only the non-mining explorer host is allowed. One node restart is required.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--identity',required=True,type=Path)
    args=parser.parse_args()
    ssh=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8','-i',str(args.identity),'root@74.208.219.116']
    files={name:(ROOT/'server'/name).read_bytes() for name in ('explorer-lightweight.env','30-explorer-lightweight.conf')}
    # Only fixed public configuration bytes are embedded; no existing env is printed.
    program='''import hashlib,json,os,shutil,subprocess,time,urllib.request
from pathlib import Path
assert Path('/etc/atho-mainnet/role').read_text().strip()=='explorer'
assert subprocess.run(['systemctl','is-active','--quiet','atho-mainnet-miner']).returncode!=0
backup=Path('/var/backups')/time.strftime('atho-explorer-lightweight-%Y%m%d-%H%M%S',time.gmtime())
backup.mkdir(mode=0o700)
FILES=PLACEHOLDER
for name,(raw,digest) in FILES.items():
 assert hashlib.sha256(raw).hexdigest()==digest
 target=Path('/etc/atho-mainnet/explorer-lightweight.env') if name.endswith('.env') else Path('/etc/systemd/system/atho-mainnet-node.service.d/30-explorer-lightweight.conf')
 target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():shutil.copy2(target,backup/name)
 staged=target.with_suffix(target.suffix+'.new')
 staged.write_bytes(raw);staged.chmod(0o644);os.replace(staged,target)
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','restart','atho-mainnet-node'],check=True,timeout=150)
for attempt in range(30):
 try:
  with urllib.request.urlopen('http://127.0.0.1:8080/api/v1/status',timeout=3) as response:status=json.load(response)
  assert status['success'] and status['network_id']=='atho-mainnet'
  if status['data']['safe_to_serve']:break
 except Exception:pass
 time.sleep(1)
else:raise RuntimeError('Node has not returned to serving; inspect service, backup: '+str(backup))
assert subprocess.run(['systemctl','is-active','--quiet','atho-mainnet-miner']).returncode!=0
print(json.dumps({'result':'Lightweight full-validation archive node active','height':status['data']['height'],'backup':str(backup)}))
'''
    program=program.replace('PLACEHOLDER',repr({name:(raw,hashlib.sha256(raw).hexdigest()) for name,raw in files.items()}))
    subprocess.run([*ssh,'python3 -'],input=program,text=True,check=True,timeout=210)


if __name__=='__main__':main()
