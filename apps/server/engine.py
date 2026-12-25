"""Private, owner-operated Linux MVP.2 runner. No public listener."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import signal
import subprocess as sp
import sys
import time

import foundation
from engine_gateway import Proxy, admission

IMAGE = 'lcd-mvp2:2.6.6'
KIT = '/opt/kit/'
JOB = re.compile(r'[0-9a-f]{12}')
SAFE = re.compile(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.[A-Za-z0-9_-]+')
EXT = {'.html','.css','.md','.js','.mjs','.py','.ts','.tsx','.jsx','.mdx','.json','.svg'}
ROOT = Path(os.environ.get('LCD_HOME', Path.home()/'.local/share/lcd-engine')).resolve()


def command(*args, **kwargs):
    return sp.run(args, check=True, capture_output=True, timeout=60, **kwargs).stdout


def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2))
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text(), object_pairs_hook=foundation.unique)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def image():
    return command('docker','image','inspect','--format','{{.Id}}',IMAGE).decode().strip()


def check_plan(plan):
    foundation.keys(plan, 'prompt files edit baseline assertions')
    if not isinstance(plan['prompt'],str) or not 1 <= len(plan['prompt']) <= 6000:
        raise ValueError('Provide a bounded brief')
    for key in ('files','edit'):
        paths = plan[key]
        if not isinstance(paths,list) or not 1 <= len(paths) <= 150 or len(set(paths)) != len(paths):
            raise ValueError('Explicit, unique source and edit lists required')
        for f in paths:
            p = Path(f)
            if (not SAFE.fullmatch(f) or p.suffix not in EXT or
                p.name.lower() in ('opencode.json','agents.md') or 'node_modules' in p.parts):
                raise ValueError('Unsupported source path')
    if not set(plan['edit']) <= set(plan['files']):
        raise ValueError('Only listed existing files may be edited')
    b = plan['baseline']
    if b.get('page','/') != '/' or not b.get('requirements') or not plan['assertions']:
        raise ValueError('Require a static index and independent browser contract')
    if 'index.html' not in plan['files']:
        raise ValueError('Static web entry point missing')
    return plan


def git(repo, *args):
    return command('git','--no-optional-locks','-c','core.fsmonitor=false','-C',str(repo),*args)


def export(repo, plan, dest):
    # Read the committed tree directly. Never copy checkout metadata, hooks or untracked data.
    commit = git(repo,'rev-parse','--verify','HEAD^{commit}').decode().strip()
    size = 0
    for name in plan['files']:
        record = git(repo,'ls-tree',commit,'--',name)
        if not record.startswith((b'100644 blob ',b'100755 blob ')):
            raise ValueError('Missing regular tracked file: '+name)
        blob = record.split()[2].decode()
        size += int(git(repo,'cat-file','-s',blob))
        if size > 8388608:
            raise ValueError('Source exceeds MVP limit')
        p = dest/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(git(repo,'cat-file','blob',blob))
    return commit


def inventory(base):
    files = {}
    for p in base.rglob('*'):
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise ValueError('Non-regular output')
        if p.is_file():
            if p.stat().st_nlink != 1 or p.stat().st_size > 8388608:
                raise ValueError('Unexpected linked or oversized file')
            files[p.relative_to(base).as_posix()] = sha(p.read_bytes())
    return files


def fingerprint(meta):
    return sha(json.dumps(meta,sort_keys=True).encode())


def create(repo, spec, config, previous=None):
    plan = check_plan(read(spec) if previous is None else previous['plan'])
    cfg = foundation.load(config)
    if not {'git','python','node','docker','playwright','chromium'} <= set(cfg['capabilities']):
        raise ValueError('Missing required engine capabilities')
    if cfg['developer']['provider'] != 'ollama':
        raise ValueError('MVP.2 requires Ollama')
    job = ROOT/'runs'/secrets.token_hex(6)
    job.mkdir(parents=True)
    for name in ('project','data','request','bridge','inference','browser','evidence'):
        (job/name).mkdir()
    commit = export(repo.resolve(),plan,job/'project')
    meta = dict(plan=plan,repository=str(repo.resolve()),revision=commit,files=inventory(job/'project'),
                configuration=foundation.snapshot(cfg),image=image(),created=time.time(),id=job.name)
    if previous:
        if commit != previous['revision'] or meta['files'] != previous['files']:
            raise ValueError('Source changed. Make a new plan.')
        meta['retry_of']=previous['id']
    save(job/'proposal.json', meta)
    print(json.dumps(meta,indent=2))
    print('Owner review required. Digest:',fingerprint(meta))
    return job


def profile(dev, plan):
    model = dev['model']
    key = 'local/'+model
    def rule(action,resource='*',effect='allow'):
        return dict(action=action,resource=resource,effect=effect)
    permissions = [rule('*','*','deny'),rule('read'),rule('glob'),rule('grep'),
                   rule('desk_playwright_validate'),rule('desk_playwright_observe')]
    permissions += [rule('edit',f) for f in plan['edit']]
    provider = dict(name='Local',package='@opencode/ai/providers/openai-compatible',
        settings=dict(baseURL='http://127.0.0.1:18431/v1'),
        models={model:dict(name=model,capabilities=dict(tools=True,input=['text','image'],output=['text']),
                           limit=dict(context=dev['context'],output=dev['output']))})
    return dict(model=key,small_model=key,default_agent='build',providers={'local':provider},
                policies=[rule('provider.use','*','deny'),rule('provider.use','local')],
                permissions=permissions,instructions=['/opt/developer.md',KIT+'AGENTS.md'],
                mcp=dict(servers=dict(desk_playwright=dict(type='local',command=['node','/opt/runtime/link.mjs'],
                                                          codemode=False,timeout={'execution':90000}))))


def event(job,kind,**data):
    with (job/'events.jsonl').open('a') as log:
        print(json.dumps(dict(time=time.time(),stage=kind,**data)),file=log,flush=True)


def box(job,meta,role,cmd):
    label = 'lcd2-'+job.name+'-'+role
    args = ['docker','run','--name',label,'--label','lcd.job='+job.name,'--rm','--pull=never',
            '--init','--user',f'{os.getuid()}:{os.getgid()}','--network','none','--cap-drop','ALL',
            '--security-opt','no-new-privileges','--read-only','--pids-limit','256','--cpus','2',
            '--memory','3g','--memory-swap','3g','--shm-size','256m','--tmpfs','/tmp:rw,size=768m',
            '-e','XDG_DATA_HOME=/data','-e','OPENCODE_CONFIG=/request/opencode.json',
            '-e','DESK_BROWSER_STATE=/evidence']
    def bind(name, target, writable=False):
        args.extend(['--mount',f'type=bind,src={job/name},dst={target}'+('' if writable else ',readonly')])
    bind('project','/project',role=='developer')
    bind('request','/request')
    if role=='developer':
        bind('inference','/inference')
        bind('bridge','/bridge')
        bind('data','/data',True)
        for f in set(meta['plan']['files'])-set(meta['plan']['edit']):
            bind('project/'+f,'/project/'+f)
    elif role=='browser':
        bind('data','/data')
        bind('bridge','/bridge',True)
        bind('browser','/evidence',True)
    elif role in ('baseline','verify'):
        bind('evidence','/evidence',True)
    if role in ('baseline','verify','browser') and meta.get('container_browser'):
        args.extend(['-e','LCD_BROWSER_ISOLATION=offline-container'])
    return args+[meta['image'],*cmd]


def stage(job,meta,role,cmd,timeout=140):
    event(job, role)
    start=time.monotonic()
    try:
        with (job/(role+'.log')).open('ab') as log:
            sp.run(box(job,meta,role,cmd),stdout=log,stderr=sp.STDOUT,check=True,timeout=timeout)
    finally:
        event(job,'stage_end',role=role,seconds=round(time.monotonic()-start,2))


def cleanup(job):
    for role in ('developer','browser','verify','baseline','syntax'):
        name='lcd2-'+job.name+'-'+role
        p=sp.run(['docker','inspect','--format','{{index .Config.Labels "lcd.job"}}',name],
                 capture_output=True,text=True,timeout=10)
        if p.returncode==0 and p.stdout.strip()==job.name:
            sp.run(['docker','stop','-t','2',name],capture_output=True,timeout=15)


def prepare(job,meta):
    plan = meta['plan']
    dev = meta['configuration']['profile']['developer']
    req=job/'request'
    save(req/'opencode.json',profile(dev,plan))
    save(req/'baseline.json',plan['baseline'])
    save(req/'checks.json',dict(project='/project',goal='Independent owner assertions',
                                 width=plan['baseline'].get('width',1280),steps=plan['assertions']))
    (req/'text').write_text(plan['prompt']+'\nEdit only '+', '.join(plan['edit'])+
        '. Use read and edit directly. No shell, external files, packages or Git. Node and Python checks are automatic. '+
        'For desk_playwright_validate use exactly this fresh baseline (do not use index.html as the page): '+
        json.dumps(dict(project='/project',page='/',width=plan['baseline'].get('width',1280),session='fresh',final=True))+
        '. Use numbered check assertions for '+
        json.dumps(plan['baseline']['requirements'])+'. Use these exact steps on the fresh page: '+json.dumps(plan['assertions'])+
        '. Call desk_playwright_observe immediately with the exact returned ticket UUID and the five digits '+
        'from the FIRST image footer of the latest final call. Only one attempt per ticket. '+
        'If unsuccessful rerun final validation at most twice, then report any blocker and stop.')
    stage(job,meta,'baseline',['node','/opt/runtime/baseline.mjs'])
    registry=read(job/'evidence/projects.json')
    registry[0]['vision']=dict(model='local/'+dev['model'],mode='smart',baseURL='http://127.0.0.1:18431/v1')
    save(job/'browser/projects.json',registry)
    ref=registry[0]['baseline']['run']
    dest=job/'browser/runs'/ref
    dest.mkdir(parents=True)
    (dest/'before.png').write_bytes((job/'evidence/runs'/ref/'before.png').read_bytes())


def execute(job,meta):
    cfg=meta['configuration']['profile']
    plan=meta['plan']
    if inventory(job/'project')!=meta['files'] or image()!=meta['image']:
        raise ValueError('Approved inputs changed')
    if foundation.snapshot(cfg)!=meta['configuration']:
        raise ValueError('Configuration changed')
    if admission(cfg):
        event(job,'waiting',reason='Resource guard')
        for _ in range(60):
            time.sleep(5)
            if not admission(cfg):
                break
        else:
            raise RuntimeError('Capacity unavailable')
    prepare(job,meta)
    if len(str(job/'inference/model.sock').encode())>=108:
        raise ValueError('Use a shorter LCD_HOME path')
    with Proxy(job/'inference/model.sock',cfg,lambda k,**kw:event(job,k,**kw)):
        with (job/'browser.log').open('wb') as log:
            proc=sp.Popen(box(job,meta,'browser',['node','/opt/runtime/browser.mjs']),stdout=log,stderr=sp.STDOUT)
            try:
                for _ in range(100):
                    if (job/'bridge/mcp.sock').is_socket():break
                    if proc.poll() is not None:raise RuntimeError('Browser stopped')
                    time.sleep(.2)
                else:raise RuntimeError('Browser startup timeout')
                stage(job,meta,'developer',['node','/opt/runtime/develop.mjs'],1800)
            finally:
                cleanup(job)
                proc.wait(timeout=15)
    after=inventory(job/'project')
    changed=[p for p in after if after[p]!=meta['files'].get(p)]
    if not changed or set(after)!=set(meta['files']) or not set(changed)<=set(plan['edit']):
        raise RuntimeError('No valid in-scope change')
    event(job,'changed',files=changed)
    for name in after:
        if name.endswith(('.mjs','.js')):
            stage(job,meta,'syntax',['node','--check','./'+name])
        if name.endswith('.py'):
            stage(job,meta,'syntax',['python3','-I','-c','import ast,sys;ast.parse(open(sys.argv[1]).read())',name])
    stage(job,meta,'verify',['node','/opt/runtime/verify.mjs'])
    verified=receipt_valid(job,after)
    return dict(status='owner_review' if verified else 'incomplete',files=changed,
                receipt=verified,tests='passed',snapshot=after)

def receipt_valid(job,after):
    report=max((job/'browser/runs').glob('*/result.json'),key=lambda f:f.stat().st_mtime_ns,default=None)
    if not report or read(report).get('completion',{}).get('status')!='ready for owner review':
        return False
    # Invalidate evidence even for a subsequent touch of a reviewed file.
    return all((job/'project'/p).stat().st_ctime_ns < report.stat().st_mtime_ns for p in after)


def locate(name):
    if not JOB.fullmatch(name):
        raise ValueError('Invalid run ID')
    return ROOT/'runs'/name


def approval(job, digest, isolated):
    meta=read(job/'proposal.json')
    if meta['id']!=job.name or fingerprint(meta)!=digest or time.time()-meta['created']>900:
        raise ValueError('Invalid or expired proposal. Prepare again.')
    with (job/'approval.json').open('x') as out:
        json.dump(dict(digest=digest,time=time.time(),container_browser=isolated),out)


def worker(job):
    meta=read(job/'proposal.json')
    grant=read(job/'approval.json')
    if (fingerprint(meta)!=grant['digest'] or job.name!=meta['id'] or
            time.time()-grant['time']>300 or grant['time']-meta['created']>900):
        raise ValueError('Stale approval')
    with (job/'started').open('x') as token:
        token.write(str(time.time()))
    meta['container_browser']=grant['container_browser']
    def interrupt(*_):
        raise InterruptedError('Owner or system interruption')
    signal.signal(signal.SIGTERM,interrupt)
    begin=time.monotonic()
    report={'status':'blocked'}
    event(job,'start')
    try:
        import fcntl
        with (ROOT/'heavy.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            report=execute(job,meta)
    except Exception as e:
        report['reason']=str(e)[:380]
        print(type(e).__name__, report['reason'],file=sys.stderr)
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        try:
            cleanup(job)
        finally:
            report.update(id=job.name,revision=meta['revision'],duration=round(time.monotonic()-begin,2))
            event(job,'end',**report)
            save(job/'report.json',report)
    return 0 if report['status']=='owner_review' else 1


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    p=subs.add_parser('plan')
    p.add_argument('repository',type=Path)
    p.add_argument('spec',type=Path)
    p.add_argument('--config',type=Path,required=True)
    for name in ('approve','status','_run','stop','retry','recover'):
        p=subs.add_parser(name)
        p.add_argument('job')
        if name=='retry':p.add_argument('--config',type=Path,required=True)
        if name=='approve':
            p.add_argument('digest')
            p.add_argument('--allow-local-images',action='store_true',required=True)
            p.add_argument('--trusted-offline-browser',action='store_true')
    args=parser.parse_args()
    if args.command=='plan':
        create(args.repository,args.spec,args.config)
        return 0
    job=locate(args.job)
    unit='lcd2-'+job.name
    if args.command=='approve':
        approval(job,args.digest,args.trusted_offline_browser)
        sp.run(['systemd-run','--user','--collect','--unit='+unit,'--property=RuntimeMaxSec=45min',
                '--property=TimeoutStopSec=60','--setenv=LCD_HOME='+str(ROOT),
                sys.executable,'-B',str(Path(__file__).resolve()),'_run',job.name],check=True)
    elif args.command=='_run':
        return worker(job)
    elif args.command=='retry':
        if not (job/'report.json').is_file():
            raise ValueError('Finish or recover this attempt first')
        old=read(job/'proposal.json')
        create(Path(old['repository']),None,args.config,old)
    elif args.command=='recover':
        if not (job/'approval.json').is_file() or (job/'report.json').exists():
            raise ValueError('Expected an unfinished approved run')
        state=command('systemctl','--user','show',unit+'.service','-p','ActiveState','--value').strip()
        if state not in (b'inactive',b'failed'):
            raise ValueError('Unit is not confirmed inactive')
        with (job/'started').open('a'):
            pass
        cleanup(job)
        event(job,'interrupted')
        save(job/'report.json',dict(status='interrupted',id=job.name))
    elif args.command=='stop':
        sp.run(['systemctl','--user','stop',unit+'.service'],check=True)
    else:
        print(job)
        for file in ('events.jsonl','report.json'):
            if (job/file).is_file():
                print((job/file).read_text()[-3500:])
    return 0


if __name__=='__main__':
    sys.exit(main())
