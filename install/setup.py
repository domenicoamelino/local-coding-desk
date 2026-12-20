"""Stage a fresh Linux installation. No network provisioning, service start or live upgrade."""
from pathlib import Path
import os,sys,shutil,subprocess,secrets,argparse,ast,json
src=Path(__file__).resolve().parents[1]
def check():
 subprocess.run([sys.executable,'-B',str(src/'tools/check_team.py')],check=True)
 for f in (src/'platform').rglob('*.py'):
  ast.parse(f.read_bytes(),str(f))
 assert len((src/'install/images').read_text().splitlines())==3
 assert len(list((src/'install/units').glob('um870-*')))==7
 assert 'observed' in (src/'platform/control/milestone.py').read_text()
 assert (src/'platform/control/next_probe.js').is_file()
 assert 'next-resolve' in (src/'platform/control/next_profile.py').read_text()
 assert (src/'examples/next-profile-trial/package-lock.json').is_file()
 json.loads((src/'platform/web3/profile.json').read_text())
 print('Source and manifest OK')
def stage(root,owner):
 if not owner.strip() or any(c.isspace() for c in owner):raise ValueError('One exact Tailscale login required')
 if root.exists() or root.is_symlink():raise FileExistsError(root)
 os.umask(0o077)
 root.mkdir(mode=0o700)
 p=root/'platform'
 shutil.copytree(src/'platform',p)
 for rel in ['managed/tasks','managed/repos','web/data','control-state/projects','control-state/flows','control-state/checkpoints','control-state/acceptance','control-state/project-memory']:
  (root/rel).mkdir(parents=True,exist_ok=True)
 s=root/'control-state'
 (s/'identity').write_text(owner+'\n')
 (s/'host-profile').write_text('dedicated\n')
 (s/'smartini.key').write_bytes(secrets.token_bytes(32))
 for file in [root/'web/password',s/'operator',s/'viewer']:file.write_text(secrets.token_urlsafe(48)+'\n')
 for name in ['operations.jsonl','build.lock']:(s/name).touch()
 shutil.copyfile(src/'install/images',s/'images')
 shutil.copyfile(src/'install/standalone.py',p/'control/guard.py')
 # Keep port 11435 inside bubblewrap. Only the host side calls Ollama directly.
 for rel in ('control/architect.py','control/ops.py','control/escalation.py','control/team.py','web3/prepare.py','web3/relay.py'):
  file=p/rel
  text=file.read_text()
  assert '11435' in text
  file.write_text(text.replace('11435','11434'))
 for rel in ['phase4/task','phase4/launch','control/git-password','control/project-test','web3/start','web3/check']:
  (p/rel).chmod(0o700)
 print('Staged',root)
def install(owner):
 if sys.platform!='linux' or os.getuid()==0:raise SystemExit('Run as a dedicated Linux user')
 home=Path.home()
 if (home/'ai-platform').exists():raise SystemExit('Shared host detected. Never replace the shared policy.')
 units=home/'.config/systemd/user'
 files=list((src/'install/units').glob('um870-*'))
 if any((units/f.name).exists() or (units/f.name).is_symlink() for f in files):raise SystemExit('Existing units detected')
 for exe in ['git','bwrap','docker','tailscale','systemctl','curl','timeout','systemd-run']:
  if not shutil.which(exe):raise SystemExit('Missing '+exe)
 if not os.access(home/'.local/bin/opencode',os.X_OK):raise SystemExit('Missing OpenCode executable')
 subprocess.run(['/usr/bin/python3','-c','import jinja2'],check=True)
 root=home/'ai-coding'
 stage(root,owner)
 subprocess.run([root/'platform/phase4/task','blank','welcome'],check=True)
 (root/'managed/active').write_text('welcome\n')
 units.mkdir(exist_ok=True,parents=True)
 for f in files:shutil.copyfile(f,units/f.name)
 print('Units copied. Services remain stopped. Follow docs/index.html.')
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('--install',metavar='OWNER_LOGIN')
 args=parser.parse_args()
 check()
 if args.install:install(args.install)
