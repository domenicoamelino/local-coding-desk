"""Independent watchdog. Receives only control and inference metadata over a private pipe."""
import os,time,json,threading,subprocess,re,secrets,base64,http.client,multiprocessing,hashlib,sqlite3
from pathlib import Path
from contextlib import contextmanager
import traffic,desk

@contextmanager
def service(project,env):
    password=secrets.token_urlsafe(32)
    env=dict(env,OPENCODE_SERVER_PASSWORD=password,OPENCODE_SERVER_USERNAME='opencode')
    proc=subprocess.Popen([desk.EXE,'serve','--hostname','127.0.0.1','--port','0'],cwd=project,env=env,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        timer=threading.Timer(30,lambda:proc.terminate() if proc.poll() is None else None)
        timer.start()
        try:line=proc.stdout.readline().decode()
        finally:timer.cancel()
        m=re.search(r'http://127\.0\.0\.1:(\d+)',line)
        if not m:raise RuntimeError('Private OpenCode service unavailable')
        def drain():
            for _ in proc.stdout:pass
        threading.Thread(target=drain,daemon=True).start()
        port=int(m[1])
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=4)
        try:
            c.request('GET','/api/session')
            if c.getresponse().status!=401:raise RuntimeError('OpenCode authentication unavailable')
        finally:c.close()
        yield m[0],env,port,password
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait()

def interrupt(port,password,sid):
    if not re.fullmatch('ses_[a-zA-Z0-9]+',sid):raise ValueError('Invalid session')
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
    try:
        auth=base64.b64encode(('opencode:'+password).encode()).decode()
        c.request('POST','/api/session/'+sid+'/interrupt',b'{}',{'Content-Type':'application/json','Authorization':'Basic '+auth})
        r=c.getresponse()
        return r.status==200 and json.load(r).get('interrupted') is True
    finally:c.close()

def fingerprint(project,cache):
    found={}
    for folder,dirs,files in os.walk(project):
        dirs[:]=[d for d in dirs if not d.startswith('.') and d!='node_modules' and desk.safe(Path(folder)/d)]
        for name in files:
            p=Path(folder)/name
            if name.startswith('.') or name=='opencode.json' or not desk.safe(p) or p.is_symlink():continue
            st=p.stat()
            if st.st_size>1048576:continue
            key=p.relative_to(project).as_posix()
            tag=(st.st_mtime_ns,st.st_size)
            if cache.get(key,(None,))[0]!=tag:cache[key]=(tag,hashlib.sha256(p.read_bytes()).hexdigest())
            found[key]=cache[key][1]
    return found

def decide(active,quiet,age,approval,cfg,prefill=False):
    if approval:return 'Approval or tool pending'
    if active and prefill and quiet<cfg['first_token_seconds']+15:
        return 'Waiting for first token' if quiet<cfg['first_token_seconds'] else 'Checking inference timeout'
    if active=='tech-lead' and quiet<cfg['stall_seconds']+15:
        if quiet>=cfg['stall_seconds']:return 'Checking inference timeout'
        if quiet>=cfg['quiet_seconds']:return 'Quiet generation'
        if age>=cfg['progress_seconds']:return 'Progress review'
        return 'Monitoring'
    if active and quiet>=cfg['stall_seconds']:return 'Stalled generation'
    if active and quiet>=cfg['quiet_seconds']:return 'Quiet generation'
    if age>=cfg['progress_seconds']:return 'Progress review'
    return 'Monitoring'

def busy(agents):
    return [x for x in agents if x[2] and (not x[3] or x[2]>x[3])]

def worker(pipe,root,port,password,cfg):
    from peers_power import Awake
    with Awake() as power:
        return supervise(pipe,root,port,password,cfg,power)

def supervise(pipe,root,port,password,cfg,power):
    cache={};base=fingerprint(root,cache);prev=base;seen=set()
    last=tick=time.monotonic();state={};action=None;alert='';owner=None;handled=None
    heartbeat=0
    def emit(kind,detail):
        with (root.parent/'supervisor.jsonl').open('a',encoding='utf8') as f:
            f.write(json.dumps(dict(time=time.time(),event=kind,detail=detail))+'\n')
        pipe.send(('event',kind,detail))
    pipe.send(('ready',))
    while True:
        try:
            if pipe.poll(.5):
                msg=pipe.recv()
                if msg is None:return
                if msg[0]=='action':action=msg[1:]
                else:state=msg[1]
            now=time.monotonic()
            if action is None and now-tick<2:continue
            tick=now
            agents,events=traffic.records(root)
            active=busy(agents)
            old_power=power.status
            power.update(bool(active or state.get('role')))
            if old_power!=power.status:emit('Windows power',power.status)
            dev=[x for x in active if x[1]]
            focus=dev or active
            if focus and owner!=focus[-1][0]:
                last=now;owner=focus[-1][0];seen.clear()
            pending=any(e['status'] in ('running','pending') and e['tool'] in ('question','edit','write','shell')
                and any(x[0].endswith(e['sid']) for x in active) for e in events)
            current=fingerprint(root,cache)
            changed=sorted(k for k in base.keys()|current.keys() if base.get(k)!=current.get(k))
            if current!=prev:
                signature=tuple(sorted(current.items()))
                if signature not in seen:last=now;seen.add(signature)
                prev=current
            for e in events:
                if not owner or not owner.endswith(e['sid']):continue
                if e['tool'] in ('read','grep','glob','shell') and e['status'] in ('completed','failed'):
                    key=(e['tool'],e['label'],e['status'])
                    if key not in seen:last=now;seen.add(key)
            if pending or not active:last=now
            role=state.get('role','')
            if role not in ('developer','tech-lead'):role=''
            quiet=max(0,time.time()-state.get('output',time.time()))
            level=decide(role,quiet,now-last,pending,cfg,state.get('prefill',False))
            if level!=alert:
                alert=level
                if level in ('Quiet generation','Progress review'):emit(level,'No automatic cancellation while a tool or approval is pending.')
            pipe.send(('state',dict(beat=time.time(),status=level,power=power.status,changed=changed,age=int(now-last),quiet=int(quiet) if role else 0,
                        developer=dev[0][0][-8:] if len(dev)==1 else '',active=[x[0][-8:] for x in active])))
            if now-heartbeat>=cfg['heartbeat_seconds']:
                heartbeat=now
                with (root.parent/'supervisor.jsonl').open('a',encoding='utf8') as f:
                    f.write(json.dumps(dict(time=time.time(),event='heartbeat',status=level,power=power.status,role=role,
                        quiet=int(quiet),no_progress=int(now-last),changed=changed[:30],active=[x[0][-8:] for x in active]))+'\n')
            manual=action;action=None
            if not manual and role=='tech-lead' and level=='Progress review':continue
            if not manual and level not in ('Stalled generation','Progress review'):continue
            if manual:
                kind,expected,expected_active=manual
                if kind=="return" and expected_active!=[x[0][-8:] for x in active]:
                    emit("Control rejected","Session changed.");continue
                if kind=='return' and (len(dev)!=1 or dev[0][0][-8:]!=expected):
                    emit('Control rejected','Developer has already changed or finished.');continue
            else:
                if not role or not focus or (role=='developer')!=bool(dev) or state.get('id')==handled:continue
                kind='return' if dev else 'pause'
                handled=state.get('id')
            targets=dev if kind=='return' else active
            if not manual and kind=='pause' and dev:continue
            if len(targets)!=1 and kind=='return':
                emit('Needs input','Cannot identify one active Developer.');continue
            if not manual and (pending or len(focus)!=1):continue
            for target in sorted(targets,key=lambda x:bool(x[1]),reverse=True):
                sid=target[0]
                if not any(x[0]==sid for x in busy(traffic.records(root)[0])):continue
                detail=dict(reason='Owner '+kind if manual else level,session=sid[-8:],changed=changed[:30],
                  assignment=next((x['label'] for x in reversed(events) if x['tool']=='subagent'),''),recent=[
                  [x['tool'],x['label'][:140],x['status']] for x in events if sid.endswith(x['sid']) and x['tool']!='report'][-8:])
                pipe.send(('pending',))
                if not interrupt(port,password,sid):
                    pipe.send(('unconfirmed',))
                    emit('Interruption unconfirmed','Check OpenCode before continuing.');continue
                pipe.send(('cancel',state.get('id'),kind,detail))
                for i in range(20):
                    rows=traffic.records(root)[0]
                    if any(x[0]==sid and x[4]=='interrupted' and x not in busy(rows) for x in rows):break
                    time.sleep(.1)
                else:
                    pipe.send(('unconfirmed',))
                    emit('Needs input','Interruption requested but idle status not confirmed.');continue
                pipe.send(('confirmed',))
                emit('Interrupted',json.dumps(detail))
                last=time.monotonic()
        except (EOFError,BrokenPipeError):return
        except (OSError,ValueError,sqlite3.Error,http.client.HTTPException) as exc:
            pipe.send(('unconfirmed',))
            action=None;emit('Monitor error',type(exc).__name__);time.sleep(1)

class Bridge:
    def __init__(self,live,port,password):
        self.live=live;self.watch=live.watch;self.lock=threading.RLock()
        self.ready=threading.Event();self.ready.set()
        self.status={};self.generation={};self.conn=None;self.hold='';self.dead=False
        self.pipe,child=multiprocessing.Pipe()
        self.proc=multiprocessing.Process(target=worker,args=(child,live.project,port,password,self.watch.limits),daemon=True)
        self.proc.start();child.close()
        if not self.pipe.poll(20) or self.pipe.recv()!=('ready',):
            if self.proc.is_alive():self.proc.terminate();self.proc.join()
            raise RuntimeError('Supervisor failed to start')
        self.thread=threading.Thread(target=self.listen,daemon=True);self.thread.start()
        self.watch.bridge=live.bridge=self
    def listen(self):
        try:
            while True:
                if not self.pipe.poll(.4):
                    if not self.proc.is_alive():break
                    with self.lock:self.pipe.send(('tick',self.generation))
                    continue
                op,*values=self.pipe.recv()
                if op=='state':self.status=values[0]
                elif op=='event':self.live.notice(*values)
                elif op=='pending':self.ready.clear()
                elif op=='confirmed':self.ready.set()
                elif op=='unconfirmed':
                    if not self.ready.is_set() and not self.hold:self.hold='pause'
                    self.ready.set()
                elif op=='cancel':
                    key,kind,detail=values
                    with self.lock:
                        if kind=='return':self.watch.handoff(json.dumps(detail),'interrupt-'+detail['session']+str(key))
                        elif not self.hold and detail.get('reason')=='Stalled generation' and hasattr(self,'workflow'):
                            self.workflow.interrupt=(detail['session'],self.workflow.user)
                        elif not self.hold:self.hold='pause'
                        if self.conn and self.generation.get('id')==key:
                            try:
                                if self.conn.sock:self.conn.sock.shutdown(2)
                            except OSError:pass
        except (OSError,EOFError):pass
        finally:self.dead=True
    def generating(self,role,conn=None):
        with self.lock:
            self.conn=conn
            self.generation={'id':secrets.token_hex(8),'role':role,'output':time.time(),'prefill':True} if role else {}
            if not self.dead:self.pipe.send(('tick',self.generation))
    def chunk(self):
        with self.lock:
            self.generation['output']=time.time()
            self.generation['prefill']=False
    def control(self,kind,expected):
        with self.lock:
            if self.dead or self.hold=='stop':return False
            if kind=='resume':
                if self.hold!='pause':return False
                self.hold=''
            elif kind in ('pause','stop','return'):
                if kind=='return' and (not expected or self.hold or self.status.get('developer')!=expected):return False
                if kind!='return':self.hold=kind
                self.pipe.send(('action',kind,expected,self.status.get('active')))
            else:return False
            self.live.notice('Owner control',kind)
            return True
    def close(self):
        with self.lock:
            try:self.pipe.send(None)
            except OSError:pass
        self.proc.join(4)
        if self.proc.is_alive():self.proc.terminate();self.proc.join()
        self.pipe.close()

