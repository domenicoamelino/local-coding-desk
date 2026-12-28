"""Owner decisions bind to one completed, approved job and its exact output."""
import time
from pathlib import Path
import engine as e
import workspace as ws
import controller as c


def candidate(home,f):
    if not f['runs'] or f.get('owner_result') or f['phase'] not in ('owner_approval','review','question','blocked','stalled'):return
    if f['phase']=='review' and (home/(f['packet']+'.sent')).exists():return
    jobs=f['runs'][:]
    draft=None
    j=e.locate(jobs[-1])
    if not (j/'report.json').exists():
        if len(jobs)<2 or (j/'approval.json').exists() or f['phase']!='owner_approval':return
        draft=jobs.pop()
        j=e.locate(jobs[-1])
    if not (j/'report.json').exists():return
    m=e.read(j/'proposal.json')
    digest=e.fingerprint(m)
    if not draft and digest!=f['digest']:return
    view=dict(f,runs=jobs,digest=digest)
    evidence=c.evidence(j,view)
    if not evidence['changed']:return
    report=e.read(j/'report.json')
    after=e.inventory(j/'project')
    sid=e.read(home/'web.json')['sid']
    pair=e.read(ws.meta(sid))
    if pair['flow']!=home.name or pair['status']!='working':return
    diff=ws.verify_step(pair,j.name,digest,after)
    passed=bool(evidence['passed'] and report['status']=='owner_review' and
                f.get('geometry',{}).get('preservation_passed') is not False)
    proof=e.fingerprint([f,j.name,digest,after,evidence,diff,passed])
    return dict(visualPending=bool(report.get('visual_pending')),job=j.name,draft=draft,proof=proof,passed=passed,changed=evidence['changed'],
                measurements=evidence.get('verified_geometry'),diff=diff,
                can_change=not m['plan'].get('create') and not m['plan'].get('remove')
                    and len(jobs)<1+f['cfg']['expert']['max_reviews'],
                can_review=f['phase']!='review' and len(f['replies'])<2+f['cfg']['expert']['max_reviews'])


def decide(home,f,key,b):
    # Caller holds the web guard and workflow lock. Recheck before any transition.
    with ws.mutex:
        if e.read(home/'state.json')!=f:raise ValueError('Workflow changed')
        a=candidate(home,f)
        if not a or b.get('proof')!=a['proof'] or b.get('confirm') is not True:
            raise ValueError('Refresh and confirm the exact implementation')
        op=b['decision']
        sid=e.read(home/'web.json')['sid']
        pair=ws.selected(key,sid)
        ws.schedule(pair)
        if pair.get('step',{}).get('state') in ('pending','conflict'):
            raise ValueError('Finish the pending transfer first')
        job=e.locate(a['job'])
        m=e.read(job/'proposal.json')
        if a['draft']:f.setdefault('superseded',[]).append(f['runs'].pop())
        f['digest']=e.fingerprint(m)
        f['evidence']=c.evidence(job,f)
        after=e.inventory(job/'project')
        if e.fingerprint([e.read(home/'state.json'),job.name,f['digest'],after,f['evidence'],a['diff'],a['passed']])!=a['proof']:
            raise ValueError('Output changed')
        audit=dict(job=job.name,decision=op,time=time.time(),passed=a['passed'],proof=a['proof'],withdrawn=a['draft'])
        f.setdefault('owner_history',[]).append(audit)
        if op=='accept':
            if pair.get('step',{}).get('state') in ('merged','manual','terminated'):
                raise ValueError('Local merge or stopped transfer. Start a new change from the current laptop folder.')
            if a.get('visualPending'):
                if b.get('visualReviewed') is not True:raise ValueError('Review the local screenshots first')
                audit['visualReviewed']=True
            if b.get('sync') is not True:raise ValueError('Confirm laptop transfer')
            if not a['passed'] and b.get('unverified') is not True:raise ValueError('Acknowledge failed verification')
            ws.permissions(a['diff'])
            f.update(phase='accepted' if a['passed'] else 'accepted_unverified',owner_result=audit)
        elif op=='reject':
            f.update(phase='rejected',owner_result=audit)
        elif op=='review' and a['can_review']:
            c.publish(home,f,f['evidence'])
        elif op=='change' and a['can_change']:
            note=b.get('note','').strip()
            if not note or len(note)>600:raise ValueError('Enter up to 600 characters')
            parent=dict(id=job.name,digest=f['digest'],snapshot=e.fingerprint(after))
            probe=m.get('recovery',{}).get('probe') or f.get('resize_probe')
            if probe:parent['probe']=probe
            plan=dict(m['plan'],prompt=f['spec']['prompt']+'\nOwner correction within existing scope. Preserve working changes. '+note)
            repo=Path(f['repo'])
            if e.revision(repo)!=f['revision']:raise ValueError('Source changed')
            spec=home/('owner-'+a['proof']+'.json')
            e.save(spec,plan)
            new=e.create(repo,spec,home/'profile.json',recovery=parent)
            f['runs'].append(new.name)
            f.update(digest=e.fingerprint(e.read(new/'proposal.json')),phase='owner_approval',instruction=note)
            f.pop('resume_from',None)
        else:raise ValueError('Action unavailable or review limit reached')
        if a['draft']:
            draft=e.locate(a['draft'])
            if (draft/'approval.json').exists():raise ValueError('Draft already started')
            (draft/'withdrawn').touch()
        e.save(home/'state.json',f)
        if op=='accept':
            ws.update(pair,status='pending',after=after,accepted_job=job.name,owner=audit,issue='')
        elif op=='reject':
            ws.update(pair,status='discarded',owner=audit)
        return {}
