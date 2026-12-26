"""Owner actions on one change. Never mutate the source or reuse Build grants."""
import secrets, time, threading, shutil
from pathlib import Path
import engine as e
import traffic, workspace as ws, projects as pr, syncfiles as sf

serial=threading.Lock()
TERMINAL={'accepted','accepted_unverified','owner_review','rejected'}
FAIL={'blocked','stalled','failed'}

def describe(home,item):
    work=traffic.running.get(home.name)
    frozen=(home/'frozen.json').exists()
    running=bool(item.get('approved') and not item.get('report'))
    phase=item['phase']
    failed=phase in FAIL or (phase=='owner_approval' and (item.get('report') or {}).get('status') in ('interrupted','blocked','incomplete'))
    state='done' if phase in TERMINAL else 'failed' if failed else 'waiting'
    start=0
    actor=''
    if running:
        ev=item.get('events',[])
        start=next((x.get('time') for x in ev if x['stage']=='start'),0)
        actors={'developer':'Qwen · Develop','baseline':'Browser setup','syntax':'Syntax checks','verify':'Playwright · Verify'}
        actor=next((actors[x['stage']] for x in reversed(ev) if x['stage'] in actors),'Starting Build')
        if actor.startswith('Qwen'):actor=item.get('developer','Developer')+' · Develop'
    if work:actor,start=work
    if running or work:state='running'
    if frozen:state='frozen'
    if (home/'stopping').exists():state='stopping'
    ops={'running':['stop'],'waiting':['stop'],'stopping':['stop'],'frozen':['resume','original','latest','delete'],
         'failed':['original','latest','delete'],'done':['delete']}[state]
    if not item.get('sid') or not item.get('runs') or (not item.get('approved') and len(item['runs'])==1):
        ops=[x for x in ops if x!='latest']
    if work and phase in TERMINAL:ops=['stop']
    return dict(state=state,actor=actor,start=start,ops=ops,
        proof=e.fingerprint([home.name,phase,item.get('job'),item.get('digest'),item.get('question'),item.get('sent'),state]))

def check(home):
    if (home/'stopping').exists() or (home/'frozen.json').exists():
        raise ValueError('Change stopped. Refresh to see available actions.')

def stop_worker(job):
    unit='lcd2-'+job.name+'.service'
    def status():return e.command('systemctl','--user','show',unit,'-p','ActiveState','--value').strip()
    if status() not in (b'inactive',b'failed'):
        e.command('systemctl','--user','stop',unit)
    if status() not in (b'inactive',b'failed'):raise ValueError('Still stopping. Retry Stop.')
    e.cleanup(job)
    if not (job/'report.json').exists():
        e.event(job,'interrupted')
        e.save(job/'report.json',dict(status='interrupted',id=job.name))

def fork(home,f,i,pair,op,key,action):
    body=dict(project=i['project'],parent=home.name,goal=i.get('request') or i['goal'],model=i['model'],
        developer=i.get('developer'),disabled=i.get('disabled',[]),redesign=f['spec'].get('redesign',False))
    if not pair:
        if e.revision(Path(f['repo']))!=f['revision']:raise ValueError('Registered source changed')
        return action('/new',body,key)
    root=ws.meta(pair['sid']).parent/'source'
    if root!=Path(f['repo']) or e.inventory(root)!=pair['base']:raise ValueError('Original snapshot changed')
    if op!='original':
        for jid in reversed(f['runs']):
            job=e.locate(jid)
            if not (job/'approval.json').exists():continue
            meta=e.read(job/'proposal.json')
            if (not (job/'report.json').exists() or meta['id']!=jid or Path(meta['repository'])!=root
                or e.fingerprint(meta)!=e.read(job/'approval.json')['digest']):raise ValueError('Invalid saved attempt')
            root=job/'project'
            after=e.inventory(root)
            if after!=meta['files']:e.changed_files(meta['plan'],meta['files'],after)
            if op=='resume':
                diff=ws.changes(pair['base'],after)
                body['continuation']='Continue saved progress. Inspect and validate before editing. Unverified changes: '+str(diff)[:280]
            break
    files,omitted=sf.scan(root)
    if omitted or sf.manifest(files)!=e.inventory(root):raise ValueError('Cannot safely copy all files')
    sid=secrets.token_hex(6)
    dest=ws.meta(sid).parent/'source'
    dest.mkdir(parents=True,exist_ok=False)
    for name,data in files.items():sf.atomic(dest/name,data)
    base=pair.get('after') if pair['status']=='synced' else None
    base=base or pair.get('delivered',pair['base'])
    ws.update(dict(sid=sid,device=key,label=pair['label'],created=time.time(),machine=pair['machine'],
        trusted=False,base=sf.manifest(files),delivered=base,origin_base=base,binding=pair.get('binding'),
        project_id=pr.pid(pair),origin=pair['sid'] if pair.get('last_sync') else pair.get('origin',pair['sid'])),status='uploaded')
    body['sid']=sid
    try:return action('/new',body,key)
    except Exception:
        if e.read(ws.meta(sid))['status']=='uploaded':ws.update(e.read(ws.meta(sid)),status='discarded')
        raise

def handle(key,b,guard,details,action):
    name=b['id']
    marker=e.ROOT/'web/flows'/name
    home=e.ROOT/'expert'/name
    op=b['op']
    with serial:
        if not e.JOB.fullmatch(name) or not marker.is_file() or b.get('confirm') is not True:raise ValueError('Confirm change')
        def read():
            item=details(home)
            pair=ws.selected(key,item['sid']) if item.get('sid') else None
            if pair and pair.get('flow')!=name:raise ValueError('Wrong folder')
            return item,pair
        def validate(i):
            lc=i['lifecycle']
            if op not in lc['ops'] or b.get('proof')!=lc['proof']:raise ValueError('Change updated. Refresh first.')
        flag=home/'stopping'
        if op=='stop' and name in traffic.running:
            i,p=read()
            validate(i)
            flag.touch()
        if flag.exists():
            for _ in range(100):
                if name not in traffic.running:break
                time.sleep(.1)
        with guard,ws.mutex:
            i,p=read()
            if op!='stop' or not flag.exists():validate(i)
            if op=='stop':
                flag.touch()
                if i.get('approved') and not i.get('report'):stop_worker(e.locate(i['job']))
                if name in traffic.running:raise ValueError('Stopping Expert. Refresh and retry Stop.')
                if i['phase'] not in TERMINAL:e.save(home/'frozen.json',dict(time=time.time()))
                flag.unlink()
                return {}
            if p and (p['status'] in ('pending','conflict','held') or (p.get('step') or {}).get('state') in ('pending','conflict')):
                raise ValueError('Complete the laptop transfer first')
            f=e.read(home/'state.json')
            if op=='resume' and ((not i.get('approved') and not i.get('sent')) or i['phase']=='question' or (i['phase']=='review' and not i.get('sent'))):
                (home/'frozen.json').unlink()
                return dict(id=name)
            if op!='delete':return fork(home,f,i,p,op,key,action)
            if b.get('typed')!=name:raise ValueError('Enter the change ID to delete')
            targets=list(ws.paths(p)) if p else [e.locate(j) for j in f['runs']+f.get('superseded',[])]+[home]
            for root in targets:
                if (root.resolve()!=root or root.parent not in (ws.storage(),e.ROOT/'runs',e.ROOT/'expert')
                    or not e.JOB.fullmatch(root.name) or ((root/'approval.json').exists() and not (root/'report.json').exists())):
                    raise ValueError('Unsafe or busy workspace')
                if root.parent==e.ROOT/'runs' and Path(e.read(root/'proposal.json')['repository'])!=Path(f['repo']):
                    raise ValueError('Foreign job')
            keep=p and not any(x['sid']!=p['sid'] and pr.pid(x)==pr.pid(p) for x in ws.records())
            marker.unlink()
            for root in reversed(targets):shutil.rmtree(root)
            if keep:
                ws.meta(p['sid']).parent.mkdir()
                ref={k:p[k] for k in ('sid','label','machine','created','binding','device','origin') if k in p}
                if p.get('last_sync'):ref.pop('origin',None)
                ws.update(ref,project_id=pr.pid(p),status='linked',base={},trusted=False)
            return {}
