from runtime import *
import tempfile,shlex
def git(s,*args,index=None):
 env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','GIT_CONFIG_GLOBAL':'/dev/null','GIT_CONFIG_NOSYSTEM':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0'}
 if args[0]=='push':
  target=args[2]
  if not re.fullmatch('https://github[.]com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',target):raise ValueError('No approved destination')
  token=STATE/'git'/target.split('/')[-2]/(target.split('/')[-1].removesuffix('.git')+'.token')
  if not token.is_file() or token.resolve()!=token or token.stat().st_mode & 0o077:raise ValueError('Repository-specific GitHub credential is not installed with mode 0600')
  env.update(GIT_ASKPASS=str(PLAT/'control/git-password'),APPROVED_GITHUB_FILE=str(token))
 if index:env['GIT_INDEX_FILE']=str(index)
 return sp.check_output(['git','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false','-c','http.followRedirects=false','-c','protocol.allow=never','-c','protocol.https.allow=always','-c','user.useConfigOnly=true',*args],cwd=task(s),env=env,text=True,timeout=60)
def head(s):
 return git(s,'for-each-ref','--format=%(objectname)','refs/heads/agent/'+name(s)).strip()
def review(s):
 return git(s,'status','--porcelain','-uall')[:5000]+git(s,'diff','--no-ext-diff','--no-textconv')[:30000]
def intent(s,op,files,message):
 if op not in ('commit','push') or git(s,'branch','--show-current').strip()!='agent/'+s:raise ValueError('Wrong operation or branch')
 h=head(s)
 if op=='push':
  if not h or h==json.loads((TASKS/s/'info').read_text()).get('original',json.loads((TASKS/s/'info').read_text())['head']):raise ValueError('No new task commit to push')
  url=git(s,'remote','get-url','origin').strip()
  if not re.fullmatch('https://github[.]com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',url):raise ValueError('Only registered GitHub HTTPS destinations')
  return dict(action=op,task=s,branch='agent/'+s,commit=h,url=url)
 files=sorted(set(files.splitlines()))
 if not files or not message.strip() or len(message)>300:raise ValueError('Select paths and supply a message')
 for path in files:
  if not re.fullmatch('[a-zA-Z0-9_][a-zA-Z0-9_./-]*',path) or '..' in path or '.git' in path or re.search(r'(?i)(secret|credential|password|\.pem|\.key|\.env)',path):raise ValueError('Restricted path')
  f=task(s)/path
  if f.resolve()!=f or not f.is_file() or f.stat().st_size>500000:raise ValueError('Select small regular files only')
 with tempfile.TemporaryDirectory() as td:
  idx=Path(td)/'index'
  if h:git(s,'read-tree',h,index=idx)
  git(s,'add','--',*files,index=idx)
  diff=git(s,'diff','--cached','--no-ext-diff','--no-textconv',index=idx)
  if not diff or len(diff)>60000 or 'Binary files' in diff:raise ValueError('No reviewable text changes')
  return dict(action=op,task=s,branch='agent/'+s,parent=h,files=files,message=message,diff=diff,tree=git(s,'write-tree',index=idx).strip())
def execute(plan,phrase):
 import fcntl
 with open(BASE/"managed/lock","a") as lk:
  fcntl.flock(lk,fcntl.LOCK_EX)
  return approved(plan,phrase)
def approved(plan,phrase):
 s=plan['task'];op=plan['action']
 if phrase!=op.upper()+' agent/'+s:raise ValueError('Explicit confirmation required')
 if (BASE/'managed/active').read_text().strip()==s:raise ValueError('Switch away from this task before approving')
 if intent(s,op,'\n'.join(plan.get('files',[])),plan.get('message',''))!=plan:raise ValueError('Approval expired because content changed')
 if op=='push':return git(s,'push','--porcelain',plan['url'],plan['commit']+':refs/heads/'+plan['branch'])
 if git(s,'diff','--cached','--name-only'):raise ValueError('Index contains staged files')
 author=(STATE/'author').read_text().strip().splitlines()
 if len(author)!=2:raise ValueError('Configure owner name and email')
 with tempfile.TemporaryDirectory() as td:
  idx=Path(td)/'index';git(s,'read-tree',plan['tree'],index=idx)
  result=git(s,'-c','user.name='+author[0],'-c','user.email='+author[1],'commit','--no-gpg-sign','-m',plan['message'],index=idx)
  git(s,'read-tree','HEAD')
  refresh_view(s)
  return result
def refresh_view(s):
 d=TASKS/name(s)
 info=json.loads((d/'info').read_text())
 h=head(s)
 if not h or active_name()==s:raise ValueError('Refresh only inactive committed tasks')
 view=d/('snapshot-'+secrets.token_hex(6))
 repo=BASE/'managed/repos'/name(info['repo'])
 env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'}
 def call(*args):sp.run(['git','-c','core.hooksPath=/dev/null',*args],check=True,cwd=d,env=env,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
 call('clone','--no-local','--no-checkout','--single-branch','--branch','agent/'+s,repo,view)
 call('-C',view,'remote','remove','origin');call('-C',view,'read-tree','HEAD')
 info.setdefault('original',info['head']);info['head']=h
 (d/'view').rename(d/('previous-'+secrets.token_hex(6)))
 view.rename(d/'view')
 (d/'info.next').write_text(json.dumps(info));(d/'info.next').replace(d/'info')
def active_name():return (BASE/'managed/active').read_text().strip()
