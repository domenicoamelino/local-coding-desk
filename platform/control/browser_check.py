"""Ephemeral offline build and browser. No editor, secrets, database or preview mounts."""
import runtime as rt,os,tempfile,re
from pathlib import Path
IMAGE='mcr.microsoft.com/playwright@sha256:f1e7e01021efd65dd1a2c56064be399f3e4de00fd021ac561325f2bfbb2b837a'
def probe(s,category,work=None):
 if s!='expense-validation' or not re.fullmatch('[A-Za-z]{2,30}',category):raise ValueError('Unsupported browser check')
 d=rt.space(s)
 with tempfile.TemporaryDirectory(dir=d.parent) as tmp:
  out=Path(tmp)
  rt.container(0,['/tools/node_modules/.bin/esbuild','/app/main.tsx','--bundle','--minify','--outfile=/out/app.js'],mounts=[(work or rt.task(s),'/app',False),(d/'js','/tools',False),(d/'js/node_modules','/node_modules',False),(out,'/out',True)],limit=45)
  f=out/'app.js'
  if not f.is_file() or f.is_symlink() or f.stat().st_size>4000000:raise ValueError('Unexpected build')
  result=rt.cmd('docker','run','--rm','--pull=never','--network=none','--init','--read-only','--user',f'{os.getuid()}:{os.getgid()}','--cap-drop=ALL','--security-opt=no-new-privileges','--memory=1g','--memory-swap=1g','--cpus=2','--pids-limit=160','--tmpfs','/tmp:rw,nosuid,nodev,size=256m','-e','HOME=/tmp','--mount',f'type=bind,src={f},dst=/fixture/app.js,readonly',IMAGE,'timeout','-k','3','25','node','-e',Path(__file__).with_name('probe.js').read_text(),category,timeout=40)
  if result.strip()!='PASS browser':raise ValueError('Browser check incomplete')
  return 'PASS browser selector, transaction, category and total with synthetic API'
