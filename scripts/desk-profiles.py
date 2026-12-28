"""Register only installed, local, tool-capable 128K profiles. No model loads."""
import argparse
import json
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

PROFILES={'qwen36-opencode:128k':True,'qwen3coder-opencode:128k':False,'gemma4-opencode:128k':True}

def check(model,vision):
    request=Request('http://127.0.0.1:11434/api/show',data=json.dumps({'model':model}).encode(),
                    headers={'Content-Type':'application/json'})
    with urlopen(request,timeout=10) as response:
        info=json.load(response)
    params=dict(s.split(None,1) for s in info['parameters'].splitlines() if len(s.split(None,1))==2)
    if params.get('num_ctx')!='131072' or params.get('num_predict')!='8192':
        raise ValueError('Check context and generation limit for '+model)
    caps=info['capabilities']
    if 'tools' not in caps or ('vision' in caps)!=vision:
        raise ValueError('Unexpected capabilities for '+model)
    print(model,'128K / 8192', 'vision' if vision else 'text')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--register',action='store_true')
    args=parser.parse_args()
    for model,vision in PROFILES.items():check(model,vision)
    if args.register:
        target=Path(os.environ['LCD_HOME'])/'web/models.json'
        data=json.loads(target.read_text()) if target.exists() else {}
        data.update(dict.fromkeys(PROFILES,131072))
        with tempfile.NamedTemporaryFile(dir=target.parent,mode='w',delete=False) as out:
            json.dump(data,out)
        os.replace(out.name,target)
