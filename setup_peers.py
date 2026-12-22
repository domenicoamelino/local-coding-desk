"""Install the exact Windows OpenCode binary tested with Peers. No global installation."""
from pathlib import Path
import base64,hashlib,io,os,platform,shutil,subprocess,sys,tarfile,tempfile,urllib.request
ROOT=Path(__file__).resolve().parent
VERSION='2.6.6'
URL=f'https://registry.npmjs.org/@opencode/cli-windows-x64/-/cli-windows-x64-{VERSION}.tgz'
SHA512='PGGyLji6i8ZIsHosbWNr0fTdqwNJ29O/R+H1Y0UZmev0aev/oc/l3YmFxTjT1RU7GH+haIrzBgc03Ag6eBn3GA=='
SHA256='0288c42bedd7c7694e382157f9cbb1b1ea98881b90247ba6c993eed02539cb9b'
def install():
    import tkinter,sqlite3
    if sys.platform!='win32' or platform.machine().lower() not in ('amd64','x86_64') or sys.version_info<(3,12):
        raise SystemExit('Use Windows x64 with Python 3.12 and Tcl/Tk.')
    import backend,desk,peers_runtime
    if not Path(backend.ssh()[0]).is_file():raise SystemExit('Install Windows OpenSSH Client.')
    env=peers_runtime.environment()
    node=shutil.which('node.exe',path=env['PATH'])
    if not node or int(subprocess.check_output([node,'-p','process.versions.node.split(".")[0]']))<24:
        raise SystemExit('Install Node.js 24 and open a new terminal.')
    desk.WORK.mkdir(exist_ok=True)
    desk.STATE.mkdir(parents=True,exist_ok=True)
    exe=desk.EXE
    if not exe.exists():
        print('Downloading',URL,flush=True)
        with urllib.request.urlopen(URL,timeout=120) as res:archive=res.read()
        if hashlib.sha512(archive).digest()!=base64.b64decode(SHA512):raise SystemExit('Unexpected OpenCode archive digest.')
        with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as package:
            member=package.getmember('package/bin/opencode.exe')
            if not member.isfile():raise SystemExit('Missing executable')
            binary=package.extractfile(member).read()
        if hashlib.sha256(binary).hexdigest()!=SHA256:raise SystemExit('Unexpected executable digest.')
        exe.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
            candidate=Path(tmp)/'opencode.exe'
            candidate.write_bytes(binary)
            candidate.rename(exe)
    with exe.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SHA256:raise SystemExit('OpenCode digest mismatch. Review the existing file.')
    subprocess.run([exe,'--version'],check=True,env=env)
    if not backend.CONFIG.exists():
        shutil.copyfile(ROOT/'backend.example.json',backend.CONFIG)
        print('Edit backend.local.json using the README before connecting.')
    print('Local runtime ready. Existing settings and sessions preserved.')
if __name__=='__main__':install()
