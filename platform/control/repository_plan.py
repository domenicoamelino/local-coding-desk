"""Read bounded repository metadata without running project code or sending source."""
import os, re, stat, json
from collections import Counter

PATH = re.compile(r'[A-Za-z0-9_-][A-Za-z0-9_.-]{0,80}')
SKIP = re.compile(r'node_modules|__pycache__|dist|build|vendor|coverage|venv|target|.*(?:password|private|secret|credential|token|keyfile).*',re.I)
SOURCE = re.compile(r'\.(py|js|jsx|tsx|ts|mjs|cjs|mdx|md|css|html|rs|go|java|rb)$')
TOOLS = {'next','react','vue','vite','typescript','jest','vitest','astro','tailwindcss','@next/mdx','@playwright/test'}


def inspect(tree, goal):
    if tree.is_symlink() or not tree.is_dir():
        raise ValueError('invalid root')
    paths, tools, counts = [], set(), Counter()
    budget = 1200
    for folder, dirs, files, fd in os.fwalk(tree,follow_symlinks=False):
        level = os.path.relpath(folder,tree)
        if level=='.':
            level=''
        dirs[:] = sorted(n for n in dirs if PATH.fullmatch(n) and not SKIP.fullmatch(n))[:32] if level.count('/')<3 else []
        budget -= 1
        for name in sorted(files):
            budget -= 1
            if budget<0:
                break
            if not PATH.fullmatch(name) or SKIP.fullmatch(name):
                continue
            st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
                continue
            path=os.path.join(level,name)
            if name=='package.json' and st.st_size<=131072:
                with os.fdopen(os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
                    if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                        raise ValueError('changed file')
                    try:
                        pkg=json.loads(f.read(131073))
                    except (ValueError,UnicodeError):
                        continue
                if isinstance(pkg,dict):
                    for key in ('dependencies','devDependencies'):
                        if isinstance(pkg.get(key),dict):
                            tools.update(TOOLS.intersection(pkg[key]))
                paths.append(path)
            elif SOURCE.search(name):
                counts[name.rsplit('.',1)[1]]+=1
                paths.append(path)
                if name.startswith('test_') and name.endswith('.py'):
                    tools.add('test_*.py')
                if '.test.' in name:
                    tools.add('*.test.*')
        if budget<0:
            break
    words=set(re.findall(r'[a-z0-9]{3,}',goal.lower()))
    def rank(path):
        return (path not in goal, -len(words.intersection(re.findall('[a-z0-9]+',path.lower()))),len(path),path)
    return dict(files=sorted(paths,key=rank)[:18],patterns=sorted(tools),extensions=dict(counts),partial=budget<0 or len(paths)>18)


class Changed(ValueError):
    pass


def plan(c,ip,scope,text,suite,old=None,edit=''):
    digest=c.fingerprint(scope)
    if not digest or (old and old.get('snapshot')!=digest):
        raise Changed
    facts=inspect(c.task(scope),text+' '+edit)
    draft=ip.generate(scope,text,suite,old,edit,facts)
    if c.active()!=scope or c.fingerprint(scope)!=digest:
        raise Changed
    draft.update(snapshot=digest,repository=facts)
    return draft


def summary(d):
    facts=d.get('repository')
    if not facts:
        return 'Legacy draft. Start a fresh request before approval.'
    types=', '.join(f"{n} .{ext}" for ext,n in sorted(facts['extensions'].items()))
    items=', '.join(chr(96)+p+chr(96) for p in (facts['patterns']+facts['files'][:6]))
    return ('**Workspace evidence** · '+(types or 'no recognized source files')+
            (' · partial inventory' if facts['partial'] else '')+'\n\n'+(items or 'No matching paths')+
            '\n\nSnapshot '+d['snapshot'][:10]+' · file names and recognized tools only.')
