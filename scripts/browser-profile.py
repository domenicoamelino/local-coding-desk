"""Install the pinned Moby syscall baseline for Desk browser workers only."""
import os,hashlib,json,sys
from pathlib import Path
from urllib.request import urlopen
os.umask(0o077)
if not os.environ.get('LCD_HOME'):sys.exit('Set LCD_HOME to the private Desk data directory')
raw=Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urlopen('https://raw.githubusercontent.com/moby/profiles/main/seccomp/default.json',timeout=15).read()
if hashlib.sha256(raw).hexdigest()!='3320527d4568265ac97a077609b1bfd4cfd0d789eeb9239b7e094b1526675406':
    sys.exit('Unrecognized Docker baseline. Review upstream before updating the pin.')
d=json.loads(raw)
d['syscalls'].append(dict(names=['chroot'],action='SCMP_ACT_ALLOW'))
for name in ['clone','unshare']:
 d['syscalls'].append(dict(names=[name],action='SCMP_ACT_ALLOW',args=[dict(index=0,value=0x0e020000,valueTwo=0,op='SCMP_CMP_MASKED_EQ')]))
target=Path(os.environ['LCD_HOME'])/'chromium-seccomp.json'
data=json.dumps(d).encode()
if hashlib.sha256(data).hexdigest()!='50cdd024e231137b3bf2c8034aede14240939e650b109897c8283e2077fe1d96':sys.exit('Unexpected browser profile')
if target.exists() and target.read_bytes()!=data:sys.exit('Refusing to overwrite an existing profile')
target.write_bytes(data)
print(target)
