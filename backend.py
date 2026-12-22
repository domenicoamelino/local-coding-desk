"""Only local operator configuration can select the SSH destination and server policy."""
import json, os, re
from pathlib import Path
CONFIG=Path(__file__).resolve().with_name('backend.local.json')
from functools import lru_cache
@lru_cache(maxsize=1)
def load(path=CONFIG):
    if not path.is_file():
        raise RuntimeError('Missing backend.local.json. Run Setup.cmd and configure the SSH destination.')
    data=json.loads(path.read_text('utf-8-sig'))
    if not isinstance(data,dict) or set(data)!={'profile','destination'}:
        raise ValueError('Expected profile and destination only')
    if data['profile'] not in ('smartini','dedicated-ollama'):
        raise ValueError('Unknown server profile')
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*@[A-Za-z0-9][A-Za-z0-9.-]*',str(data['destination'])):
        raise ValueError('Set destination to user@hostname or user@IPv4')
    return data
def ssh():
    return [str(Path(os.environ['WINDIR'])/'System32/OpenSSH/ssh.exe'),'-F','none','-T','-a','-x',
            '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8']
def remote_port(cfg):
    return {'smartini':11435,'dedicated-ollama':11434}[cfg['profile']]
