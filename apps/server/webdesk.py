"""Single-owner browser frontend. Only listen on SSH-forwarded loopback."""
import argparse
import http.server
import json
import os
from pathlib import Path
import secrets
import threading
import time
import engine as e
import web_account as account

HOME=account.HOME
HERE=Path(__file__).resolve().parent
PORT=18746
HOST=f'127.0.0.1:{PORT}'
import workspace as ws
import projects as pr
import desk_tail
import owner
import intervention
import lifecycle
import brief_budget as bb
import administration as admin
sessions={}
paired={}
guard=threading.Lock()
codes={}


def device_for(config,peer):
    if peer in config['addresses'] and config['device']:return config['device']
    path=HOME/'bindings'/ws.sf.digest(peer.encode())
    return e.read(path)['device'] if path.is_file() else ''


def pair_device(config,peer,body):
    with guard:
        expires,code,session=codes.get(peer,(0,'',''))
        if (time.time()>=expires or sessions.get(session,0)<=time.time() or
                not secrets.compare_digest(code,str(body.get('code',''))) or
                device_for(config,peer) or not re.fullmatch('[a-f0-9]{64}',body['secret'])):
            raise ValueError('Pairing refused')
        key=ws.sf.digest(body['secret'].encode())
        path=HOME/'devices'/key
        if path.exists():raise ValueError('Already registered')
        codes.pop(peer)
        ws.sf.save(path,{'paired':time.time()})
        ws.sf.save(HOME/'bindings'/ws.sf.digest(peer.encode()),dict(device=key))
        paired[session]=key
        return dict(paired=True)



def issue(device=''):
    if device:
        if not re.fullmatch('[a-f0-9]{64}',device):raise ValueError('Bad device')
        ws.sf.save(HOME/'devices'/device,{'paired':time.time()})
    token=secrets.token_urlsafe(32)
    e.save(HOME/'ticket.json',dict(device=device,hash=e.sha(token.encode()),until=time.time()+90))
    print(token)


def redeem(token):
    with guard:
        f=HOME/'ticket.json'
        if not f.exists():raise ValueError('Start a new SSH session')
        record=e.read(f)
        if time.time()>record['until'] or not secrets.compare_digest(record['hash'],e.sha(token.encode())):
            raise ValueError('Expired or invalid ticket')
        f.unlink()
        key=secrets.token_urlsafe(32)
        sessions[key]=time.time()+28800
        paired[key]=record.get('device','')
        return key


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass

    def send(self,value,code=200,kind='application/json',cookie=None):
        data=value if isinstance(value,bytes) else json.dumps(value).encode()
        self.send_response(code)
        if kind=='application/octet-stream':
            self.send_header('Content-Disposition','attachment; filename="DeskSetup.exe"')
        self.send_header('Content-Type',kind+('; charset=utf-8' if kind.startswith(('text/','application/json')) else ''))
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
        if cookie:self.send_header('Set-Cookie','lcd4='+cookie+'; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers()
        self.wfile.write(data)

    def valid(self):
        self.tail=getattr(self.server,'tail',None)
        if self.tail:
            self.peer=desk_tail.peer(self.headers,self.tail)
            return bool(self.peer) and (not self.tail['device'] or (HOME/'devices'/self.tail['device']).is_file())
        return self.headers.get_all('Host')==[HOST]

    def user(self):
        if self.tail:
            token=self.headers.get('X-Desk-Session','')
            k='tail:'+self.peer+':'+token
            return k if token and sessions.get(k,0)>time.time() else None
        from http.cookies import SimpleCookie
        item=SimpleCookie(self.headers.get('Cookie','')).get('lcd4')
        return item.value if item and sessions.get(item.value,0)>time.time() else None

    def unsupported(self):
        agent=self.headers.get('User-Agent','')
        return 'Windows NT' not in agent or bool(re.search('iPhone|iPad|Android|Mobile',agent,re.I))

    def viewing(self):
        return self.unsupported() or paired.get(self.user())=='view-only'

    def do_GET(self):
        if not self.valid():return self.send({},403)
        if self.path in ('/','/advice.js','/app.js','/projects.js','/traffic.js','/app.css','/preferences.js'):
            kind={'/':'text/html','/advice.js':'text/javascript','/app.js':'text/javascript','/projects.js':'text/javascript','/traffic.js':'text/javascript','/preferences.js':'text/javascript','/app.css':'text/css'}[self.path]
            return self.send((HERE/'web'/(self.path[1:] or 'index.html')).read_bytes(),kind=kind)
        if not self.user():return self.send({},401)
        key=paired.get(self.user(),'')
        if self.viewing():
            if self.path=='/state':
                data=overview('')
                for project in data['library'].values():project['readonly']=True
                data['projects']={}
                for item in data['flows']:
                    for field in ('preview','repair','ownerChoice','checkpoint','digest','roles','plan'):
                        item.pop(field,None)
                    for attempt in item.get('attempts',[]):attempt['pictures']=[]
                return self.send(dict(viewOnly=True,account=dict(status='view only'),copies=dict(entries=[],online=False),**data))
            if not self.path.startswith('/live/'):return self.send({},403)
        if self.tail and self.path=='/DeskSetup.exe':
            setup=HOME/'DeskSetup.exe'
            if not setup.is_file() or setup.is_symlink():return self.send({},404)
            return self.send(setup.read_bytes(),kind='application/octet-stream')
        if self.path.startswith('/live/'):
            name=self.path[6:]
            if not e.JOB.fullmatch(name) or not (HOME/'flows'/name).is_file():return self.send({},404)
            return self.send(traffic.live(e.ROOT/'expert'/name))
        if self.path.startswith('/picture/'):
            parts=self.path.split('/')
            if len(parts)!=6 or not e.JOB.fullmatch(parts[2]) or not (HOME/'flows'/parts[2]).is_file():return self.send({},404)
            flow=e.read(e.ROOT/'expert'/parts[2]/'state.json')
            if parts[3] not in flow['runs']:return self.send({},404)
            job=e.locate(parts[3])
            name='/'.join(parts[4:])
            if not (job/'report.json').exists() or name not in traffic.pictures(job):return self.send({},404)
            image=(job/'evidence/runs'/name).read_bytes()
            if not image.startswith(bytes.fromhex('89504e470d0a1a0a')):return self.send({},404)
            return self.send(image,kind='image/png')
        if self.path=='/state':
            prefs=admin.get() if (HOME/'folder-profile.json').exists() else {}
            return self.send(dict(account=account.state,copies=dict(ws.summary(key),registered=bool(key),installer=bool(self.tail and (HOME/'DeskSetup.exe').is_file())),preferred=prefs.get('expert'),
                                  developer=prefs.get('developer'),name=prefs.get('name'),**overview(key)))
        if self.path=='/settings':return self.send(admin.settings())
        if self.path=='/resources':return self.send(admin.health(light=True))
        if self.path=='/health':return self.send(admin.health())
        if self.path=='/storage':return self.send(ws.summary(key,True))
        self.send({},404)

    def do_POST(self):
        if not self.valid():return self.send({},403)
        origin=self.tail['origin'] if self.tail else 'http://'+HOST
        if self.headers.get_all('Origin')!=[origin] or self.headers.get('Content-Type')!='application/json':
            return self.send({},403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=(12000000 if self.path=='/device' else 96000):raise ValueError('Invalid request')
            body=json.loads(self.rfile.read(size),object_pairs_hook=e.foundation.unique)
            if self.tail and self.path=='/tail-login':
                with guard:
                    token=desk_tail.login(sessions,paired,self.peer,'view-only' if self.unsupported() else device_for(self.tail,self.peer))
                return self.send(dict(session=token))
            if self.tail and self.path in ('/unlock','/connection'):return self.send({},403)
            if self.path=='/device':
                if self.headers.get('X-Desk-Session') or self.headers.get('Sec-Fetch-Mode'):return self.send({},403)
                if self.tail and body.get('op')=='pair':
                    return self.send(pair_device(self.tail,self.peer,body))
                if self.tail and ws.sf.digest(body['secret'].encode())!=device_for(self.tail,self.peer):
                    return self.send({},403)
                return self.send(ws.device(body))
            if self.path=='/unlock':
                cookie=redeem(body['ticket'])
                if self.unsupported():paired[cookie]='view-only'
                return self.send({},cookie=cookie)
            if not self.user():return self.send({},401)
            if self.viewing() and self.path!='/logout':return self.send(dict(error='View only on this device'),403)
            key=paired.get(self.user(),'')
            if self.tail and self.path=='/pair-code':
                with guard:
                    if device_for(self.tail,self.peer):return self.send({},409)
                    code=secrets.token_urlsafe(18)
                    codes[self.peer]=(time.time()+300,code,self.user())
                    return self.send(dict(code=code))
            if self.path=='/settings':
                with guard:return self.send(admin.save(body))
            if self.path=='/connection':
                if key not in ws.devices:raise ValueError('Connect the companion first')
                ws.devices[key]['configure']=True
                return self.send({})
            if self.path=='/lifecycle':return self.send(lifecycle.handle(key,body,guard,details,action))
            if self.path=='/diagnostic':
                return self.send(intervention.dispatch(key,body,guard,account,admin))
            if self.path=='/project':
                with guard:return self.send(pr.manage(key,body,catalog()))
            if self.path=='/pick':return self.send(ws.pick(key))
            if self.path=='/manage':
                with guard:return self.send(ws.manage(key,body))
            if self.path=='/logout':
                session=self.user()
                sessions.pop(session,None)
                paired.pop(session,None)
            elif self.path=='/connect':account.begin()
            elif self.path=='/disconnect':account.disconnect()
            elif self.path=='/new':
                with guard:return self.send(action(self.path,body,key))
            elif self.path in ('/owner','/build'):
                kind=body.get('decision') if self.path=='/owner' else 'build'
                if kind not in ('accept','reject','review','change','build'):kind='unknown'
                flow=body.get('id','')
                if not isinstance(flow,str) or not e.JOB.fullmatch(flow):flow='invalid'
                try:result=action(self.path,body,key)
                except Exception:
                    print('desk-action',self.path,flow,kind,'refused or failed',flush=True)
                    raise
                print('desk-action',self.path,flow,kind,'recorded',flush=True)
                return self.send(result)
            else:return self.send(action(self.path,body,key))
            self.send({})
        except ValueError as err:self.send(dict(error=str(err)[:160]),400)
        except Exception:self.send(dict(error='Operation unavailable. Check the job and owner settings.'),409)


import subprocess as sp
import sys
import re
import tempfile
import expert, acceptance, desk_attention
import controller
import traffic

CATALOG=HOME/'projects.json'
def catalog():
    return e.read(CATALOG) if CATALOG.exists() else {}


def call(script,*args,timeout=180):
    p=sp.run([sys.executable,'-B',str(HERE/(script+'.py')),*map(str,args)],
             capture_output=True,text=True,timeout=timeout)
    if p.returncode:
        for reason in ('HEAD changed','Role or policy changed','Invalid or expired proposal','Unexpected output set','Decision budget exhausted','Wrong or stale reply','Source changed','Missing required engine capabilities','Malformed or oversized Expert decision'):
            if 'ValueError: '+reason in p.stderr:raise ValueError(reason+'. Review this request before retrying.')
        raise ValueError(f'{script} {args[0]} failed. No further steps started. Check the last completed stage and server runtime.')
    return p.stdout


def project(name,repo,spec,cfg,trusted,starter=False):
    if not re.fullmatch('[a-zA-Z0-9_-]{1,48}',name):raise ValueError('Invalid project label')
    e.check_plan(e.read(spec))
    e.foundation.load(cfg)
    e.git(repo,'rev-parse','--verify','HEAD^{commit}')
    data=catalog()
    if name in data:raise ValueError('Already registered')
    plan=e.check_plan(e.read(spec))
    revision=e.git(repo,'rev-parse','--verify','HEAD^{commit}').decode().strip()
    if starter:
        names=e.git(repo,'ls-tree','-r','--name-only',revision).decode().splitlines()
        if set(names)!=set(plan['files']):raise ValueError('Starter must list every tracked file')
        with tempfile.TemporaryDirectory(dir=HOME) as d:e.export(repo,plan,Path(d))
    data[name]=dict(starter=starter,revision=revision,repo=str(repo.resolve()),spec=str(spec.resolve()),cfg=str(cfg.resolve()),trusted=trusted)
    e.save(CATALOG,data)


def preview(home,flow):
    packet=controller.read_packet(home,flow,len(flow['replies']))
    if e.fingerprint(packet)!=flow['packet']:raise ValueError('Packet changed')
    text=expert.prompt(packet,desk=True)+'\nReturn only JSON with exactly two fields: "decision" (one allowed word) and "message" (plain text). Your response is advisory. Never ask for a raw screenshot or diff.'
    roles=e.read(home/'web.json').get('roles',{})
    if roles.get('expert'):text+='\nOwner role guidance (advisory only): '+roles['expert']
    model=flow['cfg']['expert']['model']
    if 'snapshot' in flow['spec'] and flow['phase']=='plan':
        text=expert.prompt(packet,desk=True)+' '+traffic.RULES
        if roles.get('expert'):text+='\nOwner role guidance (advisory only): '+roles['expert']
    if flow.get('functional'):
        if flow['phase']=='plan':text=expert.prompt(packet,desk=True)+' '+acceptance.RULES
        else:text=acceptance.compact(flow)
        if roles.get('expert'):text+='\nOwner role guidance (advisory only): '+roles['expert']
    effort=flow['cfg']['expert']['reasoning']

    return dict(text=text,model=model,effort=effort,estimate=bb.estimate(text,model),digest=e.fingerprint([text,model,flow['packet'],effort]))


def file_counts(home,item):
    from collections import Counter
    sid=item.get('sid')
    if not sid:return {}
    job=e.locate((item.get('ownerChoice') or {}).get('job',item['job']))
    if not (job/'report.json').exists():return {}
    src=ws.meta(sid).parent/'source'
    target=job/'project'
    before=e.inventory(src)
    after=e.inventory(target)
    result={}
    for n in sorted(before.keys()|after.keys()):
        if before.get(n)==after.get(n):continue
        def lines(folder,files):
            if n not in files:return Counter()
            raw=ws.sf.safe(folder,n).read_bytes()
            if len(raw)>512000 or b'\0' in raw:return None
            return Counter(raw.splitlines())
        a,b=lines(src,before),lines(target,after)
        result[n]=None if a is None or b is None else [sum((b-a).values()),sum((a-b).values())]
    return result


import change_budget as quota

def details(home):
    flow=e.read(home/'state.json')
    item=e.read(home/'web.json')
    ledger=quota.status(home,flow)
    item['changeBudget']={k:v for k,v in ledger.items() if k!='entries'}
    item['expertMeter']={name:sum((r.get('usage') or {}).get(name+'_tokens',0) or 0 for r in ledger['entries'])
                         for name in ('input','output')}
    item['expertMeter']['missing']=sum(any(type((r.get('usage') or {}).get(k))!=int for k in ('input_tokens','output_tokens')) for r in ledger['entries'])
    item.update(id=home.name,phase=flow['phase'],messages=flow['replies'],runs=flow['runs'],
                goal=flow['spec']['prompt'],evidence=flow.get('evidence'),geometry=flow.get('geometry'))
    if 'edited_request' in flow:item['request']=flow['edited_request']
    if flow.get('functional'):
        item['verification']=desk_attention.panel(home,flow,ledger)
    item['answers']=flow.get('answers',[])
    if flow['phase']=='question':item['question']=flow['packet']
    item['attempts']=traffic.attempts(flow)
    if (home/'corrected.json').exists():
        item['recovery']=e.read(home/'corrected.json').get('recovery')
    if flow['phase'] in ('plan','review'):
        item['repair']=traffic.diagnose(home,flow)
        item['preview']=preview(home,flow)
        if item['repair'].get('text'):item['repair']['estimate']=bb.estimate(item['repair']['text'],item['model'])
        item['sent']=(home/(flow['packet']+'.sent')).exists()
        item['reply']=(home/(flow['packet']+'.reply.json')).exists()
        if item['reply']:
            raw=e.read(home/('corrected.json' if item['repair'].get('corrected') else flow['packet']+'.reply.json'))
            item['unimported']=dict(usage=raw.get('usage',{}),seconds=raw.get('seconds',0))
    if flow['runs']:
        job=e.locate(flow['runs'][-1])
        meta=e.read(job/'proposal.json')
        item['continuation']=meta.get('recovery')
        item.update(job=job.name,digest=flow['digest'],plan=meta['plan'],revision=meta['revision'],
                    approved=(job/'approval.json').exists(),expires=meta['created']+900)
        if (job/'events.jsonl').exists():
            events=[]
            for line in (job/'events.jsonl').read_text().splitlines():
                try:events.append(json.loads(line))
                except ValueError:pass
            item['events']=[{k:v for k,v in x.items() if k in ('stage','time','seconds','number','role','images','available_mib','success','usage','files','status')} for x in events]
        if (job/'report.json').exists():
            report=e.read(job/'report.json')
            if item.get('sid') and item['approved'] and report.get('status') in ('blocked','owner_review'):
                try:
                    pair=e.read(ws.meta(item['sid']))
                    if pair['status']=='working' and job.name not in pair.get('completed',[]):
                        after=e.inventory(job/'project')
                        diff=ws.verify_step(pair,job.name,flow['digest'],after)
                        item['checkpoint']=dict(snapshot=e.fingerprint(after),**diff)
                except (ValueError,OSError,KeyError):pass
            if report.get('status')=='blocked':item['failure']=traffic.diagnosis(job,item.get('events',[]))
            item['report']={k:report[k] for k in ('status','files','tests','receipt','duration','visual_pending') if k in report}
        if item['approved']:
            item['diagnostic']=intervention.status(job,item.get('events',[]),item.get('report'))
            if flow['phase']!='owner_approval' and item['diagnostic']['mode']==intervention.FINAL:
                item['diagnostic']['mode']=None
        earlier=[]
        for jid in flow['runs'][:-1]:
            earlier.extend(dict(job=jid,**row) for row in intervention.history(e.locate(jid)))
        item['earlierAdvice']=earlier
    if item.get('sid'):
        record=ws.meta(item['sid'])
        if record.is_file():
            snapshot=e.read(record)
            item['deliveryConfirmed']=snapshot.get('flow')==home.name and snapshot.get('status')=='synced'
        item['ownerResult']=flow.get('owner_result')
        try:item['ownerChoice']=owner.candidate(home,flow)
        except (ValueError,OSError,KeyError):item['ownerChoice']=None
        if item.get('job'):
            try:item['fileCounts']=file_counts(home,item)
            except (OSError,ValueError):item['fileCounts']={}
    item['lifecycle']=lifecycle.describe(home,item)
    return item


def overview(key=''):
    projects={name:dict(starter=p.get('starter',False),revision=p.get('revision'),files=e.read(Path(p['spec']))['edit'],goal=e.read(Path(p['spec']))['prompt'],
                        developer=e.foundation.load(Path(p['cfg']))['developer']['model'])
              for name,p in catalog().items()}
    homes=sorted((HOME/'flows').glob('*'),key=lambda p:p.stat().st_mtime,reverse=True)
    flows=[]
    for p in homes:
        try:flows.append(details(e.ROOT/'expert'/p.name))
        except FileNotFoundError:
            if p.exists():raise
    return dict(projects=projects,models=account.MODELS,flows=flows,library=pr.catalog(key,flows,projects))


def require_build_intent(item,b):
    if b.get('intent')!='start-build' or b.get('job')!=item['job'] or not item.get('job'):
        raise ValueError('Confirm this exact Build in the updated workspace')
    if item.get('ownerChoice') and b.get('insteadOf')!=item['ownerChoice']['proof']:
        raise ValueError('Confirm the new Build instead of accepting the completed version')


def action(path,b,key='',source=None):
    if path=='/create':
        with guard:
            p=catalog()[b['project']]
            label=b['label']
            if (not p.get('starter') or b.get('confirm') is not True or p['revision']!=b['revision']
                or not re.fullmatch('[a-zA-Z0-9_-]{1,48}',label) or label in catalog()):
                raise ValueError('Select a registered starter and a unique project name')
            admin.require('git','create')
            if e.git(p['repo'],'rev-parse','HEAD').decode().strip()!=p['revision']:
                raise ValueError('Starter changed')
            root=HOME/'projects'/label
            root.mkdir(parents=True,exist_ok=False)
            dest=root/'source.git'
            e.command('git','-c','core.hooksPath=/dev/null','clone','--bare','--no-local','--depth=1',
                      '--no-tags','--single-branch','--',p['repo'],str(dest))
            if e.git(dest,'rev-parse','HEAD').decode().strip()!=p['revision']:
                raise ValueError('Unexpected starter revision')
            e.git(dest,'remote','remove','origin')
            for key in ('spec','cfg'):e.save(root/(key+'.json'),e.read(Path(p[key])))
            project(label,dest,root/'spec.json',root/'cfg.json',p['trusted'])
            return dict(project=label)
    if path=='/new':
        sid=b.get('sid')
        if sid:
            copy=ws.selected(key,sid)
            if copy['status']!='uploaded':raise ValueError('Choose a fresh snapshot')
            p=dict(repo=str(ws.meta(sid).parent/'source'),cfg=HOME/'folder-profile.json',trusted=copy['trusted'])
        else:p=catalog()[b['project']]
        cfg=e.foundation.load(Path(p['cfg']))
        if b['model'] not in account.MODELS:raise ValueError('Select a subscription model')
        prefs=admin.get()
        admin.configure(cfg,prefs,b.get('developer'))
        limits=b.get('disabled',[])
        if not isinstance(limits,list) or not set(limits)<={'create','modify','delete','images','fallback','cloud','build','node','python','playwright','docker'}:raise ValueError('Invalid project permissions')
        cfg['expert']['model']=b['model']
        spec=dict(redesign=b.get('redesign') is True) if sid else e.read(Path(p['spec']))
        ident=pr.pid(copy) if sid else pr.registered(b['project'])
        if b.get('pid',ident)!=ident:raise ValueError('Project mismatch')
        spec['prompt'],thread=pr.brief(ident,b,limits)
        if not sid:e.check_plan(spec)

        with tempfile.TemporaryDirectory(dir=HOME) as d:
            config=Path(d)/'profile.json'
            contract=Path(d)/'plan.json'
            e.save(config,cfg)
            e.save(contract,spec)
            if sid:
                (Path(d)/'functional').touch()
                if not set(limits).intersection({'playwright','docker','node'}) and all(prefs['switches'][k] for k in ('playwright','docker','node')):
                    (Path(d)/'discover').touch()
            out=call('controller','start',p['repo'],contract,config)
        name=out.split()[-1]
        if not e.JOB.fullmatch(name):raise ValueError('Unknown flow')
        home=e.ROOT/'expert'/name
        if sid:
            with ws.mutex:
                copy=ws.selected(key,sid)
                if copy['status']!='uploaded':raise ValueError('Snapshot is busy')
                ws.update(copy,status='working',flow=name)
        pr.save(ident,model=b['model'],developer=cfg['developer']['model'],disabled=limits)
        e.save(home/'web.json',dict(request=b['goal'].strip(),thread=thread or name,parent=b.get('parent'),roles=prefs['roles'],disabled=limits,sid=sid,project=copy['label'] if sid else b['project'],trusted=p['trusted'],created=time.time(),
                                  model=b['model'],developer=cfg['developer']['model']))
        (HOME/'flows').mkdir(exist_ok=True)
        (HOME/'flows'/name).touch()
        return dict(id=name)
    name=b['id']
    if not e.JOB.fullmatch(name) or not (HOME/'flows'/name).is_file():raise ValueError('Unknown flow')
    home=e.ROOT/'expert'/name
    with guard:
        lifecycle.check(home)
        f=e.read(home/'state.json')
        item=details(home)
        if item.get('sid'):
            if ws.selected(key,item['sid'])['status']!='working':raise ValueError('Workspace inactive')
        if source is desk_attention.INTERNAL:
            grant=desk_attention.grant(home)
            if grant.get('status')!='Automatic' or grant['scope']!=desk_attention.binding(f) or time.time()-grant['started']>9000:
                raise ValueError('Automation expired')
            if path=='/share' and (f['phase']!='review' or item['preview']['text']!=acceptance.compact(f)):raise ValueError('Review required')
        elif path=='/pause-cycle':
            desk_attention.pause(home,'Paused by owner')
            return {}
        elif desk_attention.grant(home).get('status')=='Automatic':
            raise ValueError('Pause automatic corrections before a manual action')
        denied=set(item.get('disabled',[]))
        def permit(*keys):
            if denied.intersection(keys):raise ValueError('Disabled for this project: '+', '.join(sorted(denied.intersection(keys))))
            admin.require(*keys)
        if path=='/owner' and item.get('ownerChoice'):
            import fcntl
            with (home/'lock').open('a') as gate:
                fcntl.flock(gate,fcntl.LOCK_EX)
                return owner.decide(home,f,key,b)
        if path=='/sync-step' and item.get('checkpoint'):
            return ws.request_step(key,home,f,b)
        if path=='/answer':
            import fcntl
            with (home/'lock').open('a') as gate:
                fcntl.flock(gate,fcntl.LOCK_EX)
                if e.read(home/'state.json')!=f:raise ValueError('Request changed. Refresh.')
                controller.answer(home,f,b.get('answer'),b.get('question'),preview)
            return {}
        if item['phase'] in ('plan','review'):
            p=item['preview']
            if b['digest']!=p['digest']:raise ValueError('Review the updated packet')
            if path=='/edit-brief':
                if (f['phase']!='plan' or f['runs'] or f['replies'] or item['sent'] or item['reply']
                    or not isinstance(b.get('goal'),str) or not b['goal'].strip() or len(b['goal'])>bb.MAX_GOAL):
                    raise ValueError('Only unsent initial plans can be edited. Use 1 to 10,000 characters.')
                old=item['request']
                if not f['spec']['prompt'].startswith(old):raise ValueError('Request context changed')
                if e.revision(Path(f['repo']))!=f['revision']:raise ValueError('Original files changed')
                f['spec']['prompt']=b['goal'].strip()+f['spec']['prompt'][len(old):]
                packet=controller.packet(f)
                expert.prompt(packet,desk=True)
                f['packet']=f['initial_revision']=e.fingerprint(packet)
                f['edited_request']=b['goal'].strip()
                e.save(home/('draft-'+f['packet']+'.json'),packet)
                preview(home,f)
                e.save(home/'state.json',f)
                return dict(id=name)
            reply=home/(f['packet']+'.reply.json')
            if path=='/share':
                permit('cloud')
                bb.require(p['text'])
                if item['sent']:raise ValueError('Already submitted')
                if b.get('consent') is not True:raise ValueError('Cloud consent required')
                with account.lock:
                    if not account.connected():raise ValueError('Sign in first')
                    if f['phase']=='plan':
                        with traffic.working(name,'Preflight · sandbox, browser and local model'):
                            e.preflight(f['cfg'])
                    entries=quota.reserve(home,p['text'],f['phase'])
                    (home/(f['packet']+'.sent')).touch(exist_ok=False)
                    start=time.monotonic()
                    with traffic.working(name,"ChatGPT · "+p["model"]+" · "+f["phase"]):
                        result,usage=quota.send(home,entries,account,p['text'],p['model'],f['phase'],p['effort'])
                    e.save(reply,dict(packet=f['packet'],result=result,usage=usage,seconds=round(time.monotonic()-start,2)))
            elif path=='/repair':
                permit('cloud')
                r=traffic.diagnose(home,f)
                if not r.get('text') or b.get('repair')!=r['digest'] or b.get('consent') is not True:raise ValueError('Review the repair preview first')
                bb.require(r['text'])
                with account.lock:
                    if not account.connected():raise ValueError('Sign in first')
                    with traffic.working(name,'Preflight · browser and model'):
                        e.preflight(f['cfg'])
                    entries=quota.reserve(home,r['text'],'plan')
                    (home/'repair.sent').touch(exist_ok=False)
                    start=time.monotonic()
                    with traffic.working(name,"ChatGPT · "+p["model"]+" · "+f["phase"]):
                        result,usage=quota.send(home,entries,account,r['text'],p['model'],'plan',p['effort'])
                    if result['decision']!='plan':raise ValueError('No corrected plan. Start a fresh request.')
                    old=r['original'].get('contract',{})
                    if isinstance(old,dict) and any(k in old and old[k]!=result.get('contract',{}).get(k) for k in ('edit','create','remove','requirements')):
                        raise ValueError('Recovery changed scope. Start a new request.')
                    e.save(home/'corrected.json',dict(packet=f['packet'],result=result,usage=usage,seconds=round(time.monotonic()-start,2),
                           recovery=dict(reason=r['problem'],source='Expert correction',usage=r['usage'],seconds=r['seconds'])))
            elif path!='/import' or not reply.exists():raise ValueError('No matching decision')
            repair=traffic.diagnose(home,f)
            if repair.get('corrected'):reply=home/'corrected.json'
            elif repair:raise ValueError(repair['problem'])
            lifecycle.check(home)
            call('controller','apply',name,reply)
            ws.finish(home,e.read(home/'state.json'))
        elif item['phase']=='owner_approval' and b['digest']==f['digest']:
            if path=='/renew' and not item['approved'] and item['expires']<time.time():
                job=e.locate(item['job'])
                meta=e.read(job/'proposal.json')
                if (job/'withdrawn').exists() or e.fingerprint(meta)!=f['digest'] or e.revision(Path(f['repo']))!=f['revision'] or e.inventory(job/'project')!=meta['files'] or e.foundation.snapshot(f['cfg'])['fingerprint']!=f['profile']:
                    raise ValueError('Source, policy or proposal changed')
                meta['created']=time.time()
                e.save(job/'proposal.json',meta)
                f['digest']=e.fingerprint(meta)
                e.save(home/'state.json',f)
            elif path=='/build' and not item['approved']:
                require_build_intent(item,b)
                if item.get('developer')==e.CODER and b.get('sync'):raise ValueError('Coder needs owner visual review before final delivery')
                if b.get('images') is not True:raise ValueError('Local image permission required')
                flags=['--allow-local-images']
                if b.get('container') is True:
                    if not item['trusted']:raise ValueError('Trusted fixture required')
                    flags.append('--trusted-offline-browser')
                permit('build','node','python','playwright','docker','images')
                if b.get('container'):permit('fallback')
                if b.get('sync') or b.get('stepSync'):permit('sync')
                if not b.get('container'):
                    with traffic.working(name,'Preflight · sandbox, browser and local model'):
                        e.preflight(f['cfg'])
                for k,perm in [('edit','modify'),('create','create'),('remove','delete')]:
                    if item['plan'].get(k):permit(perm)
                if item.get('sid'):
                    with ws.mutex:
                        pair=ws.selected(key,item['sid'])
                        ws.schedule(pair)
                        if pair.get('step',{}).get('state') in ('pending','conflict'):
                            raise ValueError('Finish the previous laptop sync before the next Build')
                    info=e.read(home/'web.json')
                    grants=info.setdefault('step_grants',{})
                    grants.pop(item['job'],None)
                    if b.get('stepSync') is True:grants[item['job']]=f['digest']
                    info['return_job']=item['job'] if b.get('sync') is True else None
                    e.save(home/'web.json',info)
                lifecycle.check(home)
                if b.get('automatic') is True:
                    if e.read(home/'web.json').get('roles',{}).get('expert'):raise ValueError('Custom Expert guidance requires supervised review')
                    permit('cloud')
                    desk_attention.authorize(home,f,b)
                try:call('engine','approve',item['job'],f['digest'],*flags)
                except Exception:
                    desk_attention.pause(home,'Paused · Build did not start')
                    raise
            elif path=='/more-evidence' and not item['approved'] and len(f['runs'])>=2:
                import fcntl
                with (home/'lock').open('a') as gate:
                    fcntl.flock(gate,fcntl.LOCK_EX)
                    draft=e.locate(item['job'])
                    if (draft/'approval.json').exists() or e.read(home/'state.json')!=f:
                        raise ValueError('Draft changed')
                    if f['replies'][-1]['result']['decision']!='revise' or len(f['replies'])>=2+f['cfg']['expert']['max_reviews']:
                        raise ValueError('No evidence request')
                    f.setdefault('superseded',[]).append(f['runs'].pop())
                    prior=e.locate(f['runs'][-1])
                    f['digest']=e.read(prior/'approval.json')['digest']
                    f['instruction']=f['replies'][-2]['result']['message']
                    info=controller.evidence(prior,f)
                    if not info['passed'] or not info.get('html_scan'):raise ValueError('No eligible evidence')
                    f['evidence']=info
                    controller.publish(home,f,info)
                    (draft/'withdrawn').touch()
                    e.save(home/'state.json',f)
            elif path=='/retry' and item.get('report',{}).get('status') in ('incomplete','blocked','interrupted'):
                if len(f['runs'])>=1+f['cfg']['expert']['max_reviews']:raise ValueError('Retry limit reached')
                import fcntl
                with (home/'lock').open('a') as gate:
                    fcntl.flock(gate,fcntl.LOCK_EX)
                    if e.read(home/'state.json')!=f:raise ValueError('Workflow changed')
                    out=call('engine','retry',item['job'],'--config',home/'profile.json')
                    meta=json.JSONDecoder().raw_decode(out)[0]
                    if meta['plan']!=item['plan'] or meta['configuration']['fingerprint']!=f['profile']:
                        raise ValueError('Plan changed')
                    f['runs'].append(meta['id'])
                    f['digest']=e.fingerprint(meta)
                    e.save(home/'state.json',f)
            elif path=='/collect' and item.get('report'):
                if item['report'].get('status') in ('blocked','interrupted'):
                    permit('playwright','docker','node')
                call('controller','collect',name,*(['--geometry'] if b.get('geometry') is True else []))
            elif path=='/stop' and item['approved'] and not item.get('report'):
                raise ValueError('Refresh and confirm Stop for this change')
            else:raise ValueError('Action unavailable')
        else:raise ValueError('Approval state changed')
    return {}



if __name__=='__main__':
    os.umask(0o077)
    HOME.mkdir(parents=True,exist_ok=True)
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['ticket','serve','register'])
    parser.add_argument('--register',nargs=4,metavar=('LABEL','REPO','SPEC','CONFIG'))
    parser.add_argument('--device',default='')
    parser.add_argument('--starter',action='store_true')
    parser.add_argument('--trusted-fixture',action='store_true')
    args=parser.parse_args()
    if args.mode=='register' and not args.register:parser.error('Provide --register options')
    if args.register:
        project(args.register[0],*map(Path,args.register[1:]),args.trusted_fixture,args.starter)
    elif args.mode=='ticket':issue(args.device)
    else:
        if account.connected():account.state={'status':'connected'}
        threading.Thread(target=desk_attention.watch,args=(sys.modules[__name__],),daemon=True).start()
        threading.Thread(target=admin.retention,daemon=True).start()
        httpd=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
        desk_tail.start(HOME,Handler)
        httpd.serve_forever()
