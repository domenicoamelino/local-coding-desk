"""Owner preferences, immutable history and resource discovery."""
from pathlib import Path
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import time
import engine as e
import engine_gateway as gateway
import web_account as account
import workspace as ws
import brief_budget as bb

SWITCHES=('cloud','build','images','create','modify','delete','sync','fallback','node','python','playwright','docker','git')
HOME=account.HOME
STORE=HOME/'preferences'


def base():
    return e.foundation.load(HOME/'folder-profile.json')


def defaults():
    cfg=base()
    return dict(expertBudget=bb.DEFAULT,name=cfg['site'],expert=account.MODELS[0],developer=cfg['developer']['model'],
        effort='medium',output=cfg['developer']['output'],reserve=cfg['resources']['min_available_mib'],
        corrections=cfg['expert']['max_reviews'],retention=0,roles={'expert':'','developer':''},
        switches={k:True for k in SWITCHES})


def get():
    p=STORE/'current.json'
    return {'expertBudget':bb.DEFAULT,**e.read(p)} if p.exists() else defaults()


def require(*keys):
    active=get()['switches']
    for k in keys:
        if not active[k]:raise ValueError(k+' disabled in Settings')


def models():
    cfg=base()
    conn=http.client.HTTPConnection('127.0.0.1',gateway.endpoint(cfg),timeout=4)
    try:
        conn.request('GET','/api/tags')
        res=conn.getresponse()
        if res.status!=200:raise ValueError('Gateway unavailable')
        names=[m['name'] for m in json.loads(res.read())['models']]
    finally:conn.close()
    approved={cfg['developer']['model']:cfg['developer']['context']}
    if (HOME/'models.json').is_file():approved.update(e.read(HOME/'models.json'))
    return {n:approved.get(n) for n in names}


def validate(v):
    d=defaults()
    if set(v)!=set(d) or set(v['switches'])!=set(SWITCHES) or any(type(x)!=bool for x in v['switches'].values()):
        raise ValueError('Invalid permissions')
    if not re.fullmatch(r'[\w .-]{1,60}',v['name']):raise ValueError('Invalid name')
    if v['expert'] not in account.MODELS or v['effort'] not in ('low','medium','high'):raise ValueError('Unknown model or effort')
    if set(v['roles'])!={'expert','developer'} or any(not isinstance(x,str) or len(x)>900 or re.search(r'(?i)sk-[\w-]{15,}|bearer\s|-----BEGIN|password\s*[:=]',x) for x in v['roles'].values()):
        raise ValueError('Keep role guidance under 900 characters without credentials')
    for k,lo,hi in [('expertBudget',1024,32768),('reserve',d['reserve'],1048576),('corrections',1,3),('output',512,d['output']),('retention',0,365)]:
        if type(v[k])!=int or not lo<=v[k]<=hi:raise ValueError('Out of range: '+k)
    if v['developer']!=get()['developer'] and not models().get(v['developer']):
        raise ValueError('Select a verified model profile')


def save(b):
    STORE.mkdir(exist_ok=True,mode=0o700)
    current=get()
    if e.fingerprint(current)!=b['version']:raise ValueError('Settings changed. Reload first.')
    if b.get('restore')=='default':v=defaults()
    elif b.get('restore'):
        if not e.JOB.fullmatch(b['restore']):raise ValueError('Invalid history entry')
        v={'expertBudget':bb.DEFAULT,**e.read(STORE/(b['restore']+'.json'))}
    else:v=b['value']
    validate(v)
    if v['retention']!=current['retention'] and v['retention'] and b.get('confirm') is not True:
        raise ValueError('Confirm retention policy')
    ws.sf.save(STORE/(secrets.token_hex(6)+'.json'),current)
    ws.sf.save(STORE/'current.json',v)
    return {}


def configure(cfg,v,selected=None):
    if selected and selected!=v['developer']:
        v=dict(v,developer=selected)
    elif not (STORE/'current.json').exists():return
    if cfg['developer']['endpoint']!=base()['developer']['endpoint']:raise ValueError('Different server profile')
    context=models().get(v['developer'])
    if not context:raise ValueError('Configured developer unavailable')
    cfg['developer'].update(model=v['developer'],context=context,output=v['output'])
    cfg['resources']['min_available_mib']=max(cfg['resources']['min_available_mib'],v['reserve'])
    cfg['expert'].update(reasoning=v['effort'],max_reviews=v['corrections'])
    e.foundation.validate(cfg)


def settings():
    v=get()
    cfg=base()
    history=sorted((f for f in STORE.glob('*.json') if f.name!='current.json'),key=lambda f:-f.stat().st_mtime)
    return dict(value=v,version=e.fingerprint(v),minimum=defaults()['reserve'],endpoint=cfg['developer']['endpoint'],
        defaults={r:(e.foundation.ROOT/'agents'/r/'AGENTS.md').read_text(encoding='utf-8') for r in v['roles']},
        history=[dict(id=f.stem,time=f.stat().st_mtime) for f in history[:30]],policies=cfg['approvals'])


def health(light=False):
    cfg=base()
    data=dict(host=socket.gethostname(),cpu=os.cpu_count(),load=round(os.getloadavg()[0],2),
              available=gateway.available(),gpu=None,resident=[],models={},gateway=False)
    for path in Path('/sys/class/drm').glob('card*/device/gpu_busy_percent'):
        try:data['gpu']=int(path.read_text())
        except (ValueError,OSError):pass
    try:
        data['models']=models()
        data['resident']=[dict(name=m['name'],context=m.get('context_length')) for m in gateway.residents(cfg)]
        data['gateway']=True
    except Exception:pass
    if light:
        data['ram']=data['available']
        data['smartini']=all(__import__('subprocess').run(['systemctl','is-active','--quiet',u],timeout=3).returncode==0
                            for u in ('minisforum-meetings','smartinis-ram-gateway'))
        data['resident']=[m['name'] for m in data['resident']]
        data['context']=base()['developer']['context']
        return data
    try:
        data['image']=e.image()[:19]
        data['runtime']=e.command('docker','run','--rm','--pull=never','--network','none','--read-only',
            '--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=256m',
            e.IMAGE,'sh','-ec','node --version; python3 --version; git --version; opencode --version; node /opt/kit/node_modules/playwright/cli.js --version').decode().splitlines()
    except Exception:data['runtime']=[]
    data['services']={}
    for unit in ('ollama','minisforum-meetings','smartinis-ram-gateway'):
        try:data['services'][unit]=e.command('systemctl','is-active',unit).decode().strip()
        except Exception:data['services'][unit]='unavailable'
    return data


def retention():
    while True:
        time.sleep(3600)
        try:
            days=get()['retention']
            if days:
                import projects
                last={}
                for item in sorted(ws.records(),key=lambda x:x['created']):
                    last[projects.pid(item)]=item['sid']
                for i in ws.records():
                    if last.get(projects.pid(i))==i['sid']:continue
                    if i['status']=='synced' and time.time()-i['finished']>=days*86400:
                        ws.manage(i['device'],dict(op='clean',sid=i['sid'],confirm=i['sid']))
        except Exception:continue
