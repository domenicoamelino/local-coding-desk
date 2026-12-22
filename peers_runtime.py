import backend
"""Process-local runtime discovery and protected Peers cold starts."""
import os,sys,subprocess,shutil
from pathlib import Path

class AdmissionError(RuntimeError):pass

def environment(base=None):
    env={k:v for k,v in (os.environ if base is None else base).items()
         if not k.startswith('OPENCODE_')}
    key=next((k for k in env if k.upper()=='PATH'),'PATH')
    dirs=[Path(d.strip('"')) for d in env.get(key,'').split(os.pathsep) if Path(d.strip('"')).is_absolute()]
    dirs.extend([Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'nodejs',
        Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin'])
    found=None
    for folder in dirs:
        node=folder/'node.exe'
        if not node.is_file():continue
        try:
            v=subprocess.run([str(node),'--version'],cwd=folder,env=env,capture_output=True,text=True,timeout=6,check=True)
            version=v.stdout.strip()
            if not version.startswith('v'):continue
        except (OSError,subprocess.SubprocessError):continue
        found=folder
        print('Node.js',version,node,flush=True)
        break
    if not found:print('Node.js unavailable. JavaScript checks cannot run. Install Node or repair PATH before retrying.',flush=True)
    env[key]=os.pathsep.join(dict.fromkeys(str(d) for d in ([found] if found else [])+[Path(sys.executable).parent]+dirs))
    print('Python',sys.version.split()[0],sys.executable,'| npm',shutil.which('npm.cmd',path=env[key]) or 'unavailable',flush=True)
    return env

def admit(loaded):
    cfg=backend.load()
    if cfg['profile']=='dedicated-ollama':
        return
    need=2048 if loaded else 41000
    try:
        p=subprocess.run(backend.ssh()+[cfg['destination'],
            f"cd ~/planbuild-pilot && python3 -B -c 'import service; service.guard.admit({need},512)'"],
            capture_output=True,text=True,timeout=25)
    except (OSError,subprocess.TimeoutExpired) as e:
        raise AdmissionError('Could not reach the UM870 admission check. Check SSH and Tailscale.') from e
    if p.returncode:
        reason=next((x for x in ('memory reserve','SMARTINI policy','worker or ingestion','storage','CPU busy','protected service','service health','private routes') if x in p.stderr),'UM870 health check unavailable')
        raise AdmissionError('Coding paused by the UM870 resource guard ('+reason+'). Retry when ready. No model was switched.')

