"""Fixed Next.js profile. No manifest-defined commands on the host."""
import runtime as rt, json,re,os,stat,hashlib,time,tempfile,shutil,secrets,subprocess as sp,threading
from pathlib import Path
REGISTRY={'next-content':dict(runtime='Node 24',framework='Next.js 14',files=['md','mdx','js','jsx','mjs','css','html','json'],port=3000)}
OPS={'next-install':'Install locked Next.js dependencies','next-resolve':'Resolve a private Next.js lock and install','next-check':'Check Next.js production build','next-preview':'Build and preview Next.js'}
def route(s,op):
 if op not in ('packages','preview') or not (rt.task(s)/'package.json').is_file():return op
 if not detect(s):return op
 return {'packages':'next-install','preview':'next-preview'}[op]
def read(p,limit=8000000):
 if p.resolve()!=p:raise ValueError('Unsafe manifest path')
 with os.fdopen(os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY),'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>limit:raise ValueError('Unsafe or oversized manifest')
  return f.read(limit+1)
def parse(b):
 def unique(items):
  if len(dict(items))!=len(items):raise ValueError('Duplicate manifest keys')
  return dict(items)
 obj=json.loads(b,object_pairs_hook=unique)
 if type(obj)!=dict:raise ValueError('Expected JSON object')
 return obj
FIELDS=('dependencies','devDependencies','optionalDependencies','peerDependencies')
def manifest(raw):
 p=parse(raw)
 if not all(type(p.get(k,{}))==dict for k in FIELDS):raise ValueError('Unsupported dependency manifest')
 deps={k:v for field in FIELDS for k,v in p.get(field,{}).items()}
 if 'next' not in deps:return None
 if any(k in p for k in ('workspaces','overrides','bundledDependencies','bundleDependencies','resolutions')):raise ValueError('Single-package npm projects only')
 if not re.fullmatch(r'14\.\d+\.\d+|[~^]14\.\d+\.\d+',str(deps['next'])) or not {'react','react-dom'}<=deps.keys():raise ValueError('Requires Next 14.x.y, React and React DOM')
 for field in FIELDS:
  for k,v in p.get(field,{}).items():
   if not re.fullmatch(r'(?:@[a-z0-9._-]+/)?[a-z0-9][a-z0-9._-]*',k) or not isinstance(v,str) or not re.fullmatch(r'[~^<>=0-9 .|*xX+-]{1,60}',v):raise ValueError('Use public npm packages with numeric version ranges')
 if type(p.get('scripts'))!=dict or p['scripts'].get('build')!='next build' or p['scripts'].get('start')!='next start':raise ValueError('Only standard next build and next start supported')
 return p
def verifylock(p,b):
 lock=parse(b)
 if lock.get('lockfileVersion')!=3 or not isinstance(lock.get('packages'),dict):raise ValueError('Require npm lockfile v3')
 pkgs=lock['packages'];root=pkgs.get('')
 if not isinstance(root,dict) or any(root.get(k,{})!=p.get(k,{}) for k in FIELDS):raise ValueError('Manifest and lockfile disagree')
 for k,v in pkgs.items():
  if not k:continue
  if not re.fullmatch(r'(?:node_modules/(?:@[\w.-]+/)?[\w.-]+/?)+',k) or '..' in k.split('/') or not isinstance(v,dict) or v.get('link') or not re.fullmatch(r'https://registry\.npmjs\.org/[\w./@%+-]+\.tgz',str(v.get('resolved',''))) or not re.fullmatch(r'sha512-[A-Za-z0-9+/]+=*',str(v.get('integrity',''))):raise ValueError('Only integrity-pinned public npm tarballs allowed')
 version=pkgs.get('node_modules/next',{}).get('version','')
 if not re.fullmatch(r'14\.\d+\.\d+',version):raise ValueError('Next 14 lock required')
 return version
def detect(s):
 w=rt.task(s)
 if not (w/'package.json').exists():return None
 raw=read(w/'package.json',500000);p=manifest(raw)
 if not p:return None
 lock=read(w/'package-lock.json') if (w/'package-lock.json').exists() else b''
 try:version=verifylock(p,lock) if lock else 'missing'
 except ValueError as exc:version=str(exc)
 return p,lock,version,hashlib.sha256(raw+b'\0'+lock).hexdigest()
def ready(s,key):
 d=rt.space(s)/'next-cache'/key
 return d if (d/'approved').is_file() else None
def describe(s):
 try:
  info=detect(s)
  if not info:return 'No Next.js profile detected. Existing project tools remain available.'
  p,b,v,key=info;cache=ready(s,key)
  dep=[k+' '+val for field in FIELDS for k,val in p.get(field,{}).items()]
  return 'Next.js content · '+REGISTRY['next-content']['runtime']+' · npm · lock '+v+' · '+('installed '+read(cache/'approved').decode() if cache else 'installation required')+'\n'+', '.join(dep)[:1800]+'\n'+('Use check next or start next preview.' if cache else 'Use install next dependencies.' if v.startswith('14.') else 'Review package.json. Use resolve next dependencies for a private lock copy or correct the repository lock separately.')
 except (ValueError,OSError,TypeError) as err:return 'Inspection blocked. '+(str(err)[:110] if type(err)==ValueError else 'Check the package files.')
def proposal(s,op):
 info=detect(s)
 if not info:raise ValueError('Next.js 14 project required. Send environment.')
 p,b,v,key=info
 if op=='next-install':verifylock(p,b)
 if op=='next-resolve' and v.startswith('14.'):raise ValueError('Lock matches. Request install next dependencies.')
 if op in ('next-preview','next-check') and not ready(s,key):raise ValueError('Install dependencies first. Send environment.')
 if op in ('next-install','next-resolve'):
  detail='Registry access for npm. Manifest and lock only. npm ci with lifecycle scripts disabled. No source writes. '
  if op=='next-resolve':detail+='Ignore missing or inconsistent lock. Resolve new versions from package.json into a private copy first. '
 else:detail='Execute untrusted project code in offline Docker. Production build and Chromium checks. '+('Enable authenticated read-only preview on existing port 8446.' if op=='next-preview' else 'No preview enabled.')
 return key,detail+'\n'+describe(s)
def install(s,op,info):
 p,b,v,key=info
 base=rt.space(s)/'next-cache';base.mkdir(exist_ok=True)
 if ready(s,key):return 'Already installed for this manifest.'
 with tempfile.TemporaryDirectory(dir=base) as tmp:
  root=Path(tmp);data=root/'pkg';data.mkdir()
  # Strip scripts, npm settings and unrelated metadata from network input.
  safe={k:p[k] for k in FIELDS if k in p}
  safe.update(name='isolated-site',version='1.0.0',private=True)
  (data/'package.json').write_text(json.dumps(safe))
  def npm(args):
   try:rt.container(0,['npm','--prefix','/pkg',*args,'--ignore-scripts','--no-fund','--no-audit','--fetch-retries=1','--registry=https://registry.npmjs.org/'],mounts=[(data,'/pkg',True)],online=True,limit=240)
   except RuntimeError as err:
    code=re.search(r'npm (?:error|ERR!) code ([A-Z0-9_]+)',str(err))
    raise ValueError('npm failed '+(code[1] if code else '')+'. Check registry access, versions and lock consistency.') from None
  if op=='next-resolve':
   npm(['install','--package-lock-only']);b=read(data/'package-lock.json')
  else:(data/'package-lock.json').write_bytes(b)
  version=verifylock(p,b)
  npm(['ci'])
  if not (data/'node_modules/next/dist/bin/next').is_file():raise ValueError('Incomplete install')
  (root/'approved').write_text(version)
  if detect(s)[3]!=key:raise ValueError('Dependency files changed during install')
  root.rename(base/key)
 return 'Installed Next '+version+' in an isolated cache. Repository unchanged.'
def snapshot(s,d):
 root=rt.task(s);total=0
 if root.resolve()!=root:raise ValueError('Unsafe project')
 for folder,dirs,files,fd in os.fwalk(root,follow_symlinks=False):
  dirs[:]=[v for v in dirs if not v.startswith('.') and v!='node_modules']
  if any(not stat.S_ISDIR(os.stat(v,dir_fd=fd,follow_symlinks=False).st_mode) for v in dirs):raise ValueError('Directory links unsupported')
  dest=d/Path(folder).relative_to(root);dest.mkdir(exist_ok=True)
  for v in files:
   if v.startswith('.') or re.search(r'(?i)(?:credential|secret|password|\.pem$|\.key$|\.p12$|\.env\b)',v):continue
   with os.fdopen(os.open(v,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=fd),'rb') as src:
    st=os.fstat(src.fileno());total+=st.st_size
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or total>200*1024**2:raise ValueError('Unsafe or large project')
    with (dest/v).open('xb') as out:shutil.copyfileobj(src,out)

ENV=['NEXT_TELEMETRY_DISABLED=1','NODE_ENV=production','CI=1','RAYON_NUM_THREADS=2','NEXT_DISABLE_SOURCEMAPS=1']
START="""set -eu
mkdir /tmp/site
cd /tmp/site
cp -R /src/. .
ln -s /node_modules node_modules
node /node_modules/next/dist/bin/next build
exec node /node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3000"""
def build(s,info,expose,stage,guard):
 import ops,browser_check
 key=info[3];cache=ready(s,key)
 if not cache:raise ValueError('Missing approved cache')
 if expose and ops.preview():raise ValueError('Stop the previous preview before publishing another')
 kind='site' if expose else 'verify';name=rt.ident(s,kind)
 if rt.own(s,kind):raise ValueError('Project runner busy. Stop environment before retry.')
 with tempfile.TemporaryDirectory(dir=rt.space(s)) as tmp:
  src=Path(tmp);snapshot(s,src);guard()
  stage('Production build','Node 24 · offline · '+read(cache/'approved').decode())
  keep=False
  try:
   cid=rt.container(0,['sh','-ec',START],mounts=[(src,'/src',False),(cache/'pkg/node_modules','/node_modules',False)],background=name,env=ENV).strip()
   if not re.fullmatch('[a-f0-9]{64}',cid):raise ValueError('Could not identify build container')
   for _ in range(150):
    if not rt.own(s,kind):raise ValueError('Build stopped. Review Next configuration, dependency versions, external assets and memory.')
    if sp.run(['docker','exec',cid,'node','-e',"fetch('http://127.0.0.1:3000/',{redirect:'manual'}).then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"],timeout=10,stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0:break
    time.sleep(1)
   else:raise ValueError('Build timed out or homepage unavailable')
   guard();rt.admit(1536,256)
   stage('Chromium','Desktop and mobile · error and internal link checks')
   if rt.run('docker','inspect','--format','{{.HostConfig.NetworkMode}}',cid)!='none':raise ValueError('Offline network required')
   probe=Path(__file__).with_name('next_probe.js').read_text()
   result=rt.cmd('docker','run','--rm','--pull=never','--network=container:'+cid,'--init','--read-only','--user',f'{os.getuid()}:{os.getgid()}','--cap-drop=ALL','--security-opt=no-new-privileges','--memory=1g','--memory-swap=1g','--cpus=2','--pids-limit=160','--tmpfs','/tmp:rw,nosuid,nodev,size=256m','-e','HOME=/tmp',browser_check.IMAGE,'timeout','-k','3','45','node','-e',probe,'fixture' if s=='next-profile-trial' else 'site',timeout=55)
   if not re.fullmatch(r'PASS desktop and mobile · \d+ links · \d+ ms · WebGL (available|unavailable)',result.strip()):raise ValueError('Chromium check incomplete')
   guard()
   if expose:
    stage('Private preview','Authenticated read-only route')
    if ops.preview():raise ValueError('Preview already active')
    ops.touch(s)
    (rt.STATE/'preview').write_text(s)
    keep=True
   return result.strip()+(' · Preview enabled on port 8446' if expose else ' · Offline check only')
  finally:
   if not keep and 'cid' in locals() and re.fullmatch('[a-f0-9]{64}',cid) and rt.own(s,kind):rt.cmd('docker','stop','-t','8',cid)
def execute(s,op,x):
 import portal,team,ops,fcntl
 key=x['profile_key'];digest=x['revision']
 def guard():
  rt.admit(4096,4096)
  if ops.active()!=s or team.lock.locked() or team.api('/active') or portal.fingerprint(s)!=digest:raise ValueError('Workspace changed or busy')
 guard()
 if proposal(s,op)[0]!=key:raise ValueError('Manifest changed')
 info=detect(s)
 if not info or info[3]!=key:raise ValueError('Dependency approval expired')
 with open(rt.STATE/'build.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  return tracked(s,op,info,guard)
def tracked(s,op,info,guard):
 folder=rt.STATE/'environment-runs';folder.mkdir(exist_ok=True)
 j=dict(id=secrets.token_hex(10),project=s,source='Environment',title=OPS[op],start=time.time(),end=0,state='in-progress',steps=[])
 def save():
  p=folder/(j['id']+'.tmp');p.write_text(json.dumps(j));p.replace(p.with_suffix('.json'))
 def stage(label,note):
  if j['steps']:j['steps'][-1].update(state='done',end=time.time())
  j['steps'].append(dict(name=label,model='Next.js',output=note,state='in-progress',start=time.time(),end=0))
  save()
 stage('Environment Manager','Owner approved · '+info[3][:12])
 try:
  if op in ('next-install','next-resolve'):
   stage('npm ci','Lifecycle scripts disabled · '+('private resolution' if op=='next-resolve' else 'locked'))
   result=install(s,op,info)
  else:result=build(s,info,op=='next-preview',stage,guard)
  j['state']='done';j['steps'][-1]['output']+='\n'+result
  return result+' · /agents/#'+j['id']
 except Exception as exc:
  j['state']='failed'
  reason=str(exc)[:240] if type(exc)==ValueError else 'Runtime or browser check failed. Review build and local links.'
  j['steps'][-1]['output']+='\n'+reason
  raise ValueError(reason) from None
 finally:
  j['end']=time.time();j['steps'][-1].update(state=j['state'],end=j['end']);save()
  rt.audit(s,op,j['state'])
def records():
 folder=rt.STATE/'environment-runs'
 for f in folder.glob('*.json'):
  j=json.loads(f.read_text())
  if not j['end'] and time.time()-j['start']>480:j['state']='interrupted'
  yield j
FETCH="""const http=require('node:http')
http.get({host:'127.0.0.1',port:3000,path:process.argv[1]},res=>{
 let size=0;process.stdout.write(String(res.statusCode)+' '+String(res.headers['content-type']||'').split(';')[0]+'\\n')
 res.on('data',b=>{size+=b.length;if(size>12000000)process.exit(1);process.stdout.write(b)})
}).on('error',()=>process.exit(1))"""
def serve(s,path,body):
 import urllib.parse
 if body is not None:return 405,'text/plain',b'Read only'
 if not re.fullmatch(r'/[A-Za-z0-9_~./?%&=+@,:\[\]-]{0,3000}',path) or path.startswith('//') or '..' in urllib.parse.unquote(path).split('/') or not rt.own(s,'site'):return 404,'text/plain',b'Unavailable'
 with tempfile.TemporaryFile() as out:
  proc=sp.run(['docker','exec',rt.ident(s,'site'),'node','-e',FETCH,path],timeout=15,stdout=out,stderr=sp.DEVNULL)
  if proc.returncode or out.tell()>12000200:return 502,'text/plain',b'Unavailable'
  out.seek(0);head=out.readline(180);content=out.read()
 m=re.fullmatch(rb'(200|404) (text/html|text/css|text/javascript|application/(?:javascript|json|manifest\+json|octet-stream|wasm)|text/plain|image/(?:png|jpeg|gif|webp|svg\+xml|x-icon|avif)|font/(?:woff2?|ttf|otf))\n',head)
 if not m:return 404,'text/plain',b'Unsupported preview response'
 return int(m[1]),m[2].decode(),content

