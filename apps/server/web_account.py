"""Private OpenCode ChatGPT connection. Never expose raw terminal output."""
import json
import os
import re
import secrets
import subprocess as sp
import threading
import time
import engine as e

HOME=e.ROOT/'web'
AUTH=HOME/'account'
lock=threading.Lock()
state={'status':'disconnected'}
ANSI=re.compile(r'\x1b\[[?0-9;]*[a-zA-Z]')


def box(*args,network=True):
    AUTH.mkdir(parents=True,exist_ok=True,mode=0o700)
    if os.getuid()==0 or AUTH.is_symlink():raise ValueError('Use private non-root storage')
    return ['docker','run','--rm','--init','--pull=never','--read-only','--cap-drop','ALL',
            '--security-opt','no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}',
            '--pids-limit','192','--memory','2g','--cpus','1','--tmpfs','/tmp:rw,size=512m',
            '--network','bridge' if network else 'none','--mount',f'type=bind,src={AUTH},dst=/account',
            '-e','XDG_DATA_HOME=/account','-e','NO_COLOR=1','-e','TERM=dumb',
            e.IMAGE,'opencode',*args,'--standalone']


def connected():
    r=sp.run(box('auth','list',network=False),capture_output=True,timeout=30)
    text=ANSI.sub('',r.stdout.decode(errors='replace'))
    return r.returncode==0 and bool(re.search(r'(?i)\bopenai\b|\bchatgpt\b',text))


def parse(text):
    text=ANSI.sub('',text)
    url=re.search(r'https://auth\.openai\.com/(?:codex/device|activate)\b',text)
    code=re.search(r'\b[A-Z0-9]{4,6}-[A-Z0-9]{4,6}\b',text)
    if url and code:return dict(status='waiting',url=url[0],code=code[0])


def connect():
    global state
    proc=None
    try:
        if connected():
            state={'status':'connected'}
            return
        proc=sp.Popen(box('auth','login','openai','--method','chatgpt-headless'),
                      stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT)
        timer=threading.Timer(600,proc.terminate)
        timer.start()
        try:
            buf=''
            while chunk:=proc.stdout.read1(1024):
                buf=(buf+chunk.decode(errors='replace'))[-8192:]
                if found:=parse(buf):state=found
            proc.wait(timeout=10)
        finally:
            timer.cancel()
        state={'status':'connected' if connected() else 'expired'}
    except Exception:
        state={'status':'failed'}
    finally:
        if proc and proc.poll() is None:proc.terminate()
        lock.release()


def begin():
    global state
    if not lock.acquire(False):raise ValueError('Connection busy')
    state={'status':'starting'}
    threading.Thread(target=connect,daemon=True).start()


def disconnect():
    global state
    if not lock.acquire(False):raise ValueError('Connection busy')
    try:
        sp.run(box('auth','logout','openai',network=False),stdin=sp.DEVNULL,capture_output=True,timeout=30)
        state={'status':'connected' if connected() else 'disconnected'}
        if state['status']=='connected':raise ValueError('Sign out failed')
    finally:lock.release()

MODELS=['gpt-6.3-astra','gpt-6.2-astra','gpt-6.2-sol','gpt-6.1-terra']


def parse_result(raw,phase):
    import expert
    parts=[]
    usage={}
    for line in raw.splitlines():
        event=json.loads(line)
        kind=event.get('type')
        part=event.get('part') or {}
        if kind in ('error','tool_use','tool_call'):
            raise ValueError('OpenCode declined or attempted an unexpected operation')
        if kind=='text':parts.append(part.get('text') or event.get('text',''))
        if kind=='step_finish':
            tokens=part.get('tokens',{})
            for key in ('input','output','reasoning','total'):
                value=tokens.get(key)
                if type(value)==int and value>=0:
                    usage[key+'_tokens']=usage.get(key+'_tokens',0)+value
    text=''.join(parts).strip().removeprefix('```json').removesuffix('```').strip()
    return expert.validate(json.loads(text,object_pairs_hook=e.foundation.unique),phase),usage


def ask(text,model,phase,effort='medium'):
    if effort not in ('low','medium','high'):raise ValueError('Unsupported reasoning')
    import brief_budget
    brief_budget.require(text)
    if model not in MODELS:raise ValueError('Invalid Expert request')
    conf=dict(permissions=[dict(action='*',resource='*',effect='deny')],
              policies=[dict(action='provider.use',resource='*',effect='deny'),
                        dict(action='provider.use',resource='openai',effect='allow')],
              small_model='openai/'+model)
    args=box('run','--agent','plan','--format','json','--title','Desk decision','--model','openai/'+model+'#'+effort)
    args.insert(2,'-i')
    args[args.index(e.IMAGE):args.index(e.IMAGE)]=['-e','OPENCODE_CONFIG_CONTENT='+json.dumps(conf)]
    import traffic
    name=getattr(traffic.local,'flow',None)
    if name:
        import lifecycle
        home=e.ROOT/'expert'/name
        lifecycle.check(home)
        cid=home/('expert-'+secrets.token_hex(8)+'.cid')
        args[2:2]=['--cidfile',str(cid)]
        with sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as child:
            start=time.monotonic()
            payload=text.encode()
            while True:
                try:
                    out,err=child.communicate(payload,timeout=0.4)
                    proc=sp.CompletedProcess(args,child.returncode,out,err)
                    break
                except sp.TimeoutExpired:
                    payload=None
                    if (home/'stopping').exists() or time.monotonic()-start>170:
                        ident=cid.read_text().strip() if cid.exists() else ''
                        if re.fullmatch('[a-f0-9]{64}',ident):
                            sp.run(['docker','stop','-t','1',ident],capture_output=True,timeout=12)
                        if time.monotonic()-start>175:child.kill()
        cid.unlink(missing_ok=True)
        lifecycle.check(home)
    else:proc=sp.run(args,input=text.encode(),capture_output=True,timeout=170)
    if proc.returncode:raise ValueError('OpenCode did not finish. Check account and model.')
    return parse_result(proc.stdout,phase)
