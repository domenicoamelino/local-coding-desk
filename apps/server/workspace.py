"""Private laptop snapshots, verified delivery, and bounded workspace maintenance."""
import json
from pathlib import Path
import re
import shutil
import threading
import time
import syncfiles as sf
import projects as pr
import engine as e

devices={}
mutex=threading.RLock()


def storage():
    return e.ROOT/'copies'


def meta(sid):
    if not sf.ID.fullmatch(sid):raise ValueError('Bad workspace ID')
    return storage()/sid/'copy.json'


def records():
    return [e.read(f) for f in storage().glob('*/copy.json')]


def update(item,**changes):
    item.update(changes)
    sf.save(meta(item['sid']),item)


def approval(d):
    return d.get('approval') if time.time()-d.get('pulse',0)<20 else None

def available(d):
    if approval(d) or d.get('pick') or d.get('refresh'):
        raise ValueError('Waiting for laptop approval. Check the Windows companion first.')

def device(b):
    key=sf.digest(b['secret'].encode())
    if not (e.ROOT/'web/devices'/key).is_file():raise ValueError('Pair via SSH')
    with mutex:
        d=devices.setdefault(key,{})
        op=b['op']
        if op=='heartbeat':
            if b.get('pending') not in ('','refresh','replace','pick'):raise ValueError('Invalid approval')
            d.update(seen=time.time(),pulse=time.time(),approval=b['pending'] or None)
            return {}
        d['seen']=time.time()
        if op=='identify':return pr.identify(key,b['bindings'])
        if op=='poll':
            d.pop('approval',None)
            d['projects']=b.get('projects') is True
            extra={}
            if d['projects']:
                extra['identify']=[i['sid'] for i in records() if i['device']==key and not i.get('binding')]
                extra['refresh']=d.pop('refresh',None)
            d['label']=b['label']
            d['version']=str(b.get('version','script'))[:24]
            steps=[]
            if b.get('protocol')==2:
                d['v2']=True
                if b.get('path_id')==d.get('show') and b.get('path_id'):
                    d['path']=(d.pop('show'),str(b['folder'])[:512],time.time())
            if b.get('protocol')==2:
                for i in records():
                    if i['device']!=key:continue
                    try:schedule(i)
                    except (ValueError,OSError,KeyError) as err:
                        update(i,issue=str(err)[:140] if isinstance(err,ValueError) else 'Checkpoint unavailable')
                        continue
                    if i.get('step',{}).get('state')=='pending':
                        steps.append([i['sid'],i['step']['job']])
            return dict(**extra,show=d.get('show'),steps=steps,configure=d.pop('configure',False),pick=d.pop('pick',False),ready=[i['sid'] for i in records() if i['device']==key and i['status']=='pending'])
        if op=='error':
            d['error']=b['message']
            return {}
        p=meta(b['sid'])
        if op=='upload':
            try:fields=pr.upload_fields(key,b)
            except ValueError as exc:
                d['error']=str(exc)
                return dict(refused=True)
            files=sf.unpack(b['files'])
            if p.exists():
                old=e.read(p)
                if old['device']==key and old['base']==sf.manifest(files):return {}
                raise ValueError('Snapshot exists')
            if shutil.disk_usage(e.ROOT if e.ROOT.exists() else Path.home()).free<256*1024**2:raise ValueError('Server storage low')
            root=p.parent/'source'
            root.mkdir(parents=True,exist_ok=True)
            for name,data in files.items():sf.atomic(root/name,data)
            if e.inventory(root)!=sf.manifest(files):raise ValueError('Upload mismatch')
            update(dict(sid=b['sid'],device=key,label=b['label'][:80],created=time.time(),
                   machine=d.get('label','PC'),trusted=b.get('trusted') is True,base=sf.manifest(files),**fields),status='uploaded')
            d.pop('error',None)
            return {}
        item=e.read(p)
        if item['device']==key and op=='ancestor':
            t=transfer(item)
            if not t or t['state']!='pending' or not item.get('merge') or not item.get('claimed'):
                raise ValueError('No approved merge')
            return ancestor(item)
        if item['device']==key and op=='origin' and item.get('origin'):
            return dict(sid=item['origin'],base=item.get('origin_base',item['base']))
        if item['device']==key and op.startswith('step_'):return step_device(item,b)
        if item['device']!=key or item['status']!='pending':raise ValueError('Delivery unavailable')
        if op=='conflict':
            update(item,status='conflict',claimed=False,merge=False,issue=b['message'][:400])
            return {}
        if op=='ack':
            if item['after']!=b['after']:raise ValueError('Missing verification')
            now=time.time()
            if item.get('merge') and b.get('merged'):
                update(item,status='merged',resolution='Merged locally · refresh from this PC for the next change',claimed=False,merge=False,issue='')
                return {}
            update(item,status='synced',claimed=False,merge=False,finished=now,last_sync=dict(job=item.get('accepted_job','final'),finished=now))
            return {}
        if op=='download':
            import administration
            if (administration.HOME/'folder-profile.json').exists():administration.require('sync')
            flow=e.read(e.ROOT/'expert'/item['flow']/'state.json')
            job=e.locate(flow['runs'][-1])
            import controller
            info=controller.evidence(job,flow)
            if item.get('owner'):
                if (flow.get('owner_result')!=item['owner'] or item['owner']['job']!=job.name
                    or flow['phase'] not in ('accepted','accepted_unverified') or info!=flow['evidence']
                    or (flow['phase']=='accepted' and not info['passed'])):raise ValueError('Owner decision changed')
                permissions(verify_step(item,job.name,flow['digest'],item['after']))
            elif flow['phase']!='owner_review' or not info['passed']:raise ValueError('Evidence changed')
            if item['after']!=e.inventory(job/'project'):raise ValueError('Evidence changed')
            update(item,claimed=True)
            return dict(attempt=item.get('attempt',0),merge=item.get('merge',False),base=item.get('delivered',item['base']),after=item['after'],files=sf.pack({n:(job/'project'/n).read_bytes() for n in item['after']}))
        raise ValueError('Unknown action')


def selected(device_id,sid):
    item=e.read(meta(sid))
    if item['device']!=device_id:raise ValueError('Use the paired PC')
    return item


def pick(key):
    with mutex:
        if not key or time.time()-devices.get(key,{}).get('seen',0)>20:raise ValueError('Reopen with the desktop launcher')
        available(devices[key])
        devices[key].pop('error',None)
        devices[key]['pick']=True
    return {}


def finish(home,flow):
    item=e.read(home/'web.json')
    if not item.get('sid') or flow['phase']!='owner_review':return
    with mutex:
        copy=e.read(meta(item['sid']))
        job=e.locate(flow['runs'][-1])
        approval=e.read(job/'approval.json')
        if copy['flow']!=home.name or approval['digest']!=flow['digest']:raise ValueError('Wrong delivery')
        if copy.get('step',{}).get('state') in ('merged','manual','terminated'):return
        schedule(copy)
        if copy.get('step',{}).get('job')==job.name:
            update(copy,accepted_job=job.name,status='synced' if job.name in copy.get('completed',[]) else 'working')
            return
        auto=item.get('return_job')==job.name
        update(copy,status='pending' if auto else 'held',after=e.read(job/'report.json')['snapshot'])


def paths(i):
    yield meta(i['sid']).parent
    if i.get('flow'):
        home=e.ROOT/'expert'/i['flow']
        flow=e.read(home/'state.json')
        if Path(flow['repo'])!=meta(i['sid']).parent/'source':raise ValueError('Wrong workspace')
        for job in flow['runs']+flow.get('superseded',[]):
            j=e.locate(job)
            if Path(e.read(j/'proposal.json')['repository'])!=Path(flow['repo']):raise ValueError('Foreign job')
            yield j
        yield home


def size(item):
    return sum(f.stat().st_size for root in paths(item) for f in root.rglob('*') if not f.is_symlink() and f.is_file())


def summary(key,full=False):
    with mutex:
        entries=[]
        for i in records():
            row={k:i.get(k) for k in ('label','created','sid','status','machine','issue','flow','trusted')}
            row.update(mine=key==i['device'],count=len(i['base']))
            if row['mine']:
                sid,folder,when=devices.get(key,{}).get('path',(None,None,0))
                if sid==i['sid'] and time.time()-when<60:row['folder']=folder
                row.update(transfer=transfer(i),resolution=i.get('resolution'),pid=pr.pid(i),refresh_id=i.get('refresh_id'),step=i.get('step'),last_sync=i.get('last_sync'))
            if full:
                row.update(bytes=size(i),folders=[str(p) for p in paths(i)])
            entries.append(row)
        disk=shutil.disk_usage(e.ROOT if e.ROOT.exists() else Path.home())
        d=devices.get(key,{})
        return dict(approval=approval(d),entries=sorted(entries,key=lambda r:-r['created']),online=time.time()-d.get('seen',0)<20,
                    device=d.get('label'),projects=d.get('projects'),version=d.get('version'),seen=d.get('seen'),issue=d.get('error'),free=disk.free,total=disk.total)


def transfer(i):
    step=i.get('step') or {}
    checkpoint=step.get('state') in ('pending','conflict','terminated') and i['status']=='working'
    state=step.get('state') if checkpoint else i['status']
    if state not in ('pending','conflict','terminated'):return
    job=step['job'] if checkpoint else i.get('accepted_job','final')
    issue=(step if checkpoint else i).get('issue','')
    target=i['step_after'] if checkpoint else i['after']
    return dict(job=job,state=state,issue=issue,checkpoint=checkpoint,claimed=bool(i.get('claimed')),
                files=changes(i.get('delivered',i['base']),target),
                proof=e.fingerprint([i['sid'],job,state,target,issue,i.get('attempt',0),i.get('claimed')]))

def recover(i,b):
    t=transfer(i)
    if not t or b.get('proof')!=t['proof'] or b.get('confirm') is not True:
        raise ValueError('Transfer changed. Open sync details again.')
    op=b['op']
    if t['state']=='pending' and i.get('claimed'):
        raise ValueError('The companion has started delivery. Reconnect it to finish safely.')
    if op=='merge-transfer' and t['state']!='conflict':raise ValueError('No conflict')
    state='terminated' if op=='end-transfer' else 'pending'
    fields=dict(merge=op=='merge-transfer',claimed=False,attempt=i.get('attempt',0)+1,issue='')
    if t['checkpoint']:
        fields['step']=dict(i['step'],state=state,issue='')
    else:fields['status']=state
    update(i,**fields)
    return {}

def ancestor(i):
    base=i.get('delivered',i['base'])
    root=meta(i['sid']).parent/'source'
    if base!=i['base']:
        root=e.locate(i['last_sync']['job'])/'project'
    files={n:sf.safe(root,n).read_bytes() for n in base}
    if sf.manifest(files)!=base:raise ValueError('Original snapshot changed')
    return dict(files=sf.pack(files))

def manage(key,b):
    with mutex:
        i=selected(key,b['sid'])
        op=b['op']
        if op in ('merge-transfer','end-transfer','restart-transfer'):return recover(i,b)
        if op=='show-folder':
            devices[key]['show']=i['sid']
            return {}
        if i.get('step',{}).get('state') in ('pending','conflict'):
            if op=='retry-step' and i['step']['state']=='conflict':
                update(i,step=dict(i['step'],state='pending',issue=''))
                return {}
            raise ValueError('Resolve the pending transfer first')
        if op=='retry' and i['status'] in ('conflict','held'):
            update(i,status='pending',issue='')
        elif op=='clean' and i['status'] in ('synced','uploaded','discarded'):
            if b.get('confirm')!=i['sid']:raise ValueError('Confirm workspace ID')
            targets=list(paths(i))
            for root in targets:
                if root.is_symlink() or root.resolve()!=root or root.parent not in (storage(),e.ROOT/'runs',e.ROOT/'expert'):
                    raise ValueError('Invalid managed directory')
                if (root/'approval.json').exists() and not (root/'report.json').exists():raise ValueError('Active job')
            if i.get('flow'):(e.ROOT/'web/flows'/i['flow']).unlink(missing_ok=True)
            for root in reversed(targets):shutil.rmtree(root)
        elif op=='discard' and i['status']=='working' and b.get('confirm')==i['sid']:
            for root in paths(i):
                if (root/'approval.json').exists() and not (root/'report.json').exists():raise ValueError('Active job')
                if (root/'report.json').exists() and e.read(root/'report.json')['status']=='owner_review':
                    raise ValueError('Unsynced work protected')
            update(i,status='discarded')
        else:raise ValueError('Protected workspace')
        return {}

def changes(base,after):
    return dict(created=sorted(after.keys()-base.keys()),deleted=sorted(base.keys()-after.keys()),
                modified=sorted(n for n in base.keys() & after.keys() if base[n]!=after[n]))


def verify_step(item,jid,digest,after):
    job=e.locate(jid)
    m=e.read(job/'proposal.json')
    if (jid not in e.read(e.ROOT/'expert'/item['flow']/'state.json')['runs'] or m['id']!=jid
        or m['plan'].get('snapshot')!=item['sid'] or Path(m['repository'])!=meta(item['sid']).parent/'source'
        or e.fingerprint(m)!=digest or e.read(job/'approval.json')['digest']!=digest
        or e.inventory(job/'project')!=after):
        raise ValueError('Snapshot or approval changed')
    e.changed_files(m['plan'],m['files'],after)
    base=item.get('delivered',item['base'])
    diff=changes(base,after)
    for k,a in [('created','create'),('modified','edit'),('deleted','remove')]:
        if not set(diff[k])<=set(m['plan'][a]):raise ValueError('New scope would revert prior changes')
    return diff


def schedule(item):
    if item['status']!='working' or item.get('step',{}).get('state') in ('pending','conflict','terminated','merged','manual'):return
    home=e.ROOT/'expert'/item['flow']
    if (home/'frozen.json').exists() or (home/'stopping').exists():return
    grants=e.read(home/'web.json').get('step_grants',{})
    for jid,digest in grants.items():
        if jid in item.get('completed',[]):continue
        job=e.locate(jid)
        marker=job/'developed.json'
        if not marker.exists():
            if (job/'report.json').exists():continue
            return
        after=e.read(marker)
        diff=verify_step(item,jid,digest,after)
        update(item,step=dict(job=jid,digest=digest,state='pending',**diff),step_after=after)
        return


def permissions(diff):
    import administration
    administration.require('sync',*[p for k,p in [('created','create'),('modified','modify'),('deleted','delete')] if diff[k]])


def request_step(key,home,flow,b):
    with mutex:
        i=selected(key,e.read(home/'web.json')['sid'])
        jid=flow['runs'][-1]
        job=e.locate(jid)
        if (b.get('consent') is not True or i['flow']!=home.name or i['status']!='working'
            or b.get('digest')!=flow['digest'] or not (job/'report.json').exists()
            or jid in i.get('completed',[]) or i.get('step',{}).get('state') in ('pending','conflict','terminated','manual','merged')):
            raise ValueError('Review the current attempt first')
        import controller
        controller.evidence(job,flow)
        after=e.inventory(job/'project')
        if e.fingerprint(after)!=b.get('snapshot'):raise ValueError('Refresh the changes')
        diff=verify_step(i,jid,flow['digest'],after)
        permissions(diff)
        update(i,step=dict(job=jid,digest=flow['digest'],state='pending',**diff),step_after=after)
        return {}


def step_device(i,b):
    s=i['step']
    if s['state']!='pending' or b['job']!=s['job']:raise ValueError('Stale checkpoint')
    after=i['step_after']
    if b['op']=='step_conflict':
        update(i,claimed=False,merge=False,step=dict(s,state='conflict',issue=b['message'][:400]))
    elif b['op']=='step_download':
        diff=verify_step(i,s['job'],s['digest'],after)
        permissions(diff)
        root=e.locate(s['job'])/'project'
        update(i,claimed=True)
        return dict(attempt=i.get('attempt',0),merge=i.get('merge',False),base=i.get('delivered',i['base']),after=after,files=sf.pack({n:sf.safe(root,n).read_bytes() for n in after}))
    elif b['op']=='step_ack' and after==b['after']:
        if i.get('merge') and b.get('merged'):
            update(i,step=dict(s,state='merged',issue=''),merge=False,claimed=False,issue='',
                   resolution='Merged locally · refresh from this PC for the next change',
                   completed=i.get('completed',[])+[s['job']])
            return {}
        done=dict(s,state='synced',finished=time.time(),issue='')
        update(i,claimed=False,merge=False,issue='',step=done,delivered=after,completed=i.get('completed',[])+[s['job']],last_sync=done,
               status='synced' if i.get('accepted_job')==s['job'] else 'working')
    else:raise ValueError('Invalid checkpoint acknowledgement')
    return {}
