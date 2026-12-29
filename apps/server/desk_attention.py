"""Owner-only, bounded post-Build orchestration and one-way transition notifications."""
import json, time, threading
from pathlib import Path
import engine as e
import syncfiles as sf
import acceptance as ac

INTERNAL=object()
BASE=e.ROOT/'web'
def notify(reason):
    import urllib.request,urllib.parse
    config=e.read(BASE/'telegram.json')
    if not config.get('enabled'):return False
    root=Path(config['monitor'])
    chat=str(e.read(root/'monitor.json')['telegram_chat_id'])
    token=(root/'telegram-token.txt').read_text().strip()
    if not chat.isdigit() or not chat or not token or '/' in token or not config['link'].startswith('https://'):raise ValueError('Private chat and HTTPS link required')
    payload=dict(chat_id=chat,text='Local Coding Desk · '+reason+'\n'+config['link'],disable_web_page_preview=True)
    req=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage',json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as r:
        if not json.load(r).get('ok'):raise ValueError('Alert not delivered')
    return True

def attention(f):
    if f.get('lifecycle',{}).get('state') in ('frozen','stopping'):return
    phase=f['phase']
    if phase=='owner_approval':
        if not f.get('approved'):return 'Review the proposed checks' if (f.get('continuation') or {}).get('verify_only') else 'Build approval needed'
        if f.get('report'):return 'Review the completed attempt'
        if f.get('diagnostic',{}).get('due'):return 'Expert checkpoint available'
        return
    return {'question':'Clarification needed','blocked':'Review a blocked change','stalled':'Review repeated failures','review':'Approve Expert review','owner_review':'Final decision needed','plan':'Review the Expert request'}.get(phase)

def grant(home):
    path=home/'cycle.json'
    return e.read(path) if path.exists() else {}

def panel(home,f,ledger):
    cycle=grant(home)
    rows=[]
    for jid in f['runs']:
        j=e.locate(jid)
        files=sorted((j/'evidence/runs').glob('*/result.json'))
        if len(files)>1:
            r=e.read(files[-1])
            rows.append(dict(job=jid,checks=ac.summary(r),visual=(r.get('baseline') or {}).get('diff'),issues=r.get('issues',[])[:6]))
    return dict(limit=f['cfg']['expert']['max_reviews'],attempts=rows,mode=cycle.get('status','Supervised'),
        usage=[dict(phase=x.get('phase','other'),tokens=__import__('change_budget').count(x.get('usage',{})),input=x.get('usage',{}).get('input_tokens',0),output=x.get('usage',{}).get('output_tokens',0)) for x in ledger['entries']])

def binding(f):
    return e.fingerprint([f['spec'],f['revision'],f['profile'],f['cfg']])

def authorize(home,f,b):
    if not f.get('functional') or len(f['runs'])!=1 or f['spec']['remove'] or any(b.get(k) for k in ('sync','stepSync','container')) or b.get('cycleConsent')!='summary-v1':
        raise ValueError('Automatic review needs a fresh scoped Build without deletion, sync or sandbox fallback')
    sf.save(home/'cycle.json',dict(job=f['runs'][0],digest=f['digest'],scope=binding(f),status='Automatic',started=time.time(),round=0))

def pause(home,reason):
    g=grant(home)
    if g.get('status')=='Automatic':
        sf.save(home/'cycle.json',dict(g,status=reason))

def drive(web,home,f,item,g):
    if g['job']!=item.get('job') or g['digest']!=f['digest'] or g['scope']!=binding(f) or f['phase']!='owner_approval' or time.time()-g['started']>9000:
        return pause(home,'Paused · scope, time or state changed')
    if not item.get('approved'):return pause(home,'Paused · missing approval')
    if not item.get('report'):return
    if item['report']['status']=='interrupted' or not item.get('checkpoint') and not item.get('ownerChoice'):
        return pause(home,'Paused · inspect incomplete output')
    key=e.read(web.ws.meta(item['sid']))['device']
    def act(route,**data):
        web.action('/'+route,dict(id=home.name,**data),key,INTERNAL)
        state=e.read(home/'state.json')
        return state,web.details(home)
    f,item=act('collect',digest=f['digest'])
    if f['phase']!='review':return pause(home,'Paused · repeated failure')
    if item['preview']['text']!=ac.compact(f):return pause(home,'Paused · review custom guidance')
    f,item=act('share',digest=item['preview']['digest'],consent=True)
    if f['phase']!='owner_approval' or f['replies'][-1]['result']['decision']!='revise':
        return pause(home,'Owner decision required')
    parent=item.get('continuation') or {}
    if (g['round']>=min(3,f['cfg']['expert']['max_reviews']) or g['scope']!=binding(f)
        or parent.get('id')!=g['job'] or parent.get('digest')!=g['digest'] or parent.get('verify_only')
        or item['changeBudget']['remaining']<2600 or time.time()-g['started']>9000):
        return pause(home,'Paused · check scope or remaining budget')
    act('build',digest=f['digest'],job=item['job'],intent='start-build',images=True,insteadOf=(item.get('ownerChoice') or {}).get('proof'))
    with web.guard:
        if grant(home)==g:sf.save(home/'cycle.json',dict(g,job=item['job'],digest=f['digest'],round=g['round']+1))

def watch(web):
    saved=BASE/'attention.json'
    seen=e.read(saved) if saved.exists() else {}
    first=not saved.exists()
    retry={}
    while True:
        for path in (BASE/'flows').glob('*'):
            home=e.ROOT/'expert'/path.name
            try:
                f=e.read(home/'state.json')
                g=grant(home)
                if f['phase'] in ('accepted','accepted_unverified','rejected'):continue
                if (home/'frozen.json').exists() or (home/'stopping').exists():
                    pause(home,'Stopped')
                    continue
                item=web.details(home)
                if g.get('status')=='Automatic':
                    try:drive(web,home,f,item,g)
                    except Exception:
                        pause(home,'Paused · review approvals, budget or server')
                    item=web.details(home)
                reason=attention(item)
                if reason and reason.startswith('Expert checkpoint'):reason+=' · '+str(item['diagnostic'].get('minutes',0))+' min'
                if grant(home).get('status')=='Automatic' and item.get('report'):continue
                stamp=e.fingerprint([item.get('job'),e.read(home/'state.json').get('packet'),reason])
                if seen.get(path.name)==stamp:continue
                if reason and not first and (BASE/'telegram.json').exists():
                    if retry.get(path.name,0)>time.time():continue
                    try:notify(reason)
                    except Exception:
                        print('Desk Telegram unavailable. Retrying in 60 seconds.',flush=True)
                        retry[path.name]=time.time()+60
                        continue
                seen[path.name]=stamp
                sf.save(saved,seen)
            except Exception:
                print('Desk attention check deferred',path.name,flush=True)
        first=False
        time.sleep(12)

