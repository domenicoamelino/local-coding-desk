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
import recovery, acceptance


def candidates(files,goal):
    import re
    words=set(re.findall(r'[a-z0-9]+',goal.lower()))
    def score(name):
        base=Path(name).stem.lower()
        return (name.lower() in goal.lower(),len(words.intersection(re.findall(r'[a-z0-9]+',base))),
                base in ('app','styles','main','index'),-len(name))
    return sorted((n for n in files if Path(n).suffix.lower() in
        ('.html','.css','.js','.mjs','.tsx','.jsx','.ts') and not Path(n).stem.lower().startswith('test')),
        key=score,reverse=True)[:6]


def answer(home,flow,text,digest,preview):
    if flow['phase']!='question' or digest!=flow['packet']:raise ValueError('Question changed. Refresh first.')
    if not isinstance(text,str) or not 1<=len(text.strip())<=600:raise ValueError('Enter 1 to 600 characters.')
    old=read_packet(home,flow,len(flow['replies'])-1)
    if e.fingerprint(old)!=digest or e.revision(flow['repo'])!=flow['revision'] or e.foundation.snapshot(flow['cfg'])['fingerprint']!=flow['profile']:
        raise ValueError('The request, source or policy changed. Start a fresh request.')
    question=flow['replies'][-1]['result']['message']
    history=flow.setdefault('answers',[])
    if len(history)>=2 or len(flow['replies'])+(old['phase']=='plan')>=2+flow['cfg']['expert']['max_reviews']:
        raise ValueError('Decision budget reached. Start a new request.')
    if any(x['question'].strip().casefold()==question.strip().casefold() for x in history):
        raise ValueError('Repeated question. Start a revised request.')
    history.append(dict(question=question,answer=text.strip()))
    packet_data=packet(flow,old['evidence'])
    flow.update(packet=e.fingerprint(packet_data),phase=packet_data['phase'])
    path=home/('request-'+str(len(flow['replies']))+'.json')
    expert.prompt(packet_data,desk=True)
    if path.exists():raise ValueError('Existing continuation. Refresh first.')
    e.save(path,packet_data)
    try:
        import brief_budget
        brief_budget.require(preview(home,flow)['text'])
        e.save(home/'state.json',flow)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def read_packet(home,flow,index):
    if index==0 and flow.get('initial_revision'):
        return e.read(home/('draft-'+flow['initial_revision']+'.json'))
    return e.read(home/('request-'+str(index)+'.json'))


def packet(flow, evidence=None):
    spec=flow['spec']
    brief=dict(goal=spec['prompt'],edit=spec['edit'],requirements=spec['baseline']['requirements'],
               checks=[{k:s[k] for k in ('action','selector','expected','property','requirement','value','dx','dy') if k in s}
                       for s in spec['assertions']])
    if 'snapshot' in spec:
        brief.update(files=spec['files'],create=spec['create'],remove=spec['remove'],new_layout=spec['redesign'])
        if not evidence and not spec['edit']:
            brief.pop('edit')
            brief['candidates']=candidates(spec['files'],spec['prompt'])
            if e.snapshot_repo(flow['repo']):brief['layout_hints']=recovery.hints(flow['repo'],spec['files'])
    if flow.get('functional'):
        if evidence:brief['checks']=spec['assertions']
        elif flow.get('discovery'):brief['controls']=flow['discovery']
    if flow.get('answers'):brief['clarifications']=flow['answers']
    if evidence:brief['instruction']=flow['instruction']
    return dict(phase='review' if evidence else 'plan',brief=brief,evidence=evidence,
                expert=flow['cfg']['expert'],role=e.sha(expert.ROLE.read_text(encoding='utf-8').encode()),
                nonce=secrets.token_hex(12))


def publish(home, flow, evidence=None):
    p=packet(flow,evidence)
    expert.prompt(p,desk=True)
    flow.update(packet=e.fingerprint(p),phase=p['phase'])
    path=home/('request-'+str(len(flow['replies']))+'.json')
    with path.open('x') as out:json.dump(p,out)
    print(path)


def start(repo,spec,config):
    cfg=e.foundation.load(config)
    if cfg['expert']['provider']!='codex_interactive':raise ValueError('ChatGPT provider required')
    pending=e.read(spec)
    if e.snapshot_repo(repo):
        files=sorted(e.inventory(repo))
        pending=dict(files=files,snapshot=repo.parent.name,prompt=pending['prompt'],edit=[],remove=[],create=[],
                     redesign=pending['redesign'] or 'index.html' not in files,assertions=[],baseline={'requirements':[]})
    else:e.check_plan(pending)
    flow=dict(cfg=cfg,spec=pending,repo=str(repo.resolve()),replies=[],runs=[],seen=[],
              revision=e.revision(repo),
              profile=e.foundation.snapshot(cfg)['fingerprint'])
    if pending.get('snapshot') and spec.name=='plan.json' and (spec.parent/'functional').exists():
        flow['functional']=True
        if (spec.parent/'discover').exists():flow['discovery']=acceptance.discover(repo.resolve())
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
    if decision in ('fix_test','retest'):
        try:acceptance.recheck(home,flow,result)
        except (ValueError,TypeError,KeyError):
            flow['phase']='blocked'
        return
    if more and len(flow['replies'])>=2+flow['cfg']['expert']['max_reviews']:
        flow['phase']='stalled'
    elif more:
        if flow['phase']!='review' or decision not in ('revise','question','blocked'):
            raise ValueError('Use only for an evidence request')
        publish(home,flow,geometry(flow) if more=='geometry' else supplement(flow))
    elif decision=='accept' and flow.get('functional') and flow['evidence'].get('owner_visual_pending'):
        flow['phase']='blocked'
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
        if 'snapshot' in flow['spec'] and decision=='plan':
            import copy
            c=copy.deepcopy(result.get('contract',{}))
            if 'visual' in c:flow['spec']['visual']=c.pop('visual')
            if flow.get('functional') and 'visual' not in flow['spec']:raise ValueError('Missing visual regions')
            e.foundation.keys(c,'edit create remove requirements assertions')
            flow['spec'].update(edit=c['edit'],create=c['create'],remove=c['remove'],
                baseline={'requirements':c['requirements']},assertions=c['assertions'])
            e.check_plan(flow['spec'])
        resume=flow.get('resume_from') if decision=='revise' else None
        if resume:
            if flow.get('resize_probe'):resume=dict(resume,probe=flow['resize_probe'])
            steps=flow['evidence'].get('proposed_checks')
            if steps:
                flow['spec']['assertions']=steps
                resume=dict(resume,probe=flow['resize_probe'])
        if flow.get('functional') and decision=='revise':
            if not resume or flow['spec']['remove']:
                flow['phase']='blocked'
                return
            dev,setup=acceptance.totals(flow)
            if min(dev,setup)<10:
                flow['phase']='stalled'
                return
            resume=dict(resume,dev_seconds=dev,overhead_seconds=setup)
        flow['instruction']=result['message']
        spec=dict(flow['spec'],prompt=flow['spec']['prompt']+'\nExpert guidance (advisory only, within the original scope): '+flow['instruction'])
        if resume:
            spec['prompt']+='\nContinue from the preserved edits. Keep working behavior. Validate every original requirement.'
        if flow.get('answers'):
            spec['prompt']+='\nOwner clarifications within approved scope: '+json.dumps([x['answer'] for x in flow['answers']],ensure_ascii=False)
        if (home/'web.json').is_file():
            guidance=e.read(home/'web.json').get('roles',{}).get('developer')
            if guidance:spec['prompt']+='\nDeveloper role guidance (advisory only): '+guidance
        specfile=home/('build-'+str(len(flow['runs']))+'.json')
        e.save(specfile,spec)
        e.save(home/'profile.json',flow['cfg'])
        repo=Path(flow['repo'])
        if e.revision(repo)!=flow['revision']:
            raise ValueError('HEAD changed')
        job=e.create(repo,specfile,home/'profile.json',**({'recovery':resume} if resume else {}))
        flow.pop('resume_from',None)
        flow['runs'].append(job.name)
        flow['digest']=e.fingerprint(e.read(job/'proposal.json'))
        flow['phase']='owner_approval'
    print(result)


def static_summary(job):
    from html.parser import HTMLParser
    import re
    class Inspect(HTMLParser):
        def handle_starttag(self,tag,attrs):
            tags.add(tag)
            attributes.update(k for k,v in attrs)
    tags=set()
    attributes=set()
    page=(job/'project/index.html').read_text(encoding='utf-8-sig',errors='replace')
    Inspect().feed(page)
    return dict(inline_style_block='style' in tags,script_tag='script' in tags,
        resource_attributes=bool(attributes.intersection({'href','src','srcset','data','poster','action'})),
        resource_references=bool(re.search(r'(?i)@import|url *[(]|https?:|@font-face|http-equiv',page)),
        inline_handlers=any(k.startswith('on') for k in attributes))


def evidence(job,flow):
    meta=e.read(job/'proposal.json')
    report=e.read(job/'report.json')
    if (e.fingerprint(meta)!=flow['digest'] or meta['revision']!=flow['revision'] or
        report['id']!=job.name or report.get('revision')!=flow['revision'] or
        e.read(job/'approval.json')['digest']!=flow['digest']):
        raise ValueError('Approval or revision mismatch')
    after=e.inventory(job/'project')
    changed=[] if after==meta['files'] and report['status'] in ('blocked','interrupted') else e.changed_files(meta['plan'],meta['files'],after)
    if report.get('snapshot',after)!=after:
        raise ValueError('Workspace changed')
    files=sorted((job/'evidence/runs').glob('*/result.json'))
    browser=e.read(files[-1]) if len(files)>1 else {}
    baseline=browser.get('baseline') or {}
    checks=[s.get('pass') is True for s in browser.get('steps',[]) if s['action'] in ('check','restore','compare','compareState')]
    passed=bool(changed and report['status']=='owner_review' and report.get('receipt') is True
        and report.get('snapshot')==after and report.get('tests')=='passed' and e.receipt_valid(job,after)
        and browser.get('status')=='passed' and checks and all(checks) and baseline and not baseline['changes']
        and baseline['diff']['percent']<=baseline['maxChangedPercent'])
    stages=[json.loads(line)['stage'] for line in (job/'events.jsonl').read_text().splitlines()]
    stage=next((x for x in reversed(stages) if x in ('baseline','developer','syntax','verify','waiting','blocked','provider_error')),'unknown')
    extra={}
    if 'visual' in meta['plan']:
        extra=dict(scenarios=acceptance.summary(browser),visual=baseline.get('diff',{}).get('unexpected'),browser_status=browser.get('status'),issues=browser.get('issues',[])[:4])
        extra['functional_pass']=bool(changed and report.get('tests')=='passed' and browser.get('status')=='passed' and extra['scenarios'] and all(x['checked'] and not x['failed'] for x in extra['scenarios']))
        extra['owner_visual_pending']=bool(report.get('visual_pending'))
    return dict(last_stage=stage,passed=passed,changed=changed,**extra,
                **({'verified_geometry':e.read(job/'resize.json')} if (job/'resize.json').exists() else {}),
                **({'html_scan':static_summary(job)} if set(after)=={'index.html'} and 'snapshot' in meta['plan'] else {}),syntax_and_tests=report.get('tests')=='passed',
                visual_receipt=bool(report.get('receipt')),assertions=checks,
                initial_pixel_difference_percent=baseline.get('diff',{}).get('percent'),
                initial_style_changes=len(baseline['changes']) if baseline and not meta['plan'].get('redesign') else None)


def collect(home,flow,measure=False):
    if flow['phase']!='owner_approval':raise ValueError('No pending Build')
    job=e.locate(flow['runs'][-1])
    info=evidence(job,flow)
    if flow.get('functional') or (not info['passed'] and e.fingerprint(info) not in flow['seen']):
        flow.pop('resume_from',None)
        if flow.get('functional'):
            if info['changed']:
                flow['resume_from']=dict(id=job.name,snapshot=e.fingerprint(e.inventory(job/'project')),digest=flow['digest'])
            if not info['passed']:info['classification']='browser' if info['browser_status'] else 'incomplete'
        else:recovery.diagnose(job,flow,info)
    key=e.fingerprint(info)
    flow['evidence']=info
    if key in flow['seen'] and not info['passed']:
        flow['phase']='stalled'
    else:
        flow['seen'].append(key)
        flow.pop('geometry',None)
        flow.pop('supplemented',None)
        if measure and info['passed'] and not flow.get('functional'):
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
