from guard import *
import re,threading,hashlib,stat,datetime,secrets
TASKS=BASE/'managed/tasks'
PLAT=BASE/'platform'
IMAGES=(STATE/'images').read_text().splitlines()
def name(s):
 if not re.fullmatch('[a-z0-9][a-z0-9_-]{0,40}',s):raise ValueError('Invalid project name')
 return s
def task(s):
 d=TASKS/name(s)
 if not (d/'info').is_file():raise ValueError('Select a managed project')
 return d/'tree'
def space(s):
 d=STATE/name(s)
 if d.parent!=STATE or d.name in ('before','identity','images','volumes','networks'):raise ValueError('Reserved')
 d=STATE/'projects'/name(s)
 d.mkdir(parents=True,exist_ok=True)
 return d
def audit(s,op,status):
 with (STATE/'operations.jsonl').open('a') as f:f.write(json.dumps([datetime.datetime.now(datetime.timezone.utc).isoformat(),s,op,status])+'\n')
def cmd(*a,cwd=None,timeout=240):
 p=sp.run(a,cwd=cwd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=timeout)
 out=p.stdout[-5000:].decode(errors='replace')
 if p.returncode:raise RuntimeError(out or 'operation failed')
 return out
def container(i,arguments,*,mounts=(),online=False,background=None,env=(),limit=180):
 a=['docker','run','--rm','--pull=never','--init','--user',f'{os.getuid()}:{os.getgid()}','--read-only','--tmpfs','/tmp:rw,nosuid,nodev,size=512m','--security-opt=no-new-privileges','--cap-drop=ALL','--cpus=2','--memory=2g','--memory-swap=2g','--pids-limit=192','--log-opt','max-size=2m','--network','bridge' if online else 'none','-e','HOME=/tmp','--label','um870.owner=phase4b']
 if i==2:a+=['--tmpfs','/var/run/postgresql:rw,nosuid,nodev,mode=1777,size=2m']
 if background:a+=['-d','--name',background]
 for key in env:a+=['-e',key]
 for src,dst,rw in mounts:
  if src.resolve()!=src or not (src.is_relative_to(STATE/'projects') or (not rw and src.parent.parent==TASKS and src.name=='tree' and dst=='/app')):raise ValueError('Unsafe mount')
  a+=['--mount',f'type=bind,src={src},dst={dst}'+('' if rw else ',readonly')]
 if not background:arguments=['timeout','-k','5',str(limit-10),*arguments]
 return cmd(*a,IMAGES[i],*arguments,timeout=limit)
NODE=['react@19','react-dom@19','typescript@5','@types/react@19','@types/react-dom@19','esbuild@0.25','tsx@4','@types/node@24']
PYTHON=['fastapi>=0.115,<1','uvicorn>=0.34,<1','psycopg[binary]>=3.2,<4','httpx>=0.28,<1','pytest>=8,<10']
def provision(s,text=""):
 extra=extras(text)
 admit(4096,4096)
 d=space(s)
 for i,packages in enumerate([NODE,PYTHON]):
  dest=d/('js','py')[i]
  dest.mkdir(exist_ok=True)
  if (d/f'ready{i}').exists():
   if not extra[i]:continue
   packages=extra[i]
  else:packages=packages+extra[i]
  admit(2048,2048)
  args=['npm','install','--prefix','/libapp','--no-fund','--no-audit','--ignore-scripts','--registry=https://registry.npmjs.org',*packages] if not i else ['python','-m','pip','install','--disable-pip-version-check','--no-cache-dir','--only-binary=:all:','--upgrade','--target','/libapp',*packages]
  out=container(i,args,mounts=[(dest,'/libapp',True)],online=True,limit=420)
  (d/f'ready{i}').write_text(out)
 return 'Approved project packages installed.'
def ident(s,kind):return 'uc-'+name(s)+'-'+kind
def own(s,kind):
 n=ident(s,kind)
 p=sp.run(['docker','inspect','--type=container','-f','{{index .Config.Labels "um870.owner"}}',n],capture_output=True,text=True)
 if p.returncode:return False
 if p.stdout.strip()!='phase4b':raise RuntimeError('Name belongs to another service')
 return True
def stop(s,kind):
 if own(s,kind):cmd('docker','stop','-t','8',ident(s,kind))
def db(s):
 d=space(s)
 if own(s,'db'):return initdb(s)
 admit(2048,2048)
 for k in ('pgdata','socket'):(d/k).mkdir(exist_ok=True)
 container(2,['postgres','-c','listen_addresses=','-c','unix_socket_directories=/db','-c','shared_buffers=64MB','-c','max_connections=30'],mounts=[(d/'pgdata','/var/lib/postgresql/data',True),(d/'socket','/db',True)],background=ident(s,'db'),env=['POSTGRES_HOST_AUTH_METHOD=trust','POSTGRES_DB=postgres','PGHOST=/db','POSTGRES_INITDB_ARGS=--auth-local=trust'])
 for _ in range(60):
  time.sleep(.5)
  if (d/'socket/.s.PGSQL.5432').exists() and own(s,'db'):
   time.sleep(1)
   if (d/'socket/.s.PGSQL.5432').exists():return initdb(s)
 raise RuntimeError('Database unavailable')
def offline(s,kind):
 d=space(s)
 w=task(s)
 flags=['PYTHONPATH=/deps:/app','PYTHONDONTWRITEBYTECODE=1','PGHOST=/db','PGUSER=expense_app','PGDATABASE=expenses']
 files=[(w,'/app',False),(d/'py','/deps',False),(d/'socket','/db',False)]
 js=[(w,'/app',False),(d/'js','/tools',False),(d/'js/node_modules','/node_modules',False)]
 if kind=='node':
  return container(0,['sh','-ec','cd /app; /tools/node_modules/.bin/tsc --noEmit --target es2022 --moduleResolution bundler --module esnext --jsx react-jsx --skipLibCheck *.ts *.tsx; /tools/node_modules/.bin/tsx --test --experimental-test-coverage --test-coverage-include="**/app/**" --test-coverage-exclude="**/*.test.ts" *.test.ts'],mounts=js)
 if kind=='python':
  return container(1,['python','-B','-m','pytest','-v','--tb=short','-p','no:cacheprovider','/app'],mounts=files,env=flags)
 if kind=='build':
  out=d/'dist';out.mkdir(exist_ok=True)
  return container(0,['/tools/node_modules/.bin/esbuild','/app/main.tsx','--bundle','--minify','--outfile=/out/app.js'],mounts=js+[(out,'/out',True)])
 if kind=='serve':
  stop(s,'api')
  sock=d/'api';sock.mkdir(exist_ok=True)
  if (sock/'api.sock').is_socket():(sock/'api.sock').unlink()
  return container(1,['python','-B','-m','uvicorn','api:app','--app-dir','/app','--uds','/link/api.sock','--no-access-log'],mounts=files+[(sock,'/link',True)],env=flags,background=ident(s,'api'))
 raise ValueError('Unknown recipe')
def initdb(s):
 if (space(s)/'locked').exists():return
 a=['docker','exec',ident(s,'db'),'psql','-X','-v','ON_ERROR_STOP=1','-h','/db','-U','postgres','-d','postgres','-Atc']
 if not cmd(*a,"SELECT 1 FROM pg_roles WHERE rolname='expense_app'").strip():cmd(*a,'CREATE ROLE expense_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE')
 if not cmd(*a,"SELECT 1 FROM pg_database WHERE datname='expenses'").strip():cmd(*a,'CREATE DATABASE expenses OWNER expense_app')
 pg=space(s)/'pgdata'/'pg_hba.conf'
 if pg.is_symlink() or not pg.is_file() or pg.resolve()!=pg:raise ValueError('Unsafe DB policy')
 pg.write_text("local expenses expense_app trust\nlocal all all reject\n")
 cmd(*a,'SELECT pg_reload_conf()')
 (space(s)/'locked').touch()
def extras(text):
 result=[[],[]]
 for line in text.splitlines():
  if not line.strip():continue
  if len(line)>95:raise ValueError('Package name too long')
  if re.fullmatch(r'npm (?:@[a-z0-9_-]+/)?[a-z0-9][a-z0-9_.-]*@[0-9]+\.[0-9]+\.[0-9]+',line):result[0].append(line[4:])
  elif re.fullmatch(r'pip [a-zA-Z0-9][a-zA-Z0-9_.-]*==[0-9]+(?:\.[0-9]+){1,3}',line):result[1].append(line[4:])
  else:raise ValueError('Use npm name@1.2.3 or pip name==1.2.3')
 if sum(map(len,result))>12:raise ValueError('Maximum 12 extras per request')
 return result
