"""Opt-in, disposable OpenCode team. Agents write only through OpenCode."""
from pathlib import Path
import os,json,http.server,threading,subprocess,tempfile,sys,re
import desk,peers_runtime,coordination,engineering
from activity import Activity
from connection import gateway

def rule(action,resource='*',effect='allow'):
    return dict(action=action,resource=resource,effect=effect)

def profile(port,probe=False,folder=False):
    cfg=desk.profile(port,'Review')
    cfg['default_agent']='tech-lead'
    common=[rule('*','*','deny'),rule('read'),rule('glob'),rule('grep')]
    for ext in desk.IMAGES:common.append(rule('read','*.'+ext,'deny'))
    if probe:common.append(rule('shell','node --check label.js'))
    if not probe:
        for pattern in ('node --check *','node --test','node --test *','node tools/check.mjs','npm test','npm run test','npm run build','python -m unittest','python -m unittest *','python -m pytest','python -m pytest *'):
            common.append(rule('shell',pattern,'ask'))
    def agent(name,mode,extra):
        return dict(mode=mode,description='Tech Lead for planning, delegation and validation' if mode=='primary' else 'Developer for one focused implementation and test assignment',
                    system=(desk.base/(name+'.md')).read_text('utf-8-sig'),permissions=common+extra)
    allowed=[rule('edit',f) for f in ('label.js','label.txt')] if probe else [rule('edit','*','allow' if folder else 'ask')]
    for path in ('opencode.*','**/opencode.*','.opencode/**','**/.opencode/**','.git/**','**/.git/**','.env*','**/.env*','AGENTS.md','**/AGENTS.md'):
        allowed.append(rule('edit',path,'deny'))
    cfg['agents']={'tech-lead':agent('Tech-Lead','primary',[rule('question'),rule('subagent','developer')]+allowed),
                   'developer':agent('Developer','subagent',allowed)}
    return cfg

def session(project,probe=False,check=False,folder=False,grants=None):
    if grants and (probe or check or not folder or grants.root!=project.resolve()):raise ValueError('Wrong session scope')
    with gateway() as port,http.server.ThreadingHTTPServer(('127.0.0.1',0),desk.Quiet) as s:
        if not check:
            import gemma_context
            peers_runtime.admit(gemma_context.check(port))
        s.project_root=project;s.gateway_port=port;s.gate=threading.Lock();s.calls=0
        s.activity=Activity(project,'Peers')
        s.peers=Peers(project,s.activity,probe)
        if not check:s.peers.journal=engineering.Journal(project,folder)
        env=peers_runtime.environment()
        for k in ('CONFIG','DATA','CACHE','STATE'):env['XDG_'+k+'_HOME']=str(desk.STATE/k.lower())
        cfg=project/'opencode.json'
        config=profile(s.server_port,probe,folder)
        if not check:
            s.peers.journal.checks=[x['resource'] for x in config['agents']['tech-lead']['permissions'] if x['action']=='shell' and x['effect']!='deny']
            s.peers.journal.record('permissions',dict(available_checks=s.peers.journal.checks))
            if grants:
                s.peers.journal.grants=grants
                s.peers.journal.record('permissions',grants.describe())
        with cfg.open('x') as out:json.dump(config,out)
        threading.Thread(target=s.serve_forever,daemon=True).start()
        print('Activity',s.activity.path,flush=True)
        live=None
        try:
            if not check:
                import traffic
                live=traffic.Traffic(project,s.peers.watch,folder)
                live.journal=s.peers.journal
                if grants:live.mode='Autonomous'
                url=live.start()
                if not probe:
                    try:os.startfile(url)
                    except OSError:print('Open Agent Traffic manually using the printed URL.')
            if check:subprocess.run([desk.EXE,'debug','agents'],cwd=project,env=env,check=True)
            elif probe:
                with (project.parent/'events.jsonl').open('xb') as f:
                    subprocess.run([desk.EXE,'run','--format','json','--agent','tech-lead','--model','local/'+desk.model,'Change the greeting to Hello in the application and its example. Please implement and verify.'],cwd=project,env=env,stdout=f,timeout=600,check=True)
            else:
                import peers_supervisor as sup
                with sup.service(project,env) as (url,client,api,password):
                    bridge=sup.Bridge(live,api,password)
                    from workflow import Workflow
                    flow=Workflow(live,bridge,api,password)
                    flow.start()
                    try:subprocess.run([desk.EXE,'--server',url],cwd=project,env=client,check=True)
                    finally:flow.close();bridge.close()
        finally:
            s.shutdown();cfg.unlink(missing_ok=True);s.activity.log('closed')
            if live:
                try:live.journal.refresh()
                finally:live.close()
            print('Requests',s.calls,'Copy',project)

def start(probe=False,check=False):
    desk.WORK.mkdir(exist_ok=True)
    folder=False;grants=None
    if not probe:
        src=desk.choose('Choose trusted project for a new two-agent copy')
        if not src:return
        src=src.resolve(strict=True)
        if src in (Path.home(),Path(src.anchor),desk.base) or src in desk.WORK.parents or desk.WORK in src.parents or src==desk.WORK:raise ValueError('Choose a project folder')
    project=Path(tempfile.mkdtemp(dir=desk.WORK,prefix='peers-'))/'project'
    project.mkdir()
    print('Disposable copy',project,flush=True)
    if probe:
        (project/'label.js').write_text('const greeting = "Hi";\nconsole.log(greeting);\n')
        (project/'label.txt').write_text('Hi\n')
        (project/'AGENTS.md').write_text('Check JavaScript syntax with node --check label.js. The example is the expected output.\n')
    else:
        inventory=desk.snapshot(src,project)
        if not inventory:raise ValueError('No supported files')
        print('START authorizes Tech Lead and Developer edits across this copy for this session. ASK keeps individual edit prompts.')
        print('AUTO authorizes the same folder edits plus checks you select next. Other commands still require review or are denied.')
        print('Only use trusted code. Transfer to the original always requires separate approval.')
        choice=input('Share project excerpts with local Gemma? Type AUTO, START or ASK, otherwise Enter to cancel: ').strip().upper()
        if choice not in ('AUTO','START','ASK'):return
        folder=choice!='ASK'
        if choice=='AUTO':
            import autonomous
            grants=autonomous.choose(project,inventory)
            if not grants:
                print('No checks selected. Launch cancelled. Use START for edits only.')
                return
    session(project,probe,check,folder,grants)
    if not probe and input('Type REVIEW to compare with the original, otherwise press Enter to keep only the copy: ')=='REVIEW':
        desk.apply_changes(src,project,inventory)

class Peers:
    def __init__(self,project,log,probe):
        self.journal=None
        self.watch=coordination.Watch(log)
        self.root=project.resolve();self.log=log;self.probe=probe
        self.snap={}
    def path(self,name):
        rel=Path(name)
        if rel.is_absolute():rel=rel.relative_to(self.root)
        if rel.anchor or '..' in rel.parts or ':' in str(rel) or desk.kind(rel)!='text':raise ValueError('Unsafe patch path')
        p=self.root/rel
        if p.resolve()!=p or not desk.safe(p) or p.stat().st_size>65536:raise ValueError('Invalid patch target')
        return p
    def before(self,p,data):
        from recovery import results
        bridge=getattr(self.watch,'bridge',None)
        if bridge and (not bridge.ready.wait(9) or bridge.hold or bridge.dead):
            return coordination.answer('BLOCKED · Supervisor paused, stopped or unavailable. Check Agent Traffic before continuing.')
        if self.journal:
            self.journal.refresh()
            if self.watch.blocks and self.journal.rows:
                row=self.journal.rows[-1]
                if row['role']=='Tech Lead' and row['tool'] in ('edit','write') and row['status']=='completed':
                    self.watch.notice('Takeover edit recorded','Verify the resulting changes before continuing.')
                    self.watch.blocks=0;self.watch.failed_assignment=''
        if getattr(self,'forced_block',None):
            key=self.forced_block;self.forced_block=None
            return self.watch.handoff('Three failed tool operations. '+(engineering.compact(self.journal.report(),1400) if self.journal else ''),key)
        history=data['messages']
        last=history[-1]
        ids={c['id']:c['function']['name'] for m in history for c in m.get('tool_calls',[])}
        records=results(self.root,ids)
        call=last.get('tool_call_id')
        state=records.get(call,{})
        if last['role']=='tool' and ids.get(call)=='subagent' and state.get('metadata',{}).get('status')=='running' and state.get('status')=='completed':
            self.watch.last_count=0
            if self.watch.traffic:self.watch.traffic.count=0
            self.log.log('waiting',agent='developer')
            text='**Waiting for Developer** · '+str(state['input'].get('description','Current action'))[:150]+'\n\nOpenCode will return the report here for Tech Lead review.'
            return dict(done=True,model=desk.model,message=dict(content=text))
        p['tools']=[t for t in p.get('tools',[]) if t['function']['name'] in ('glob','grep','read','edit','write','shell','question','subagent')]
        self.role='tech-lead' if any(t['function']['name']=='subagent' for t in p['tools']) else ('developer' if any(t['function']['name']=='edit' for t in p['tools']) else 'system')
        if self.journal and self.role=='tech-lead' and last['role']=='user' and '<background-result' not in str(last.get('content')) and not str(last.get('content')).startswith(('Supervisor recovery for this existing request.', 'Owner guidance for this existing request.')):
            self.journal.record('requirements',engineering.compact(last.get('content'),5000))
        early=self.watch.before(self.role,p,history,ids,records)
        if early:return early
        self.verified=[v for k,v in records.items() if ids.get(k)=='shell' and v.get('status')=='completed']
        self.denied=[v for k,v in records.items() if ids.get(k)=='shell' and v.get('status')=='error']
        self.ranges={}
        for key,v in records.items():
            if ids.get(key)!='read' or v.get('status')!='completed':continue
            try:
                file=self.path(v['input']['path'])
                lines=file.read_text('utf8').splitlines()
                known=set()
                for part in v.get('content',[]):
                    for row in part.get('text','').splitlines():
                        hit=re.match(r'(\d+): (.*)',row)
                        if hit and 1<=int(hit[1])<=len(lines) and lines[int(hit[1])-1]==hit[2]:known.add(int(hit[1]))
                self.ranges[file]=known
            except (OSError,ValueError,KeyError):pass
        tools={x['function']['name']:x for x in p.get('tools',[])}

        self.snap={}
        previous=[]
        for m in p['messages']:
            if m['role']=='user':previous.clear()
            for c in m.get('tool_calls',[]):
                f=c['function']
                previous.append(json.dumps(f,sort_keys=True))
                if f['name']=='read' and 'edit' in tools:
                    try:
                        path=self.path(f['arguments']['path'])
                        if self.ranges.get(path):self.snap[path]=path.read_bytes()
                    except (OSError,ValueError,KeyError):pass
        import lead_reads
        lead_reads.prepare(self,p,history,ids,records)
        guarded_read=self.role=='tech-lead' and self.journal and previous and json.loads(previous[-1]).get('name')=='read'
        if not guarded_read and not (self.role=='developer' and self.watch.last_count) and len(previous)>=2 and previous[-1]==previous[-2]:
            if len(previous)>=3 and previous[-1]==previous[-3]:raise ValueError('Repeated identical calls')
            p['messages'].append(dict(role='system',content='Repeated operation detected. Change strategy or report the blocker now.'))
        if 'edit' in tools and self.snap:
            props=dict(path=dict(type='string'),start=dict(type='integer'),end=dict(type='integer'),replacement=dict(type='string'))
            p['tools'].append(dict(type='function',function=dict(name='patch_lines',description='Replace inclusive 1-based lines start through end in a file just read. Supply full replacement lines without a trailing newline. Preserves surrounding text. Uses project edit permissions.',parameters=dict(type='object',properties=props,required=list(props)))))
        if self.journal:engineering.context(self,p)
        self.can_refresh='read' in tools
        if self.role=='tech-lead' and getattr(bridge,'workflow',None):bridge.workflow.inject(p)
        if self.probe:print('Available',[x['function']['name'] for x in p['tools']],flush=True)
        p['options']['temperature']=0.35
    def after(self,raw):
        calls=raw.get('tool_calls') or []
        fn=calls[0]['function'] if len(calls)==1 else {}
        name=fn.get('name')
        args=fn.get('arguments',{})
        try:return self._after(raw)
        except ValueError as exc:
            flow=getattr(getattr(self.watch,'bridge',None),'workflow',None)
            if not flow or not getattr(self,'can_refresh',False) or name not in ('patch_lines','insert_before','insert_after','shell_edit','apply_patch'):raise
            if str(exc) not in ('Read selected lines first','Stale patch','Ambiguous range','Invalid patch range','Hunk does not match verified source','Invalid insertion point','Invalid range'):raise
            path=args.get('path')
            coordination.guard_path(self.root,path)
            if not self.path(path).is_file():raise
            line=args.get('start',args.get('line',1))
            if type(line)!=int:raise
            with flow.lock:
                if flow.bridge.hold or flow.bridge.dead or not flow.charge('stale'):raise
                flow.save('Working','','Rejected '+name+' from '+self.role+' '+str(exc)+'. Refreshing '+path)
            fn.update(name='read',arguments=dict(path=path,offset=max(1,line-10),limit=60))
            self.log.log('proposed',agent=self.role,tool='read')
    def _after(self,raw):
        bridge=getattr(self.watch,'bridge',None)
        if bridge and (bridge.hold or bridge.dead):
            raw.clear();raw['content']='Execution suspended by Supervisor.'
            return
        if '<background-result' in (raw.get('content') or ''):raise ValueError('Unexpected generated child report')
        if not raw.get('tool_calls') and raw.get('content','').startswith(('**Waiting for Developer**','BLOCKED ·')):return
        if not raw.get('tool_calls') and getattr(self,'role',None) and (self.denied or self.verified) and not raw.get('content','').startswith('**Waiting'):
            passed=sum(v.get('metadata',{}).get('exit')==0 for v in self.verified)
            raw['content']=(raw.get('content') or '')+f'\n\nOpenCode · {self.role} · {passed} commands exited 0 · {len(self.denied)+len(self.verified)-passed} blocked, failed or unconfirmed.'
        if self.journal and getattr(self,'role',None) and raw.get('content'):
            if self.role=='tech-lead' and getattr(bridge,'workflow',None):bridge.workflow.report(raw['content'])
            self.journal.record('decisions',dict(role=self.role,summary=engineering.compact(raw['content'],2000)))
        for c in raw.get('tool_calls') or []:
            f=c['function']
            if self.journal:
                if f['name']=='subagent':
                    self.journal.proposals.clear()
                    self.journal.capture('before assignment')
                    self.journal.record('assignments',f['arguments'])
                if f['name'] in ('write','edit','patch_lines','shell_edit','apply_patch','insert_before','insert_after','restore_checkpoint'):
                    self.journal.record('decisions',dict(role=self.role,method=f['name'],path=f['arguments'].get('path')))
                    if self.role=='tech-lead':
                        self.watch.notice('Tech Lead direct edit proposed',f['name']+' · '+str(f['arguments'].get('path')))
                engineering.convert(self,f)
            if f['name'] in ('write','edit','patch_lines'):coordination.guard_path(self.root,f['arguments'].get('path'))
            self.log.log('proposed',agent=self.role,tool=f['name'])
            if self.probe:print('Tool',f['name'],str(f['arguments'])[:220],flush=True)
            if f['name']=='subagent':
                if f['arguments'].get('agent')!='developer':raise ValueError('Invalid delegation')
                f['arguments'].setdefault('description','Developer assignment')
            if f['name']!='patch_lines':continue
            a=f['arguments'];path=self.path(a['path']);old=self.snap.get(path)
            if old is None:raise ValueError('Read selected lines first')
            if path.read_bytes()!=old:raise ValueError('Stale patch')
            lines=old.decode('utf8').splitlines(keepends=True)
            i,j=a['start'],a['end']
            if not (1<=i<=j<=len(lines) and j-i<150):raise ValueError('Invalid patch range')
            if not set(range(i,j+1))<=self.ranges[path]:raise ValueError('Read selected lines first')
            repl=a['replacement'].replace('\r\n','\n').removesuffix('\n')
            newline='\r\n' if b'\r\n' in old else '\n'
            before=''.join(lines[i-1:j])
            after=repl.replace('\n',newline)+(newline if repl and before.endswith('\n') else '')
            result=''.join(lines[:i-1])+after+''.join(lines[j:])
            if not desk.allowed(result.encode()):raise ValueError('Unsupported text')
            if i>1:before=lines[i-2]+before;after=lines[i-2]+after
            if j<len(lines):before+=lines[j];after+=lines[j]
            if not before.strip() or old.decode().count(before)!=1:raise ValueError('Ambiguous range')
            f.update(name='edit',arguments=dict(path=a['path'],oldString=before,newString=after))
if __name__=='__main__':
    try:start('--probe' in sys.argv,'--check' in sys.argv)
    except (peers_runtime.AdmissionError,RuntimeError,ValueError) as e:raise SystemExit(str(e))

