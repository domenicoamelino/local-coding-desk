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
sessions={}
guard=threading.Lock()


def issue():
    token=secrets.token_urlsafe(32)
    e.save(HOME/'ticket.json',dict(hash=e.sha(token.encode()),until=time.time()+90))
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
        return key


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass

    def send(self,value,code=200,kind='application/json',cookie=None):
        data=value if isinstance(value,bytes) else json.dumps(value).encode()
        self.send_response(code)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
        if cookie:self.send_header('Set-Cookie','lcd4='+cookie+'; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers()
        self.wfile.write(data)

    def valid(self):
        return self.headers.get('Host')==HOST

    def user(self):
        from http.cookies import SimpleCookie
        item=SimpleCookie(self.headers.get('Cookie','')).get('lcd4')
        return item.value if item and sessions.get(item.value,0)>time.time() else None

    def do_GET(self):
        if not self.valid():return self.send({},403)
        if self.path in ('/','/app.js','/app.css'):
            kind={'/':'text/html','/app.js':'text/javascript','/app.css':'text/css'}[self.path]
            return self.send((HERE/'web'/(self.path[1:] or 'index.html')).read_bytes(),kind=kind)
        if not self.user():return self.send({},401)
        if self.path=='/state':return self.send(dict(account=account.state,**overview()))
        self.send({},404)

    def do_POST(self):
        if not self.valid() or self.headers.get('Origin')!='http://'+HOST or self.headers.get('Content-Type')!='application/json':
            return self.send({},403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=12000:raise ValueError('Invalid request')
            body=json.loads(self.rfile.read(size),object_pairs_hook=e.foundation.unique)
            if self.path=='/unlock':return self.send({},cookie=redeem(body['ticket']))
            if not self.user():return self.send({},401)
            if self.path=='/logout':sessions.pop(self.user(),None)
            elif self.path=='/connect':account.begin()
            elif self.path=='/disconnect':account.disconnect()
            else:return self.send(action(self.path,body))
            self.send({})
        except ValueError as err:self.send(dict(error=str(err)[:160]),400)
        except Exception:self.send(dict(error='Operation unavailable. Check the job and owner settings.'),409)


import subprocess as sp
import sys
import re
import tempfile
import expert
import controller

CATALOG=HOME/'projects.json'
def catalog():
    return e.read(CATALOG) if CATALOG.exists() else {}


def call(script,*args,timeout=180):
    p=sp.run([sys.executable,'-B',str(HERE/(script+'.py')),*map(str,args)],
             capture_output=True,text=True,timeout=timeout)
    if p.returncode:
        raise ValueError('Action refused. Check scope, approval expiry, contract and job state.')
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
    packet=e.read(home/('request-'+str(len(flow['replies']))+'.json'))
    if e.fingerprint(packet)!=flow['packet']:raise ValueError('Packet changed')
    text=expert.prompt(packet)+'\nReturn only JSON with exactly two fields: "decision" (one allowed word) and "message" (plain text). Your response is advisory. Never ask for a raw screenshot or diff.'
    model=flow['cfg']['expert']['model']
    return dict(text=text,model=model,digest=e.fingerprint([text,model,flow['packet']]))


def details(home):
    flow=e.read(home/'state.json')
    item=e.read(home/'web.json')
    item.update(id=home.name,phase=flow['phase'],messages=flow['replies'],runs=flow['runs'],
                goal=flow['spec']['prompt'],evidence=flow.get('evidence'),geometry=flow.get('geometry'))
    if flow['phase'] in ('plan','review'):
        item['preview']=preview(home,flow)
        item['sent']=(home/(flow['packet']+'.sent')).exists()
        item['reply']=(home/(flow['packet']+'.reply.json')).exists()
    if flow['runs']:
        job=e.locate(flow['runs'][-1])
        meta=e.read(job/'proposal.json')
        item.update(job=job.name,digest=flow['digest'],plan=meta['plan'],revision=meta['revision'],
                    approved=(job/'approval.json').exists(),expires=meta['created']+900)
        if (job/'events.jsonl').exists():
            events=[]
            for line in (job/'events.jsonl').read_text().splitlines():
                try:events.append(json.loads(line))
                except ValueError:pass
            item['events']=[{k:v for k,v in x.items() if k in ('stage','time','seconds','number','role','images','available_mib')} for x in events]
        if (job/'report.json').exists():
            report=e.read(job/'report.json')
            item['report']={k:report[k] for k in ('status','files','tests','receipt','duration') if k in report}
    return item


def overview():
    projects={name:dict(starter=p.get('starter',False),revision=p.get('revision'),files=e.read(Path(p['spec']))['edit'],goal=e.read(Path(p['spec']))['prompt'],
                        developer=e.foundation.load(Path(p['cfg']))['developer']['model'])
              for name,p in catalog().items()}
    homes=sorted((HOME/'flows').glob('*'),key=lambda p:p.stat().st_mtime,reverse=True)
    return dict(projects=projects,models=account.MODELS,flows=[details(e.ROOT/'expert'/p.name) for p in homes[:40]])


def action(path,b):
    if path=='/create':
        with guard:
            p=catalog()[b['project']]
            label=b['label']
            if (not p.get('starter') or b.get('confirm') is not True or p['revision']!=b['revision']
                or not re.fullmatch('[a-zA-Z0-9_-]{1,48}',label) or label in catalog()):
                raise ValueError('Select a registered starter and a unique project name')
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
        p=catalog()[b['project']]
        cfg=e.foundation.load(Path(p['cfg']))
        if b['model'] not in account.MODELS:raise ValueError('Select a subscription model')
        cfg['expert']['model']=b['model']
        spec=e.read(Path(p['spec']))
        spec['prompt']=b['goal'].strip()
        e.check_plan(spec)
        with tempfile.TemporaryDirectory(dir=HOME) as d:
            config=Path(d)/'profile.json'
            contract=Path(d)/'plan.json'
            e.save(config,cfg)
            e.save(contract,spec)
            out=call('controller','start',p['repo'],contract,config)
        name=out.split()[-1]
        if not e.JOB.fullmatch(name):raise ValueError('Unknown flow')
        home=e.ROOT/'expert'/name
        e.save(home/'web.json',dict(project=b['project'],trusted=p['trusted'],created=time.time(),
                                  model=b['model'],developer=cfg['developer']['model']))
        (HOME/'flows').mkdir(exist_ok=True)
        (HOME/'flows'/name).touch()
        return dict(id=name)
    name=b['id']
    if not e.JOB.fullmatch(name) or not (HOME/'flows'/name).is_file():raise ValueError('Unknown flow')
    home=e.ROOT/'expert'/name
    with guard:
        f=e.read(home/'state.json')
        item=details(home)
        if item['phase'] in ('plan','review'):
            p=item['preview']
            if b['digest']!=p['digest']:raise ValueError('Review the updated packet')
            reply=home/(f['packet']+'.reply.json')
            if path=='/share':
                if item['sent']:raise ValueError('Already submitted')
                if b.get('consent') is not True:raise ValueError('Cloud consent required')
                with account.lock:
                    if not account.connected():raise ValueError('Sign in first')
                    (home/(f['packet']+'.sent')).touch(exist_ok=False)
                    start=time.monotonic()
                    result,usage=account.ask(p['text'],p['model'],f['phase'])
                    e.save(reply,dict(packet=f['packet'],result=result,usage=usage,seconds=round(time.monotonic()-start,2)))
            elif path!='/import' or not reply.exists():raise ValueError('No matching decision')
            call('controller','apply',name,reply)
        elif item['phase']=='owner_approval' and b['digest']==f['digest']:
            if path=='/build' and not item['approved']:
                if b.get('images') is not True:raise ValueError('Local image permission required')
                flags=['--allow-local-images']
                if b.get('container') is True:
                    if not item['trusted']:raise ValueError('Trusted fixture required')
                    flags.append('--trusted-offline-browser')
                call('engine','approve',item['job'],f['digest'],*flags)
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
                call('controller','collect',name,*(['--geometry'] if b.get('geometry') is True else []))
            elif path=='/stop' and item['approved'] and not item.get('report'):
                call('engine','stop',item['job'])
            else:raise ValueError('Action unavailable')
        else:raise ValueError('Approval state changed')
    return {}



if __name__=='__main__':
    os.umask(0o077)
    HOME.mkdir(parents=True,exist_ok=True)
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['ticket','serve','register'])
    parser.add_argument('--register',nargs=4,metavar=('LABEL','REPO','SPEC','CONFIG'))
    parser.add_argument('--starter',action='store_true')
    parser.add_argument('--trusted-fixture',action='store_true')
    args=parser.parse_args()
    if args.mode=='register' and not args.register:parser.error('Provide --register options')
    if args.register:
        project(args.register[0],*map(Path,args.register[1:]),args.trusted_fixture,args.starter)
    elif args.mode=='ticket':issue()
    else:
        if account.connected():account.state={'status':'connected'}
        http.server.ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
