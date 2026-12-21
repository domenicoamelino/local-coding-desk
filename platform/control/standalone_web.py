"""Offline standalone site checks. No package install, host server or model code."""
from pathlib import Path
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile

from browser_check import IMAGE

LIMIT = 1024 * 1024
ASSET = re.compile(r'[A-Za-z0-9_-]{1,70}\.(?:css|js|mjs)$')
PRIVATE = re.compile(r'(?i)secret|token|keyfile|credential|password|private|^env')
SCRIPT = Path(__file__).with_name('standalone_probe.js')


def assets(root):
    root = Path(root)
    if root.resolve() != root:
        raise ValueError('Unsafe site root')
    files = {}
    folder = os.open(root, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in sorted(os.listdir(folder)):
            if name != 'index.html' and (not ASSET.fullmatch(name) or PRIVATE.search(name)):
                continue
            info = os.stat(name, dir_fd=folder, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > LIMIT:
                raise ValueError('Unsafe or oversized site file')
            with os.fdopen(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder),'rb') as src:
                current = os.fstat(src.fileno())
                if not os.path.samestat(info,current) or current.st_nlink != 1:
                    raise ValueError('Site changed during inspection')
                data = src.read(LIMIT+1)
            if len(data)!=info.st_size or b'\0' in data:
                raise ValueError('Invalid web source')
            data.decode('utf-8')
            files[name]=data
            if len(files)>24 or sum(map(len,files.values()))>4*LIMIT:
                raise ValueError('Site exceeds the offline validation budget')
    finally:
        os.close(folder)
    if 'index.html' not in files:
        raise ValueError('Missing index.html')
    return files


def version():
    return hashlib.sha256(Path(__file__).read_bytes()+SCRIPT.read_bytes()+IMAGE.encode()).hexdigest()


def proposal(root, request):
    root=Path(root)
    if not os.path.lexists(root/'index.html') or os.path.lexists(root/'package.json'):
        return
    files=assets(root)
    html=files['index.html']
    gantt=all(re.search(rb'\bid=["\x27]'+name+rb'["\x27]',html) for name in
              [b'chart',b'addStream',b'modalShade',b'cancelBtn',b'nextBtn',b'prevBtn'])
    theme=bool(re.search(r'(?i)\bthemes?\b',request))
    return dict(version=version(),files=sorted(files),gantt=gantt,
                theme=theme and bool(re.search(r'(?i)\bpresets?\b|predefined',request)),
                custom=theme and bool(re.search(r'(?i)customi[sz]|custom colou?r',request)),
                persist=theme and bool(re.search(r'(?i)persist|localstorage|across reloads',request)),
                transfer=theme and all(re.search(r'(?i)\b'+s,request) for s in ('import','export','json')))


def instructions(spec):
    rules=['Standalone web app. Work only in validated files from this existing inventory: '+', '.join(spec['files']),
           'Offline Chromium checks desktop and mobile, runtime errors, missing resources, layout and baseline pixels. No package install. Preserve existing controls and default appearance.']
    if spec['gantt']:
        rules.append('Preserve chart rendering, date navigation and the New Workstream dialog.')
    if spec['theme']:
        rules.append('Expose a button [data-theme-open] opening [data-theme-panel], at least two clickable [data-theme-preset] buttons and a [data-theme-apply] button. Apply must close the panel and change visible colors.')
        if spec['custom']:
            rules.append('The first input[type=color][data-theme-color] edits a visible color.')
        if spec['persist']:
            rules.append('Applied colors must survive reload.')
        if spec['transfer']:
            rules.append('Inside the panel provide [data-theme-export] for a JSON download and input[type=file][data-theme-import]. Reject malformed JSON, wrong structure and invalid colors without changing the current or saved theme.')
    return ' '.join(rules)


def run(root, spec, baseline, guard, lockfile):
    """Mount only checked static bytes. The browser has no network beyond loopback."""
    if spec['version']!=version():
        raise ValueError('Browser checks changed. Request fresh approval.')
    guard()
    with open(lockfile,'a') as lock, tempfile.TemporaryDirectory() as tmp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        files=assets(root)
        if sorted(files)!=spec['files'] or os.path.lexists(Path(root)/'package.json'):
            raise ValueError('Approved site inventory changed')
        dest=Path(tmp)
        for name,data in files.items():
            (dest/name).write_bytes(data)
        guard()
        cmd=['docker','run','--rm','--pull=never','--network=none','--init','--read-only',
             '--user',f'{os.getuid()}:{os.getgid()}','--cap-drop=ALL','--security-opt=no-new-privileges',
             '--memory=1g','--memory-swap=1g','--cpus=2','--pids-limit=150',
             '--tmpfs','/tmp:rw,nosuid,nodev,size=256m','-e','HOME=/tmp',
             '--mount',f'type=bind,src={dest},dst=/site,readonly',
             IMAGE,'timeout','-k','3','42','node','-e',SCRIPT.read_text(),
             json.dumps({**spec,'baseline':baseline is None})]
        proc=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
        guard()
    if proc.returncode or len(proc.stdout)>50000:
        raise RuntimeError('Offline Chromium unavailable or timed out. Check the pinned image and capacity.')
    result=json.loads(proc.stdout)
    if not result.get('ok'):
        raise BrowserFailure('Browser check failed at '+result['check'])
    if baseline is not None:
        for view in ('desktop','mobile'):
            a,b=baseline[view],result[view]
            if b['controls']<a['controls'] or b['overflow']>a['overflow']+24:
                raise BrowserFailure(view+' lost controls or increased horizontal overflow')
            if len(a['pixels'])!=len(b['pixels']) or not a['pixels']:
                raise BrowserFailure('Missing visual samples')
            delta=sum(abs(x-y) for x,y in zip(a['pixels'],b['pixels']))/(255*len(a['pixels']))
            if delta>.18:
                raise BrowserFailure(view+' default appearance changed substantially')
            b['difference']=round(delta*100,2)
    return result


class BrowserFailure(Exception):
    pass


def anchors(root):
    """Useful insertion landmarks for long single-line documents, without copying values."""
    text=assets(root)['index.html'].decode()
    hints=[]
    for token in ('</head>','</style>','</body>','</script>'):
        if text.count(token)==1:
            hints.append(token+' at line '+str(text.count('\n',0,text.index(token))+1))
    large=[str(i) for i,line in enumerate(text.split('\n'),1) if len(line)>8192]
    if large:
        hints.append('Oversized lines '+', '.join(large[:8])+'. Avoid broad reads. Inspect a short range of nearby lines using offset and limit. Never repeat a truncated read. Use unique landmarks for insertion.')
    # Provide only locations of known controls. A minified line may contain an
    # entire base64 image, so never include the surrounding HTML in this hint.
    for name in ('importBtn','exportBtn','addStream','modalShade','cancelBtn'):
        matches=list(re.finditer(r'''(?i)<(?:button|div|dialog)\b[^<>]{0,512}?\sid\s*=\s*["']'''+name+r'''["']''',text))
        if len(matches)==1:
            hints.append('#'+name+' at line '+str(text.count('\n',0,matches[0].start())+1))
    return 'Untrusted unique landmarks, verify before use: '+', '.join(hints)


def excerpts(changes):
    budget=max(200,5100//max(1,len(changes)))
    result={}
    for name,diff in changes.items():
        lines=diff.splitlines()
        short='\n'.join(line[:360] if len(line)<=360 else line[:180]+' ... [long line omitted] ... '+line[-145:] for line in lines)
        if len(short)>budget:
            short=short[:budget//2]+'\n[partial diff, manual review required]\n'+short[-budget//2:]
        result[name]=short
    return result


def summary(data):
    checks=['PASS offline Chromium']
    for name in ('desktop','mobile'):
        view=data[name]
        checks.append(f"{name} {view['controls']} controls, visual change {view['difference']}%")
    checks.extend(label for field,label in [('gantt','Gantt navigation and dialog'),('theme','preset colors'),
                  ('custom','custom color'),('persist','reload'),('transfer','JSON round trip and invalid import')]
                  if data.get(field))
    return ' | '.join(checks)
