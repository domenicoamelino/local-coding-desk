"""Dedicated Linux host only. Never replace the shared SMARTINI resource policy in-place."""
import json, os, shutil, subprocess as sp, sys, time, urllib.request as http
from pathlib import Path
BASE=Path(__file__).resolve().parents[2]
STATE=BASE/'control-state'
def run(*a):return sp.check_output(a,text=True,timeout=10).strip()
def fetch(p,path='/'):
 with http.urlopen(f'http://127.0.0.1:{p}'+path,timeout=4) as r:return json.load(r)
def snapshot():
 if (STATE/'host-profile').read_text().strip()!='dedicated':raise RuntimeError('Missing dedicated host profile')
 disk=shutil.disk_usage(BASE)
 mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))//1024
 services={s:run('systemctl','is-active',s) for s in ['ollama','docker','tailscaled']}
 ports=sorted(json.loads(run('tailscale','serve','status','--json')).get('TCP',{}))
 return dict(time=int(time.time()),mode='dedicated',allowed=not (STATE/'maintenance').exists(),reserve=12288,free=mem,disk_free=disk.free//1048576,disk_floor=8192,used=100*disk.used/disk.total,services=services,containers=run('docker','ps','--format','{{.Names}}').splitlines(),ports=ports,models=[m['name'] for m in fetch(11434,'/api/ps')['models']],cpu=os.cpu_count(),load=os.getloadavg()[0])
def reasons(s,ram=0,disk=0):
 errors=[]
 if s['mode']!='dedicated' or not s['allowed']:errors.append('maintenance')
 if s['free']<s['reserve']+ram:errors.append('memory reserve')
 if s['disk_free']<s['disk_floor']+disk or s['used']>=85:errors.append('storage')
 if s['load']>=s['cpu']*.85:errors.append('CPU busy')
 if any(s['services'].get(k)!='active' for k in ['docker','tailscaled','ollama']):errors.append('protected service')
 if not {'8444','8445','8446'}<=set(s['ports']):errors.append('private routes')
 return errors
def admit(ram=0,disk=0):
 h=snapshot();issues=reasons(h,ram,disk)
 if issues:raise RuntimeError(', '.join(issues))
 return h
if __name__=='__main__':print(json.dumps(admit(4096,4096),indent=2))
