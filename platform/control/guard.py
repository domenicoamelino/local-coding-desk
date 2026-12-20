import os,sys,subprocess as sp,shutil,json,time,urllib.request as http
from pathlib import Path
BASE=Path(__file__).resolve().parents[2]
STATE=BASE/'control-state'
worker=Path.home()/'ai-platform/transcription/meeting-worker-2.3'
sys.path.insert(0,str(worker))
import operating_policy as policy,resource_monitor as resource
archive=Path.home()/'ai-platform/meetings'
def run(*a):return sp.check_output(a,text=True,timeout=10).strip()
def fetch(p,path='/'):
 with http.urlopen(f'http://127.0.0.1:{p}'+path,timeout=3) as r:return json.load(r)
def snapshot():
 d=policy.decision(archive)
 c=policy.settings(archive)
 disk=shutil.disk_usage(BASE)
 h=fetch(8765,'/health')
 units=['smartinis-ram-gateway','minisforum-meetings','ollama','docker','tailscaled']
 services={s:run('systemctl','is-active',s) for s in units}
 for s in ['meeting-monitor','meeting-ingestion.timer']:
  services[s]=run('systemctl','--user','is-active',s)
 containers=json.loads(run('docker','inspect','--format','{{json .State.Status}}','open-webui'))
 running=run('docker','ps','--format','{{.Names}}').splitlines()
 checks={str(p):run('curl','-s','-o','/dev/null','-m','3','-w','%{http_code}',f'http://127.0.0.1:{p}/') for p in (8088,8788,8888,11435)}
 serve=json.loads(run('tailscale','serve','status','--json'))
 return dict(time=int(time.time()),mode=d.effective_mode,allowed=d.allows('coding'),reserve=max(12288,c.get('min_available_mib',0)),free=resource.current_memory_headroom()//1048576,disk_free=disk.free//1048576,disk_floor=c.get('min_free_disk_mib',0),used=round(100*disk.used/disk.total,2),worker=h['ok'] and h['worker_alive'],services=services,containers=running,webui=containers,checks=checks,ports=sorted(serve['TCP']),models=[m['name'] for m in fetch(11435,'/api/ps')['models']],ingestion=run('systemctl','--user','show','meeting-ingestion.service','-p','ActiveState','--value'),cpu=os.cpu_count(),load=round(os.getloadavg()[0],2))
def reasons(s,ram=0,disk=0):
 errors=[]
 if s['mode'] not in ['normal','coding'] or not s['allowed']:errors.append('SMARTINI policy')
 if not s['worker'] or s['ingestion'] not in ['inactive','failed']:errors.append('worker or ingestion')
 if s['free']<s['reserve']+ram:errors.append('memory reserve')
 if s['disk_free']<s['disk_floor']+disk or s['used']>=85:errors.append('storage')
 if s['load']>=s['cpu']*.85:errors.append('CPU busy')
 if any(v!='active' for v in s['services'].values()) or not {'open-webui','smartinis-research-search','minisforum-meeting-proxy'}<=set(s['containers']):errors.append('protected service')
 if s['checks']!={'8088':'200','8788':'303','8888':'200','11435':'200'}:errors.append('service health')
 if not {'443','8443','8444'}<=set(s['ports']):errors.append('private routes')
 return errors
def admit(ram=0,disk=0):
 s=snapshot();e=reasons(s,ram,disk)
 if e:raise RuntimeError(', '.join(e))
 return s
if __name__=='__main__':
 s=admit(4096,8192);print(json.dumps(s,indent=2))
 for k,v in [('free',0),('used',90),('mode','protection'),('mode','nightly'),('mode','audio'),('allowed',False),('worker',False),('containers',[]),('ports',[]),('ingestion','active'),('load',100)]:
  assert reasons(dict(s,**{k:v})),k
 print('11 simulated denials passed')
