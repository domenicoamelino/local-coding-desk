"""Read the current session's matching OpenCode tool events. Never change its database."""
import json,re,sqlite3
from pathlib import Path
from activity import failed
DB=Path(__file__).resolve().parent/'state/desk/data/opencode/opencode.db'

def results(root,ids,db=DB):
    if not ids or not db.is_file():return {}
    ids=list(ids)[-50:]
    query="""select p.call_id,p.data from session_part p join session_v2 s on s.id=p.session_id
        where s.directory=? collate nocase and p.type='tool' and p.call_id in ("""+','.join('?'*len(ids))+')'
    c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,timeout=.25)
    try:
        return {key:json.loads(data)['state'] for key,data in c.execute(query,[root.resolve().as_posix(),*ids])}
    finally:c.close()

def inspect(messages,root,log):
    # Bound this scan to one user turn. Never treat a successful read as a repair.
    start=max((i for i,m in enumerate(messages) if m.get('role')=='user'),default=0)
    tail=messages[start:]
    names={c['id']:c['function'] for m in tail for c in m.get('tool_calls') or []}
    try:events=results(root,names)
    except (sqlite3.Error,ValueError,KeyError,OSError):
        events={}
    failures={}
    active=None
    for m in tail:
        key=m.get('tool_call_id')
        if m.get('role')!='tool' or key not in names:continue
        state=events.get(key,{})
        if state.get('status')=='error':m['is_error']=True
        if names[key]['name']!='edit':continue
        args=state.get('input') or names[key].get('arguments',{})
        if isinstance(args,str):
            try:args=json.loads(args)
            except ValueError:continue
        if not isinstance(args,dict):continue
        path=args.get('path') or args.get('filePath')
        if not isinstance(path,str):continue
        path=path.replace('\\','/').lower()
        msg=str(state.get('error',{}))+' '+str(m.get('content',''))[:1024]
        if state.get('status')=='completed' or not failed(m) and not re.search('(?i)could not find oldstring',msg):
            failures.pop(path,None)
            if path==active:active=None
            continue
        if not re.search(r'(?i)oldstring|must match exactly|ambiguous match',msg):continue
        m['is_error']=True
        active=path
        failures[path]=failures.get(path,0)+1
    count=failures.get(active,0)
    if count in (1,2):
        strategy=('Inspect the current file at the failed location using a short read. Do not retry the same block.' if count==1 else
                  'Abandon block replacement. Select one unique single line or token from the last read. Preserve the anchor in the replacement for insertions. If ambiguous, stop and describe the blocker.')
        log.log('recovery',reason='edit mismatch',attempt=count)
        messages.append({'role':'user','content':'Automatic recovery feedback only. Original permissions and scope remain unchanged. '+strategy})
    return count

