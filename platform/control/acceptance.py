"""Independent, data-only acceptance checks. Expected answers never enter the runner."""
import json,re,hashlib,os,subprocess as sp,stat
from pathlib import Path
import runtime as rt
ROOT=rt.STATE/'acceptance'
ROOT.mkdir(mode=0o700,exist_ok=True)
def encode(x):return json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(encode(x)).hexdigest()
def spec(req,suite):
 explicit=re.findall(r'(?im)^\s*accept:\s*(\S+)\s+([^\n]+)',req)
 if explicit:
  if len(explicit)!=1:raise ValueError('Specify one acceptance target')
  path,sig=explicit[0];sig=sig.strip()
 else:
  names=list(dict.fromkeys(re.findall(r'(?i:\b(?:implement|define|expose|export|signature|function)\s+)(?:exactly\s+)?[\x60"\x27]*(?:def )?([a-zA-Z_]\w*\([^()\n]*\))',req)))
  paths=list(dict.fromkeys(f for f in re.findall(r'(?<![\w./-])(?:/task/)?(?:[\w-]+/)*[\w-]+\.(?:py|js|mjs|cjs)\b',req) if not re.search(r'(^|/)test_|[.]test[.]|/tests/',f)))
  if len(names)!=1 or len(paths)!=1:return None
  sig=names[0];path=paths[0]
 path=path.removeprefix('/task/')
 if not re.fullmatch(r'(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(py|js|mjs|cjs)',path) or path.startswith('tests/') or Path(path).name.startswith('test_'):raise ValueError('Invalid acceptance target')
 if (suite=='node')==path.endswith('.py'):raise ValueError('Acceptance target and runner mismatch')
 m=re.fullmatch(r'([A-Za-z][A-Za-z0-9_]*)\(([^()]*)\)',sig)
 if not m:raise ValueError('Use a simple public signature')
 args=[a.strip() for a in m[2].split(',')] if m[2].strip() else []
 if len(set(args))!=len(args) or any(not re.fullmatch(r'[A-Za-z_]\w*',a) for a in args):raise ValueError('Use simple parameter names')
 return dict(path=path,name=m[1],args=args)
def validate(spec,cases):
 if not isinstance(cases,list) or not 3<=len(cases)<=12 or len(encode(cases))>12000:raise ValueError('Need 3 to 12 bounded acceptance cases')
 seen=set()
 for c in cases:
  if not isinstance(c,dict) or set(c) not in ({'args','value'},{'args','error'}) or not isinstance(c['args'],list) or len(c['args'])!=len(spec['args']):raise ValueError('Malformed acceptance case')
  if 'error' in c and c['error'] not in ['ValueError','TypeError','RangeError','Error','IndexError','KeyError','ZeroDivisionError']:raise ValueError('Invalid error type')
  key=encode(c['args'])
  if key in seen:raise ValueError('Duplicate test input')
  seen.add(key)
 if not any('value' in c for c in cases):raise ValueError('No positive test')
 return cases
def generate(j,request,target,model,m):
 prompt='Generate 5 independent black-box cases from this request only. Include boundaries, normal and specified error cases. Output ONLY a JSON array with objects {"args":[positional arguments],"value":expected JSON value} or {"args":[positional arguments],"error":"ValueError"}. Use lowercase JSON true, false and null. No code, no markdown. Use distinct inputs. No unspecified behavior. Target: '+json.dumps(target)+'\n'+request
 prompt+='\nOnly use exception types explicitly named in the request. Otherwise use only valid inputs and value expectations.'
 for i in range(2):
  result=model(m,'Tester',prompt)
  result=re.sub(r'"(?:\\.|[^"\\])*"|\b(?:True|False|None)\b',lambda m:{'True':'true','False':'false','None':'null'}.get(m[0],m[0]),result)
  try:
   cases=validate(target,json.loads(re.sub(r'^'+'\x60'*3+r'(?:json)?\s*|\s*'+'\x60'*3+'$','',result.strip())))
   for case in cases:
    if 'error' in case and not re.search(r'\b'+re.escape(case['error'])+r'\b',request,re.I):
     raise ValueError('Unrequested exception type')
   break
  except (ValueError,TypeError):
   if i:raise ValueError('Invalid independent cases. No implementation authorized.')
   prompt+='\nLast response was invalid. Return exactly four small distinct cases in the required format.'
 obj=dict(target=target,cases=cases,request_hash=hashlib.sha256(request.encode()).hexdigest())
 path=ROOT/(j['id']+'.json')
 with path.open('xb') as f:f.write(encode(obj))
 path.chmod(0o400)
 return digest(obj)
PYTHON="""import json,sys,inspect,contextlib,io
d=json.load(sys.stdin)
t=d['target']
out=[]
with contextlib.redirect_stdout(io.StringIO()):
 ns={'__name__':'candidate'}
 exec(compile(d['source'],t['path'],'exec'),ns)
 fn=ns[t['name']]
 assert inspect.isfunction(fn) and list(inspect.signature(fn).parameters)==t['args']
 for args in d['inputs']:
  try:out.append({'value':fn(*args)})
  except Exception as e:out.append({'error':type(e).__name__})
print(json.dumps(out,allow_nan=False))
"""
JS="""const fs=require('node:fs'),d=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{let p='/tmp/candidate.'+d.target.path.split('.').pop();fs.writeFileSync(p,d.source);let m=await import(p), f=m[d.target.name]??m.default?.[d.target.name];
if(typeof f!=='function'||f.length!==d.target.args.length)throw Error('wrong public API');
let out=[]; for (const a of d.inputs){try{out.push({value:await f(...a)})}catch(e){out.push({error:e.name})}}
process.stdout.write(JSON.stringify(out))})().catch(()=>process.exit(1))"""
def invoke(target,source,inputs):
 py=target['path'].endswith('.py')
 runner=['python3','-I','-B','-c',PYTHON] if py else ['node','-e',JS]
 cmd=['docker','run','--rm','-i','--init','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--user',f'{os.getuid()}:{os.getgid()}','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m','--memory=256m','--memory-swap=256m','--cpus=1','--pids-limit=24','--log-driver=none',rt.IMAGES[1 if py else 0],'timeout','-k','1','8',*runner]
 proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL)
 import threading
 timer=threading.Timer(20,proc.kill);timer.start()
 try:
  proc.stdin.write(encode(dict(target=target,source=source,inputs=inputs)));proc.stdin.close()
  data=proc.stdout.read(64001)
  if len(data)>64000 or proc.wait(timeout=20)!=0:raise ValueError('Isolated import, signature or execution failed')
  return json.loads(data)
 finally:
  timer.cancel()
  if proc.poll() is None:proc.kill()
  proc.wait()
  proc.stdout.close()
def read_source(project,target):
 path=Path(target['path'])
 fd=os.open(rt.task(project),os.O_DIRECTORY|os.O_NOFOLLOW)
 try:
  for part in path.parts[:-1]:
   nf=os.open(part,os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=nf
  with os.fdopen(os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
   if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('Regular source required')
   buf=f.read(128001)
   if len(buf)>128000:raise ValueError('Acceptance file too large')
   return buf.decode()
 finally:os.close(fd)
def evaluate(target,cases,source):
 validate(target,cases)
 try:
  got=invoke(target,source,[x['args'] for x in cases])
  if not isinstance(got,list) or len(got)!=len(cases):raise ValueError()
  failures=[str(i+1) for i,(c,x) in enumerate(zip(cases,got)) if encode(x)!=encode({k:v for k,v in c.items() if k!='args'})]
 except (OSError,ValueError,sp.TimeoutExpired):return False,'Public API or isolated execution failed for '+target['path']+' / '+target['name']
 return not failures,f'Independent checks: {len(cases)-len(failures)}/{len(cases)}'+(' · failed cases '+','.join(failures) if failures else '')
def verify(j,seal):
 obj=json.loads((ROOT/(j['id']+'.json')).read_bytes())
 if digest(obj)!=seal:raise ValueError('Acceptance record changed')
 try:source=read_source(j['project'],obj['target'])
 except OSError:return False,'Missing or unsafe acceptance target'
 return evaluate(obj['target'],obj['cases'],source)

