import json,re,hashlib,subprocess as sp
from pathlib import Path
import engine
import patch_worker,reliability as rel,architect as a,edit_specialist as es
def target(scope):
 if len(scope)!=1 or not a.safe(scope[0]) or not re.fullmatch(r'(?:[a-zA-Z0-9_][a-zA-Z0-9_-]*/){0,5}[a-zA-Z0-9_][a-zA-Z0-9_.-]*\.(?:py|ts|tsx|js|jsx|mjs|cjs)',scope[0]):raise ValueError('Exact patch requires one supported existing file')
 return scope[0]
def sandbox(root,packet):
 if root.resolve()!=root or not (root/'.git').is_file() or (root/'.git').is_symlink():raise ValueError('Invalid worktree')
 args=['systemd-run','--user','--quiet','--wait','--pipe','--collect','-p','RuntimeMaxSec=20','-p','MemoryMax=128M','-p','TasksMax=12','/usr/bin/bwrap','--die-with-parent','--new-session','--unshare-all','--clearenv','--ro-bind','/usr','/usr','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64','--dev','/dev','--tmpfs','/tmp','--bind',str(root),'/task','--ro-bind',str(root/'.git'),'/task/.git','--chdir','/task','/usr/bin/python3','-I','-S','-B','-c',Path(__file__).with_name('patch_worker.py').read_text()]
 p=sp.run(args,input=json.dumps(packet).encode(),capture_output=True,timeout=30)
 if p.returncode or p.stdout.decode().strip()!=packet['after']:raise ValueError('Sandbox refused patch. Inspect current worktree.')
def prepare(name,source,edits):
 target([name])
 if not all(e['file']==name for e in edits):raise ValueError('Wrong file')
 pairs=[[e['old'],e['new']] for e in edits]
 out=patch_worker.apply(source,pairs)
 if name.endswith('.py'):compile(out,name,'exec')
 sha=lambda x:hashlib.sha256(x.encode()).hexdigest()
 return dict(name=name,before=sha(source),after=sha(out),edits=pairs),out

def execute(j,n,original,current,scope,request,feedback,admit,clean,check):
 import coverage_gate as coverage
 f=target(scope)
 if f not in current['files']:raise ValueError('Existing file required')
 text=current['files'][f]
 directive=engine.directive(request) if j['reliability'].get('version')==5 else None
 # Static JSX keys are source expressions. Preserve full redaction for every model.
 inspected=text
 if directive and f.endswith(('.tsx','.jsx')):
  inspected=re.sub(r'(<[a-z][a-z0-9]* )key=([{][A-Za-z_$][A-Za-z0-9_$.]*[}])(?=[ >])',r'\1jsxIndex=\2',text)
 if clean(inspected)!=inspected:raise ValueError('Redacted file cannot be used for exact editing')
 m=j['reliability']['specialist'];n['specialist']=m
 kind=a.cv.mode({f:a.cv.facts(f,text)},scope)
 hint=a.cv.guidance(kind)
 reason=''
 if directive:n['model']='Deterministic editor';n.pop('specialist',None)
 for attempt in range(2):
  if not directive:admit(m)
  try:
   if directive:
    engine.event(n,'Structural append','Checking one named string collection')
    edits=[engine.append(j['project'],f,text,*directive)]
    if any(clean(v)!=v for v in edits[0].values()):raise ValueError('Redacted target blocked')
   else:
    edits,_=es.propose(m,request+'\n'+hint+'\nUse distinct nonoverlapping exact anchors from the original source. Retain all original assertions. '+feedback[:1200]+'\n'+reason,{f:text},raw=True)
    if j['reliability'].get('version')==5:edits=engine.resolve(j['project'],f,text,edits,n)
   packet,out=prepare(f,text,edits)
   engine.parse(j['project'],f,out)
   candidate={f:out}
   errors=rel.defects(original,dict(files=candidate))
   issues,rows=coverage.compare(j['project'],original['files'],candidate)
   errors+=issues
   if coverage.is_test(f):
    errors+=a.cv.check(kind,'\n'.join(line for line in out.splitlines() if line not in text.splitlines()))
    if re.search(r'(?i)\bappend\b',request):
     if not out.startswith(text) or not rows or not rows[0]['added']:errors.append('Append a new test after the entire original text including final newline.')

   if coverage.is_test(f) and not all(line in out.splitlines() for line in text.splitlines() if line.strip()):errors.append('Append only. Preserve every existing test line.')
   if errors:raise ValueError('; '.join(errors)[:300])
   break
  except (SyntaxError,TypeError,KeyError,ValueError) as err:
   if str(err)=='Model or host guard blocked':raise
   reason='Patch rejected before writing: '+(str(err)[:300] if type(err)==ValueError else type(err).__name__)
   engine.event(n,'Candidate rejected','No write. '+type(err).__name__)
   if attempt or directive:raise ValueError(reason)
   reason+=' Change strategy. Use a shorter unique anchor without indentation.'
 check()
 root=a.rt.task(j['project'])
 if root!=a.rt.TASKS/j['project']/'tree' or root.resolve()!=root:raise ValueError('Invalid worktree')
 engine.commit(j['project'],scope,current,packet,out,n,check,root)
 after=rel.capture(j['project'],scope)
 if after['hashes']!={**current['hashes'],f:packet['after']}:raise ValueError('Unexpected post-edit fingerprint')
 n['patch']=dict(file=f,edits=len(edits),attempts=attempt+1,before=packet['before'][:16],after=packet['after'][:16])
 n['proposal']='Sandbox verified exact patch'
 return [f],'Verified '+str(len(edits))+' exact replacements, file hash verified before and after'
