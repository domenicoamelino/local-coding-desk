"""Local metadata only. Never persist prompts, model text or tool arguments."""
import ctypes, datetime, json, os, re, time, uuid
from pathlib import Path

LOGS=Path(__file__).resolve().parent/'activity'
FAIL=re.compile(r"(?i)^\s*(?:<error>|error\b|failed\b|invalid tool|permission denied|tool execution failed|could not find|file not found|tool call failed|the tool call was not executed|the user rejected|unable to edit)")
def label(name):
    return name if name in ('read','edit','write','patch','apply_patch','grep','glob','list','shell','question','todowrite') else 'other'

def failed(m):
    text=m.get('content','')
    if isinstance(text,list):text=' '.join(str(t.get('text','')) for t in text if isinstance(t,dict))
    return bool(m.get('is_error') or FAIL.match(str(text)))

def last_failures(messages):
    """Evaluate the latest user turn only. History is replayed on each API call."""
    pending={}
    last=None
    count=0
    for m in messages:
        role=m.get('role')
        if role=='user':
            pending.clear()
            last,count=None,0
        elif role=='assistant':
            for call in m.get('tool_calls') or []:
                fn=call['function']
                args=fn.get('arguments',{})
                if isinstance(args,str):
                    try:args=json.loads(args)
                    except ValueError:pass
                pending[call['id']]=(fn['name'],json.dumps(args,sort_keys=True))
        elif role=='tool':
            action=pending.pop(m.get('tool_call_id'),None)
            if not action or not failed(m):
                last,count=None,0
                continue
            count=count+1 if action==last else 1
            last=action
    return count

class Activity:
    def __init__(self,root,mode,directory=LOGS):
        directory.mkdir(parents=True,exist_ok=True)
        self.path=directory/(time.strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:8]+'.jsonl')
        self.seen=set()
        self.calls=0
        self.failures=0
        self.last_error=None
        self.started=time.monotonic()
        self.log('opened',session=root.parent.name,mode=mode)
    def log(self,event,**details):
        row=dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),request=self.calls,event=event,**details)
        with self.path.open('a',encoding='utf8',newline='') as f:f.write(json.dumps(row)+'\n')
        if os.name=='nt':
            ctypes.windll.kernel32.SetConsoleTitleW(f'Local Coding Agent | Requests {self.calls} | {event}')
    def observe(self,messages):
        names={}
        for m in messages:
            for c in m.get('tool_calls') or []:
                names[c['id']]=label(c['function']['name'])
            key=m.get('tool_call_id')
            if m.get('role')=='tool' and key in names and key not in self.seen:
                self.seen.add(key)
                self.log('tool_result',tool=names[key],status='failure detected' if failed(m) else 'returned')
    def begin(self):
        self.calls+=1
        self.started=time.monotonic()
        self.log('request')
    def complete(self,usage,finish,calls):
        self.failures=0
        self.last_error=None
        self.log('response',seconds=round(time.monotonic()-self.started,2),finish=finish,
                 tools=[label(c['function']['name']) for c in calls],**usage)
    def error(self,kind):
        self.failures=self.failures+1 if self.last_error==kind else 1
        self.last_error=kind
        self.log('error',reason=kind,consecutive=self.failures)
        return self.failures>=3

def watch():
    print('Local Coding Agent | latest session | Ctrl+C to close',flush=True)
    file=None
    offset=0
    while True:
        latest=max(LOGS.glob('*.jsonl'),key=lambda p:p.stat().st_mtime_ns,default=None)
        if latest and latest!=file:
            file,offset=latest,0
            print(file.name,flush=True)
        if file:
            with file.open(encoding='utf8') as stream:
                stream.seek(offset)
                for line in stream:
                    if not line.endswith('\n'):break
                    e=json.loads(line)
                    offset+=len(line.encode())
                    extra=' '.join(f'{k}={v}' for k,v in e.items() if k not in ('time','request','event'))
                    print(f"{e['time'][11:19]}   #{e['request']}   {e['event']}   {extra}",flush=True)
        time.sleep(1)

if __name__=='__main__':
    try:watch()
    except KeyboardInterrupt:pass
