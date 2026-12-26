"""Silent laptop companion. No listener, shell or SSH client."""
import json,sys,time,os,socket
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'apps/server'))
import companion


def connection(profile):
    p=json.loads(profile.read_text(encoding='utf-8-sig'))
    ident=companion.sf.digest('/'.join(p[k] for k in ('host','root','data')).encode())[:16]
    return Path.home()/'.local-coding-desk'/ident


def lock(folder):
    stream=(folder/'companion.lock').open('a+b')
    stream.seek(0)
    if os.name=='nt':
        import msvcrt
        msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return stream


def main():
    home=connection(BASE/'config/desk.local.json')
    if not (home/'device').is_file():raise SystemExit('Pair the folder profile first')
    if sys.argv[1:]==['--id']:
        print(companion.sf.digest((home/'device').read_text().strip().encode()))
        return
    try:handle=lock(home)
    except OSError:return
    settings=home/'https.json'
    target=json.loads(settings.read_text(encoding='utf-8-sig'))
    client=companion.Client(home,target['origin'])
    if client.device!=target['device']:raise SystemExit('Device mismatch')
    client.version='6G.1 script'
    last=None
    last_write=0
    while settings.exists():
        state='connected'
        try:
            client.tick()
        except Exception as err:
            state='waiting-'+type(err).__name__
        if state!=last or time.time()-last_write>30:
            last_write=time.time()
            companion.sf.save(home/'companion-status.json',dict(pid=os.getpid(),state=state,time=last_write))
            last=state
        time.sleep(3 if state=='connected' else 10)
    handle.close()


if __name__=='__main__':main()
