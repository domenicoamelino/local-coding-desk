"""Bounded recovery. Evidence is advisory until a fresh, approved Build passes."""
import copy
import json
import re
import subprocess
import tempfile
from pathlib import Path
import engine as e

SIMPLE=re.compile(r'[.#][a-zA-Z_][a-zA-Z0-9_-]{0,80}')

def classify(result,stage):
    if stage in ('baseline','waiting','provider_error','blocked','start','unknown'):return 'infrastructure'
    if stage=='syntax':return 'implementation'
    if stage=='developer':return 'developer interruption'
    issues=result.get('issues',[])
    if 'page-error' in issues:return 'implementation'
    if any(x in issues for x in ('selector-or-visibility','invalid-test')):return 'check mismatch suspected'
    if not result or 'infrastructure' in issues:return 'infrastructure'
    return 'implementation or assertion mismatch'


def hints(repo,files):
    """Only public selector names and literal widths, never code or page text."""
    names=set()
    widths=set()
    for name in sorted(files):
        if not name.endswith(('.html','.js','.css')):continue
        text=e.sf.safe(Path(repo),name).read_bytes()[:250000].decode('utf8','ignore')
        for label in re.findall(r'\.([a-zA-Z_-]{2,45})\s*[{,]|class=["\x27]([a-zA-Z_-]{2,45})',text):
            token=''.join(label)
            if re.search('head|column|row|name|label|resize|divider|splitter|handle|sidebar',token,re.I):
                names.add('.'+token)
        widths.update(re.findall(r'(?:grid-template-columns:|--[\w-]*width[:,])\s*(\d{2,4}px)',text))
    return dict(observed_selectors=sorted(names)[:16],possible_widths=sorted(widths)[:6])


def candidate(plan,job):
    steps=plan['assertions']
    if [x['action'] for x in steps]!=['drag','check','drag','check']:return
    a,b,c,d=steps
    if not (a.get('dx',0)>0 and a['dx']==-c.get('dx',0) and not a.get('dy') and not c.get('dy')
            and b['property']==d['property']=='width' and a['selector']==c['selector'] and b['selector']==d['selector']
            and SIMPLE.fullmatch(a['selector'])):return
    if not all(re.fullmatch(r'\d+px',x['expected']) for x in (b,d)):return
    if int(b['expected'][:-2])-int(d['expected'][:-2])!=a['dx']:return
    for p in sorted((job/'browser/runs').glob('*/result.json'),reverse=True):
        report=e.read(p)
        if report['status']!='passed':continue
        rows=report['steps']
        if [x.get('action') for x in rows]!=['drag','check','drag','check']:continue
        h,w,j,v=rows
        if not (h.get('selector')==j.get('selector') and w.get('selector')==v.get('selector')
                and w.get('property')==v.get('property')=='width' and w.get('pass') and v.get('pass')):continue
        if all(SIMPLE.fullmatch(x['selector']) for x in (h,w)):
            return dict(handle=h['selector'],column=w['selector'],dx=a['dx'],original=a['selector'])


def measure(job,meta,probe):
    if meta['image']!=e.image():raise ValueError('Runtime changed')
    script=Path(__file__).with_name('resize.cjs').read_text()
    with tempfile.TemporaryDirectory(dir=job) as tmp:
        args=e.box(job,meta,'measure',['node','-e',script,json.dumps(probe)])
        args[args.index(meta['image']):args.index(meta['image'])]=['--mount',f'type=bind,src={tmp},dst=/out']
        result=json.loads(e.command(*args))
        dest=job/'evidence/runs'/'resize-preview'
        dest.mkdir(exist_ok=True)
        for src,target in [('before','before'),('expanded','after'),('restored','original')]:
            path=Path(tmp)/(src+'.png')
            if path.is_symlink() or path.stat().st_size>8000000:raise ValueError('Invalid preview')
            e.sf.atomic(dest/(target+'.png'),path.read_bytes())
    return result


def meets(data,dx):
    a,b,c=data['samples']
    return bool(b['width']==a['width']+dx and c['width']==a['width'] and a['rows']>0
                and all(x['aligned'] and x['rows']==a['rows'] and x['label'] for x in (a,b,c))
                and b['label']>a['label'] and c['label']==a['label'])


def corrected(plan,probe,data):
    if data['originalMatches']!=0 or not data['samples'][0]['rows'] or not data['samples'][0]['label']:return
    steps=copy.deepcopy(plan['assertions'])
    a,b,c=data['samples']
    if b['width']-a['width']!=probe['dx'] or a['width']!=c['width']:return
    for i in (0,2):
        steps[i]['selector']=probe['handle']
        steps[i+1].update(selector=probe['column'],expected=str(data['samples'][i//2+1]['width'])+'px')
    e.check_plan(dict(plan,assertions=steps))
    return steps


def diagnose(job,flow,info):
    meta=e.read(job/'proposal.json')
    files=sorted((job/'evidence/runs').glob('*/result.json'))
    failed=e.read(files[-1]) if len(files)>1 else {}
    info['classification']=classify(failed,info['last_stage'])
    bad=next((x for x in failed.get('steps',[]) if x.get('pass') is False),None)
    if (job/'resize.json').exists():
        info['classification']='implementation'
        info['measurement']=e.read(job/'resize.json')
        info['label_and_alignment_passed']=False
    if bad:info['failed_step']=dict(action=bad.get('action'),category=bad.get('category'))
    current=e.inventory(job/'project')
    if info['changed'] and set(current)==set(meta['files']) and not meta['plan'].get('create') and not meta['plan'].get('remove'):
        flow['resume_from']=dict(id=job.name,snapshot=e.fingerprint(current),digest=flow['digest'])
    probe=candidate(meta['plan'],job) if info['last_stage']=='verify' and 'snapshot' in meta['plan'] else None
    if probe:
        try:data=measure(job,meta,probe)
        except (ValueError,OSError,subprocess.SubprocessError):
            info['probe']='Measurement unavailable. No automatic adjustment.'
            return
        info['measurement']=data
        a,b,_=data['samples']
        if a['label'] and b['label'] and 0<b['label']-a['label']<probe['dx']:
            gain=b['label']-a['label']
            info['label_note']=f"Long labels gained only {gain}px on a {probe['dx']}px drag. Check for a cap on usable text space."
        steps=corrected(meta['plan'],probe,data)
        if not steps and meta.get('recovery',{}).get('probe'):
            info['classification']='implementation'
            info['label_and_alignment_passed']=meets(data,probe['dx'])
        if steps:
            info['classification']='check mismatch'
            info['proposed_checks']=steps
            info['label_and_alignment_passed']=meets(data,probe['dx'])
            if not info['label_and_alignment_passed']:info['classification']+=' and functional gap'
            flow['resize_probe']=probe


def restore(job,meta):
    parent=meta['recovery']
    prior=e.locate(parent['id'])
    before=e.read(prior/'proposal.json')
    if (e.fingerprint(before)!=parent['digest'] or e.read(prior/'approval.json')['digest']!=parent['digest']
        or before['files']!=meta['files'] or before['revision']!=meta['revision']
        or not (prior/'report.json').exists()):
        raise ValueError('Unverified parent')
    source=prior/'project'
    current=e.inventory(source)
    if e.fingerprint(current)!=parent['snapshot'] or (set(current)!=set(meta['files']) and ('visual' not in meta['plan'] or meta['plan']['remove'])):
        raise ValueError('Prior implementation changed')
    changed=e.changed_files(meta['plan'],meta['files'],current)
    for n in changed:
        (job/'project'/n).parent.mkdir(parents=True,exist_ok=True)
        e.sf.atomic(job/'project'/n,e.sf.safe(source,n).read_bytes())
    if e.inventory(job/'project')!=current:raise ValueError('Copy changed')
