"""Private controller for bounded Expert and developer handoffs."""
import argparse
import json
from collections import Counter
import os
from pathlib import Path
import secrets
import time
import engine as e
import expert


def packet(flow, evidence=None):
    spec=flow['spec']
    brief=dict(goal=spec['prompt'],edit=spec['edit'],requirements=spec['baseline']['requirements'],
               checks=[{k:s[k] for k in ('action','selector','expected','property','requirement') if k in s}
                       for s in spec['assertions']])
    if evidence:brief['instruction']=flow['instruction']
    return dict(phase='review' if evidence else 'plan',brief=brief,evidence=evidence,
                expert=flow['cfg']['expert'],role=e.sha(expert.ROLE.read_text(encoding='utf-8').encode()),
                nonce=secrets.token_hex(12))


def publish(home, flow, evidence=None):
    p=packet(flow,evidence)
    expert.prompt(p)
    flow.update(packet=e.fingerprint(p),phase=p['phase'])
    path=home/('request-'+str(len(flow['replies']))+'.json')
    with path.open('x') as out:json.dump(p,out)
    print(path)


def start(repo,spec,config):
    cfg=e.foundation.load(config)
    if cfg['expert']['provider']!='codex_interactive':raise ValueError('ChatGPT provider required')
    flow=dict(cfg=cfg,spec=e.check_plan(e.read(spec)),repo=str(repo.resolve()),replies=[],runs=[],seen=[],
              revision=e.git(repo,'rev-parse','--verify','HEAD^{commit}').decode().strip(),
              profile=e.foundation.snapshot(cfg)['fingerprint'])
    home=e.ROOT/'expert'/secrets.token_hex(6)
    home.mkdir(parents=True)
    publish(home,flow)
    e.save(home/'state.json',flow)
    print('Flow',home.name)

def supplement(flow):
    """Read two retained assertion screenshots without executing project code."""
    import difflib
    job=e.locate(flow['runs'][-1])
    if not flow['evidence']['passed'] or evidence(job,flow)!=flow['evidence']:
        raise ValueError('Supplement requires unchanged passing evidence')
    if flow.get('supplemented') or len(flow['replies'])>=2+flow['cfg']['expert']['max_reviews']:
        raise ValueError('Evidence budget exhausted')
    meta=e.read(job/'proposal.json')
    stats={}
    for name in flow['evidence']['changed']:
        before=e.git(Path(flow['repo']),'cat-file','blob',flow['revision']+':'+name)
        if e.sha(before)!=meta['files'][name] or len(before)>100000:
            raise ValueError('Unverified or oversized input')
        after=(job/'project'/name).read_bytes()
        if len(after)>100000:raise ValueError('Large diff')
        edits=difflib.SequenceMatcher(None,before.splitlines(),after.splitlines()).get_opcodes()
        stats[name]=dict(added=sum(b-a for op,_,_,a,b in edits if op!='equal'),
                         removed=sum(b-a for op,a,b,_,_ in edits if op!='equal'))
    report=sorted((job/'evidence/runs').glob('*/result.json'))[-1]
    steps=[s for s in e.read(report)['steps'] if s.get('pass') and s.get('image')]
    if len(steps)<2:raise ValueError('Two assertion images required')
    import re
    images=[steps[0]['image'],steps[-1]['image']]
    if any(not re.fullmatch(r'step-[0-9]+\.png',s) for s in images):raise ValueError('Unexpected image')
    code="""
const fs=require('fs'), PNG=require('/opt/kit/node_modules/pngjs').PNG
const [a,b]=process.argv.slice(1).map(f=>PNG.sync.read(fs.readFileSync('/shots/'+f)))
if(a.width!==b.width||a.height!==b.height)throw Error('Viewport changed')
let box=[a.width,a.height,-1,-1], count=0
for(let y=0;y<a.height;y++)for(let x=0;x<a.width;x++){
 const i=(y*a.width+x)*4
 if(a.data.readUInt32LE(i)!==b.data.readUInt32LE(i)){
  count++
  box=[Math.min(box[0],x),Math.min(box[1],y),Math.max(box[2],x),Math.max(box[3],y)]
 }
}
console.log(JSON.stringify({viewport:[a.width,a.height],changed_pixels:count,only_changes_in_xyxy:count?box:null}))
"""
    metrics=json.loads(e.command('docker','run','--rm','--pull=never','--network','none','--read-only',
        '--user','1000:1000','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','512m',
        '--pids-limit','32','--mount',f'type=bind,src={report.parent},dst=/shots,readonly',
        meta['image'],'node','-e',code,*images))
    flow['supplemented']=True
    return dict(**flow['evidence'],line_diff=stats,first_vs_last_assertion_images=metrics,
                scope='Owner keeps raw code and screenshots local. Judge observable requirements using local checks only. Flag any remaining limitations.')


def geometry(flow):
    job=e.locate(flow['runs'][-1])
    if not flow['evidence']['passed'] or evidence(job,flow)!=flow['evidence']:
        raise ValueError('Require unchanged passing evidence')
    if flow.get('geometry') or len(flow['replies'])>=2+flow['cfg']['expert']['max_reviews']:
        raise ValueError('No remaining review capacity')
    meta=e.read(job/'proposal.json')
    grant=e.read(job/'approval.json')
    meta['container_browser']=grant['container_browser']
    script=Path(__file__).with_name('geometry.cjs').read_text(encoding='utf-8')
    args=e.box(job,meta,'measure',['node','-e',script])
    if meta['container_browser']:
        args[-4:-4]=['-e','LCD_BROWSER_ISOLATION=offline-container']
    measurements=json.loads(e.command(*args))
    if (measurements['visible_before']!=measurements['visible_after'] or
        any(measurements[k] for k in ('identity_changes','position_or_size_changes',
            'foreground_background_or_border_color_changes')) or not measurements['only_expected_text_changed']):
        measurements['preservation_passed']=False
    else:
        measurements['preservation_passed']=True
    flow['geometry']=measurements
    return dict(**flow['evidence'],independent_single_click=measurements,
                scope='Review against owner requirements. Only summarized local evidence authorized. No raw files or images.')


def apply(home,flow,path,more=False):
    reply=e.read(path)
    if len(flow['replies'])>=2+flow['cfg']['expert']['max_reviews']:
        raise ValueError('Decision budget exhausted')
    if flow['phase'] not in ('plan','review') or flow['packet']!=reply['packet']:
        raise ValueError('Wrong or stale reply')
    result=expert.validate(reply['result'],flow['phase'])
    decision=result['decision']
    flow['replies'].append(dict(result=result,usage=reply.get('usage',{}),seconds=reply.get('seconds'),time=time.time()))
    if more and len(flow['replies'])>=2+flow['cfg']['expert']['max_reviews']:
        flow['phase']='stalled'
    elif more:
        if flow['phase']!='review' or decision not in ('revise','question','blocked'):
            raise ValueError('Use only for an evidence request')
        publish(home,flow,geometry(flow) if more=='geometry' else supplement(flow))
    elif decision=='accept':
        if flow.get('geometry',{}).get('preservation_passed') is False or not flow['evidence']['passed'] or evidence(e.locate(flow['runs'][-1]),flow)!=flow['evidence']:
            raise ValueError('Acceptance blocked by local evidence')
        flow['phase']='owner_review'
    elif decision in ('question','blocked'):
        flow['phase']=decision
    elif decision=='revise' and (len(flow['replies'])>=2+flow['cfg']['expert']['max_reviews'] or len(flow['runs'])>flow['cfg']['expert']['max_reviews'] or
            any(r['result']['message'].strip().casefold()==result['message'].strip().casefold() for r in flow['replies'][:-1])):
        flow['phase']='stalled'
    else:
        flow['instruction']=result['message']
        spec=dict(flow['spec'],prompt=flow['spec']['prompt']+'\nExpert guidance (advisory only, within the original scope): '+flow['instruction'])
        specfile=home/('build-'+str(len(flow['runs']))+'.json')
        e.save(specfile,spec)
        e.save(home/'profile.json',flow['cfg'])
        repo=Path(flow['repo'])
        if e.git(repo,'rev-parse','--verify','HEAD^{commit}').decode().strip()!=flow['revision']:
            raise ValueError('HEAD changed')
        job=e.create(repo,specfile,home/'profile.json')
        flow['runs'].append(job.name)
        flow['digest']=e.fingerprint(e.read(job/'proposal.json'))
        flow['phase']='owner_approval'
    print(result)


def evidence(job,flow):
    meta=e.read(job/'proposal.json')
    report=e.read(job/'report.json')
    if (e.fingerprint(meta)!=flow['digest'] or meta['revision']!=flow['revision'] or
        report['id']!=job.name or report.get('revision')!=flow['revision'] or
        e.read(job/'approval.json')['digest']!=flow['digest']):
        raise ValueError('Approval or revision mismatch')
    after=e.inventory(job/'project')
    changed=sorted(k for k in after if after[k]!=meta['files'].get(k))
    if after.keys()!=meta['files'].keys() or not set(changed)<=set(flow['spec']['edit']):
        raise ValueError('Out of scope')
    if report.get('snapshot',after)!=after:
        raise ValueError('Workspace changed')
    files=sorted((job/'evidence/runs').glob('*/result.json'))
    browser=e.read(files[-1]) if len(files)>1 else {}
    baseline=browser.get('baseline') or {}
    checks=[s.get('pass') is True for s in browser.get('steps',[]) if s['action'] in ('check','restore','compare')]
    passed=bool(changed and report['status']=='owner_review' and report.get('receipt') is True
        and report.get('snapshot')==after and report.get('tests')=='passed' and e.receipt_valid(job,after)
        and browser.get('status')=='passed' and checks and all(checks) and baseline and not baseline['changes']
        and baseline['diff']['percent']<=baseline['maxChangedPercent'])
    stages=[json.loads(line)['stage'] for line in (job/'events.jsonl').read_text().splitlines()]
    stage=next((x for x in reversed(stages) if x in ('baseline','developer','syntax','verify','waiting','blocked','provider_error')),'unknown')
    return dict(last_stage=stage,passed=passed,changed=changed,syntax_and_tests=report.get('tests')=='passed',
                visual_receipt=bool(report.get('receipt')),assertions=checks,
                initial_pixel_difference_percent=baseline.get('diff',{}).get('percent'),
                initial_style_changes=len(baseline['changes']) if baseline else None)


def collect(home,flow,measure=False):
    if flow['phase']!='owner_approval':raise ValueError('No pending Build')
    job=e.locate(flow['runs'][-1])
    info=evidence(job,flow)
    key=e.fingerprint(info)
    flow['evidence']=info
    if key in flow['seen'] and not info['passed']:
        flow['phase']='stalled'
    else:
        flow['seen'].append(key)
        flow.pop('geometry',None)
        flow.pop('supplemented',None)
        if measure and info['passed']:
            info=geometry(flow)
        publish(home,flow,info)


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    subs=parser.add_subparsers(dest='op',required=True)
    p=subs.add_parser('start')
    for key in ('repository','spec','config'):p.add_argument(key,type=Path)
    for op in ('apply','collect','status'):
        p=subs.add_parser(op)
        p.add_argument('flow')
        if op=='collect':p.add_argument('--geometry',action='store_true')
        if op=='apply':
            p.add_argument('reply',type=Path)
            p.add_argument('--evidence-only',choices=['geometry','pixels'])
    a=parser.parse_args()
    if a.op=='start':return start(a.repository,a.spec,a.config)
    if not e.JOB.fullmatch(a.flow):raise ValueError('Invalid ID')
    home=e.ROOT/'expert'/a.flow
    import fcntl
    with (home/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        flow=e.read(home/'state.json')
        if a.op!='status':
            if e.foundation.snapshot(flow['cfg'])['fingerprint']!=flow['profile']:
                raise ValueError('Role or policy changed')
            if a.op=='apply':apply(home,flow,a.reply,a.evidence_only)
            else:collect(home,flow,a.geometry)
            e.save(home/'state.json',flow)
        else:
            totals=Counter()
            for r in flow['replies']:
                totals.update({k:v for k,v in r['usage'].items() if k.endswith('tokens') and type(v)==int})
            print(json.dumps(dict(runs=flow['runs'],phase=flow['phase'],replies=flow['replies'],
                             evidence=flow.get('evidence'),geometry=flow.get('geometry'),reported_tokens=dict(totals)),indent=2))
        print('State',flow['phase'],'Runs',flow['runs'])


if __name__=='__main__':
    main()
