"""Windows project picker and reviewed source snapshots for local OpenCode."""
import difflib, json, os, re, stat, subprocess, tempfile, threading, http.server
from pathlib import Path
from connection import gateway
from activity import Activity
from gemma_context import OUTPUT
from turn import base, model, Relay

EXE=base/'tools/opencode-2.6.6/package/bin/opencode.exe'
STATE=base/'state/desk'
WORK=base/'sessions'
SKIP={'node_modules','vendor','venv','dist','build','coverage','target','__pycache__','bin','obj','out','opencode.json','opencode.jsonc','opencode.yaml','opencode.yml','opencode.toml','package-lock.json','yarn.lock','pnpm-lock.yaml'}
TEXT=set('md mdx html htm css scss sass less js jsx mjs cjs ts tsx vue svelte astro json yaml yml toml xml txt csv py pyw java kt go rs rb php c cc cpp h hpp cs fs sql swift sh ps1 bat cmd lua r dart scala ex exs erl clj zig ini conf properties graphql proto gradle tex ipynb'.split())
IMAGES={'png','jpg','jpeg','gif','webp','ico','woff','woff2'}
PRIVATE=re.compile(r'(?i)secret|password|credential|private.key|token|^id_(rsa|ed25519)|^env[.]')
def safe(path):
    info=path.lstat()
    return not (info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT) and (stat.S_ISDIR(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink==1))
def kind(path):
    if any(p.startswith('.') or p.lower() in SKIP or PRIVATE.search(p) for p in path.parts):return None
    ext=path.suffix.lower()[1:]
    if ext in IMAGES:return 'asset'
    if ext in TEXT or path.name.lower() in ('makefile','dockerfile','license','readme','gemfile'):return 'text'
def allowed(data):
    return (len(data)<=65536 and b'\0' not in data and not re.search(rb'data:[a-z0-9.+/-]+;base64,[a-z0-9+/]{8}',data,re.I)
        and not any(len(line)>1200 for line in data.decode('utf8').splitlines()))
def snapshot(src,root):
    inventory={}
    size=0
    omitted=[]
    def fail(err):raise err
    for folder,dirs,names in os.walk(src,onerror=fail):
        here=Path(folder)
        dirs[:]=[d for d in dirs if not d.startswith('.') and d.lower() not in SKIP and not PRIVATE.search(d) and safe(here/d)]
        for name in names:
            path=here/name
            rel=path.relative_to(src)
            typ=kind(rel)
            if not typ or not safe(path) or path.stat().st_size>(2097152 if typ=='asset' else 65536):
                omitted.append(rel);continue
            data=path.read_bytes()
            if typ=='text':
                try:
                    if not allowed(data):omitted.append(rel);continue
                except UnicodeError:omitted.append(rel);continue
            size+=len(data)
            if size>64*1024*1024 or len(inventory)>=3000:raise ValueError('Select a smaller project or subfolder (64 MiB / 3000 files).')
            dest=root/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
            inventory[rel]=data
    print(f'{len(inventory)} files copied. {len(omitted)} files skipped, plus excluded directories.')
    if omitted:print('Skipped examples:',', '.join(map(str,omitted[:5])))
    if Path('AGENTS.md') in inventory:print('Project AGENTS.md included.')
    return inventory

def check_target(src,rel,old):
    if rel.is_absolute() or '..' in rel.parts or kind(rel)!='text':raise ValueError('Unsafe file')
    path=src/rel
    if not safe(src) or path.resolve()!=path:raise ValueError('Project path changed')
    if old is None:
        if os.path.lexists(path):raise ValueError('File already exists or was excluded')
    elif not safe(path) or path.read_bytes()!=old:raise ValueError('Source changed during session')
    return path

def apply_changes(src,root,inventory,confirm=input):
    for folder,dirs,names in os.walk(root):
        here=Path(folder)
        dirs[:]=[d for d in dirs if safe(here/d) and not d.startswith('.')]
        for name in names:
            file=here/name
            rel=file.relative_to(root)
            if kind(rel)!='text' or not safe(file):continue
            try:
                if file.stat().st_size>65536:raise ValueError('File too large')
                data=file.read_bytes()
                old=inventory.get(rel)
                if old==data:continue
                if not allowed(data):raise ValueError('Unsupported text')
                path=check_target(src,rel,old)
                print('\nTarget:',path)
                changes=difflib.unified_diff((old or b'').decode().splitlines(True),data.decode().splitlines(True),'original','proposed')
                for line in changes:print(ascii(line)[1:-1])
                if confirm('Type APPLY to save this file, otherwise Enter to skip: ')!='APPLY':continue
                check_target(src,rel,old)
                if old is None:
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with path.open('xb') as f:f.write(data)
                else:
                    backup=root.parent/'originals'/rel
                    backup.parent.mkdir(parents=True,exist_ok=True)
                    backup.write_bytes(old)
                    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:tmp.write(data)
                    check_target(src,rel,old)
                    os.replace(tmp.name,path)
                print('Saved',rel)
            except (ValueError,OSError) as exc:print('Skipped',rel,exc)
    for rel in inventory:
        if not (root/rel).exists():print('Deletion ignored:',rel)

def profile(port,mode,model=model):
    rules=[dict(action='*',resource='*',effect='deny'),dict(action='read',resource='*',effect='allow')]
    for ext in sorted(IMAGES):rules.append(dict(action='read',resource='*.'+ext,effect='deny'))
    if mode!='Review':rules.append(dict(action='edit',resource='*',effect='ask'))
    provider=dict(name='Minisforum',package='@opencode/ai/providers/openai-compatible',
        settings=dict(baseURL=f'http://127.0.0.1:{port}/v1'),
        models={model:dict(name=model,capabilities=dict(tools=True,input=['text'],output=['text']),limit=dict(context=262144,output=OUTPUT))})
    return dict(model='local/'+model,small_model='local/'+model,default_agent='plan',providers=dict(local=provider),
        policies=[dict(action='provider.use',resource='*',effect='deny'),dict(action='provider.use',resource='local',effect='allow')],permissions=rules)

class Quiet(Relay):
    def log_message(self,*args):pass

def choose(title):
    import tkinter as tk
    from tkinter import filedialog
    window=tk.Tk()
    window.withdraw()
    window.attributes('-topmost',True)
    try:value=filedialog.askdirectory(parent=window,title=title,mustexist=True)
    finally:window.destroy()
    return Path(value) if value else None

def clone_url(url):
    m=re.fullmatch(r'https://github\.com/([\w-]+)/([\w.-]+)/?',url,re.ASCII)
    if not m or m[2].startswith('.'):raise ValueError('Use a public https://github.com/owner/repository URL.')
    return m[1],m[2].removesuffix('.git')

def project(action,settings):
    if action=='1':return choose('Open a trusted local project')
    if action=='4':
        recent=settings['recent']
        for number,path in enumerate(recent,1):print(number,path)
        if not recent:print('No recent projects yet.');return
        n=input('Project number: ')
        if n in map(str,range(1,len(recent)+1)):return Path(recent[int(n)-1])
        return
    if action not in ('2','3'):return
    if action=='3':
        owner,name=clone_url(input('Public GitHub URL: ').strip())
        url=f'https://github.com/{owner}/{name}.git'
    else:name=input('New folder name: ').strip()
    if not re.fullmatch(r'[\w-][\w .-]{0,90}',name) or name.endswith('.') or Path(name).is_reserved():raise ValueError('Invalid folder name')
    parent=choose('Select parent directory')
    if not parent:return
    dest=parent/name
    if os.path.lexists(dest):raise ValueError('Destination already exists')
    if action=='2':dest.mkdir()
    else:
        print(url,'->',dest)
        if input('Type CLONE to download: ')!='CLONE':return
        subprocess.run(['git','-c','core.hooksPath=NUL','-c','protocol.allow=never','-c','protocol.https.allow=always',
            'clone','--no-recurse-submodules','--',url,str(dest)],check=True,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'})
    return dest
