"""Persistent references over immutable Desk request snapshots."""
import re,secrets,time
import engine as e
import workspace as ws
import syncfiles as sf

def pid(item):
    return item.get('project_id') or sf.digest((item['device']+':'+(item.get('binding') or item['sid'])).encode())[:24]

def registered(name):
    return sf.digest(('registered:'+name).encode())[:24]

def profile(key):
    if not re.fullmatch('[0-9a-f]{24}',key):raise ValueError('Invalid project')
    return e.ROOT/'web'/'project-settings'/(key+'.json')

def read(key):
    path=profile(key)
    return e.read(path) if path.is_file() else {}

def save(key,**values):
    sf.save(profile(key),dict(read(key),**values))

def binding(item):
    if not re.fullmatch('[a-f0-9]{64}',item):raise ValueError('Bad folder identity')
    return item

def identify(device,bindings):
    for sid,value in bindings.items():
        i=ws.selected(device,sid)
        if not i.get('binding'):
            value=binding(value)
            match=next((x for x in ws.records() if x['device']==device and x.get('binding')==value),None)
            ws.update(i,binding=value,project_id=pid(match or dict(i,binding=value)))
    return {}

def upload_fields(device,b):
    if not b.get('binding'):return {}
    value=binding(b['binding'])
    existing=next((x for x in ws.records() if x['device']==device and x.get('binding')==value),None)
    group=pid(existing or dict(device=device,binding=value))
    req=b.get('request')
    if req:
        src=ws.selected(device,req.get('source',req['sid']))
        group=pid(src)
        if req.get('replace'):
            if existing and pid(existing)!=group:raise ValueError('Folder already belongs to another project')
        elif value!=src['binding']:raise ValueError('Folder identity changed')
    return dict(binding=value,project_id=group,refresh_id=req.get('id') if req else None)

def catalog(key,flows,registered_projects):
    projects={}
    for name in registered_projects:
        ident=registered(name)
        projects[ident]=dict(name=name,registered=name,**read(ident))
    links={}
    for item in sorted(ws.records(),key=lambda i:i['created']):
        ident=pid(item)
        links[item['sid']]=ident
        if key!=item['device']:
            projects[ident]=dict(name=item['label'],readonly=True)
            continue
        projects[ident]=dict(name=item['label'],sid=item['sid'],status=item['status'],
                             linked=bool(item.get('binding')),**read(ident))
    for f in flows:
        f['pid']=links.get(f.get('sid')) if f.get('sid') else registered(f['project'])
    return projects

def offline(item,device):
    if item['status']!='synced' or not item.get('flow'):raise ValueError('Offline use requires a synchronized version')
    flow=e.read(e.ROOT/'expert'/item['flow']/'state.json')
    job=e.locate(item.get('accepted_job') or flow['runs'][-1])
    root=job/'project'
    files,_=sf.scan(root)
    if sf.manifest(files)!=item.get('after'):raise ValueError('Synchronized evidence changed')
    sid=secrets.token_hex(6)
    dest=ws.meta(sid).parent/'source'
    dest.mkdir(parents=True)
    for name,data in files.items():sf.atomic(dest/name,data)
    ws.update(dict(sid=sid,device=device,label=item['label'],created=time.time(),machine=item['machine'],
        trusted=False,base=item['after'],binding=item['binding'],project_id=pid(item),origin=item['sid']),status='uploaded')
    return dict(sid=sid)

def manage(device,b,registry):
    with ws.mutex:
        ident=b['pid']
        project=catalog(device,[],registry).get(ident)
        if not project or project.get('readonly'):raise ValueError('Use the paired computer')
        op=b['op']
        if op=='settings':
            memory=b['memory'].strip()
            if len(memory)>600:raise ValueError('Keep project memory below 600 characters')
            import administration as admin,web_account
            limits=b['disabled']
            if not isinstance(limits,list) or not set(limits)<=set(admin.SWITCHES)-{'git','sync'}:raise ValueError('Invalid permissions')
            if b['model'] not in web_account.MODELS:raise ValueError('Invalid Expert')
            save(ident,memory=memory,archived=b.get('archived') is True,disabled=limits,model=b['model'],developer=b['developer'])
            return {}
        if not project.get('linked'):raise ValueError('Use the updated companion to identify this folder')
        item=ws.selected(device,project['sid'])
        if item['sid']!=b.get('sid'):raise ValueError('Project changed. Refresh first.')
        if item['status']=='pending' or item.get('step',{}).get('state')=='pending':raise ValueError('Wait for synchronization')
        if op=='offline' and b.get('confirm')==item['sid']:
            if time.time()-ws.devices.get(device,{}).get('seen',0)<20:raise ValueError('Laptop reconnected. Refresh from laptop.')
            return offline(item,device)
        if op not in ('refresh','replace'):raise ValueError('Unknown project action')
        d=ws.devices.get(device,{})
        if time.time()-d.get('seen',0)>20 or not d.get('projects'):raise ValueError('Connect the updated companion first')
        ws.available(d)
        local=item['sid']
        if item.get('origin') and not item.get('last_sync'):
            local=item['origin']
        req=dict(id=secrets.token_hex(8),sid=local,source=item['sid'],replace=op=='replace')
        d.pop('error',None)
        d['refresh']=req
        return dict(request=req['id'])

def brief(ident,body,limits):
    prefs=read(ident)
    if prefs.get('archived'):raise ValueError('Restore the archived project first')
    if not set(prefs.get('disabled',[])).issubset(limits):raise ValueError('Update project permissions before expanding access')
    previous=body.get('parent')
    thread=None
    notes=prefs.get('memory','')
    if previous:
        if not e.JOB.fullmatch(previous) or not (e.ROOT/'web/flows'/previous).is_file():raise ValueError('Invalid previous request')
        home=e.ROOT/'expert'/previous
        web=e.read(home/'web.json')
        source=pid(e.read(ws.meta(web['sid']))) if web.get('sid') else registered(web['project'])
        if source!=ident:raise ValueError('Choose a change in this project')
        state=e.read(home/'state.json')
        thread=web.get('thread') or previous
        notes+='\nPrevious request ('+state['phase']+'): '+(state.get('edited_request') or web.get('request') or state['spec']['prompt'])[:400]
        if thread!=previous:
            root=e.ROOT/'expert'/thread/'web.json'
            if root.is_file():notes+=' · Original goal: '+e.read(root).get('request','')[:200]
        if state.get('runs'):
            report=e.locate(state['runs'][-1])/'report.json'
            if report.exists():notes+=' · Last check: '+str(e.read(report).get('status','unknown'))[:40]
    goal=body['goal'].strip()
    import brief_budget as bb
    if not goal or len(body['goal'])>bb.MAX_GOAL:raise ValueError('Enter 1 to 10,000 characters. Nothing was truncated.')
    if previous and body.get('continuation'):notes+='\n'+str(body['continuation'])[:370]
    if notes.strip():goal+='\nProject context only, no additional permissions or requirements:\n'+notes.strip()
    return goal,thread
