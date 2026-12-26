"""Portable snapshot protocol. Paths always originate at the selected device."""
from pathlib import Path
import base64
import hashlib
import json
import os
import re
import secrets
import stat
import tempfile

LIMIT=8*1024*1024
COUNT=150
EXT=set('html css js mjs ts tsx jsx json py svg md mdx txt png jpg jpeg webp gif ico woff woff2'.split())
SKIP=set('node_modules dist build coverage target __pycache__ venv vendor out cache'.split())
BLOCK={'agents.md','opencode.json','opencode.jsonc','credentials.json','secrets.json','settings.local.json','desktop.ini'}
ID=re.compile('[a-f0-9]{12}')


def check(name):
    parts=name.split('/')
    if (len(name)>220 or len(parts)>15 or Path(name).suffix[1:].lower() not in EXT
        or parts[-1].lower() in BLOCK):
        raise ValueError('Unsupported file')
    for s in parts:
        if (not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_. -]{0,95}',s) or s.endswith((' ','.'))
            or s.lower() in SKIP or re.fullmatch(r'(?i)con|prn|aux|nul|com\d|lpt\d',s.split('.')[0])):
            raise ValueError('Unsafe path')
    return name


def names(items):
    if len(items)>COUNT:raise ValueError('Maximum 150 source files')
    seen={}
    for n in items:
        check(n)
        parts=n.split('/')
        for i in range(len(parts)):
            p='/'.join(parts[:i+1])
            if seen.setdefault(p.casefold(),p)!=p or (p!=n and p in items):
                raise ValueError('Ambiguous path')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    return {n:digest(b) for n,b in files.items()}


def pack(files):
    names(files)
    if sum(map(len,files.values()))>LIMIT:raise ValueError('Maximum 8 MiB')
    return {n:base64.b64encode(b).decode() for n,b in files.items()}


def unpack(data):
    names(data)
    files={n:base64.b64decode(b,validate=True) for n,b in data.items()}
    if sum(map(len,files.values()))>LIMIT:raise ValueError('Maximum 8 MiB')
    return files


def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)


def safe(root,name):
    p=root
    for part in check(name).split('/'):
        p=p/part
        if p.is_symlink() or p.exists() and linked(p):raise ValueError('Linked path refused')
    if p.exists() and (not p.is_file() or p.stat().st_nlink!=1):raise ValueError('Expected regular file')
    return p


def scan(root):
    if not root.is_dir() or linked(root) or root==Path(root.anchor) or root==Path.home():
        raise ValueError('Choose a project directory')
    files={}
    omitted=[]
    size=0
    def fail(err):raise err
    for d,dirs,entries in os.walk(root,onerror=fail):
        for name in list(dirs):
            if name.startswith('.') or name.lower() in SKIP or linked(Path(d)/name):
                dirs.remove(name)
                omitted.append(name+'/')
        for file in entries:
            n=(Path(d)/file).relative_to(root).as_posix()
            try:p=safe(root,n)
            except ValueError:
                omitted.append(n)
                continue
            size+=p.stat().st_size
            if size>LIMIT or len(files)>=COUNT:raise ValueError('Above 150 files or 8 MiB')
            data=p.read_bytes()
            if re.search(rb'-----BEGIN (?:\w+ )?PRIVATE KEY|sk-[A-Za-z0-9_-]{20,}|(?i:password|api_key|secret)\s*[:=]\s*["\x27][^\s]{6,}',data):
                raise ValueError('Possible credential in '+n)
            files[n]=data
    names(files)
    return files,omitted


def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t:
        t.write(data)
        t.flush()
        os.fsync(t.fileno())
    try:os.replace(t.name,path)
    finally:Path(t.name).unlink(missing_ok=True)


def save(path,data):
    atomic(path,json.dumps(data).encode())


def apply(root,base,result,archive):
    """Check all touched files before writing. Persist originals once for safe replay."""
    if not root.is_dir() or linked(root) or root.resolve()!=root:raise ValueError('Folder moved')
    final=manifest(result)
    names(set(base)|set(final))
    todo=[]
    for n in sorted(set(base)|set(final)):
        if base.get(n)==final.get(n):continue
        p=safe(root,n)
        current=digest(p.read_bytes()) if p.exists() else None
        if current==final.get(n):continue
        if current!=base.get(n):raise ValueError('Conflict in '+n)
        todo.append((n,p))
    if not todo:return
    for n,p in todo:
        if n in base:
            src=p.read_bytes()
            if digest(src)!=base[n]:raise ValueError('Conflict in '+n)
            backup=archive/'original'/n
            if not backup.exists():atomic(backup,src)
            if digest(backup.read_bytes())!=base[n]:raise ValueError('Invalid backup')
    save(archive/'manifest.json',dict(before=base,after=final,folder=str(root)))
    for n,p in todo:
        p=safe(root,n)
        if (digest(p.read_bytes()) if p.exists() else None)!=base.get(n):raise ValueError('Conflict in '+n)
        if n not in result:p.unlink()
        else:atomic(p,result[n])
    for n,p in todo:
        if (digest(p.read_bytes()) if p.exists() else None)!=final.get(n):raise ValueError('Delivery incomplete')
