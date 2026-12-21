"""Local chat-completions adapter. No tool calls or execution from planner output."""
import hashlib
import json
import os
import re
import secrets
import socket
import time

MARK = re.compile(r'<!--desk:([a-f0-9]{32})-->')
READ = re.compile(r'^(?:please )?(?:review|explain|inspect|summarize|show (?:me )?(?:the )?(?:diff|code|changes)|what does|how does|where is|why does)\b',re.I)
CHANGE = re.compile(r'\b(?:add|edit|fix|implement|update|change|refactor|write|create|build|remove|delete|push|commit|install|deploy|make|replace|finish|modify|improve)\b',re.I)


# Only the manager issues tickets. The sandbox can ask whether an exact
# prompt belongs to a recent authorized handoff, never register one.
tickets={}


def handoff(scope,text):
    now=time.monotonic()
    for k,expiry in list(tickets.items()):
        if expiry<=now:tickets.pop(k,None)
    prompt='[Desk assignment '+secrets.token_hex(16)+']\n'+text.strip()
    tickets[scope,hashlib.sha256(prompt.encode()).hexdigest()]=now+1200
    return prompt


def exchange(scope,p):
    with socket.socket(socket.AF_UNIX) as u:
        u.settimeout(35)
        u.connect(os.path.expanduser('~/ai-coding/control-state/proposals.sock'))
        u.sendall(json.dumps([scope,p],ensure_ascii=False).encode()+b'\n')
        code,text=json.loads(u.makefile('rb').readline(100000))
    if code!=200:raise ValueError('Planner unavailable')
    return text


def select(d,scope=None):
    rows=d.get('messages') or []
    if not rows or not d.get('tools'):
        return
    last=next((x for x in reversed(rows) if x.get('role')=='user'),None)
    if not last:return
    continuation=last is not rows[-1]
    names={x.get('function',{}).get('name','') for x in d['tools']}
    if not any(n.endswith(('workspace_team','workspace_status')) or n in ('write','edit','apply_patch') for n in names):
        return
    content=last.get('content')
    if isinstance(content,list):
        if any(p.get('type')!='text' for p in content):
            return 'This planner accepts text only. Describe the change in words.',None
        content='\n'.join(p['text'] for p in content)
    text=(content or '').strip()
    if text.startswith('[Desk assignment '):
        try:
            if scope and exchange(scope,dict(tool='desk_ticket',digest=hashlib.sha256(text.encode()).hexdigest()))=='valid':
                return
        except Exception:pass
        return 'Unverified or expired assignment. Check the workflow before retrying.',None
    key=None
    for row in reversed(rows[:-1]):
        if row.get('role')=='assistant' and isinstance(row.get('content'),str):
            match=MARK.search(row['content'])
            if match:
                key=match[1]
                break
    if re.fullmatch(r'(?i)show (?:me )?(?:the )?(?:diff|code changes|changed files)[.?]?',text):
        return text,key or secrets.token_hex(16)
    if READ.match(text) and not CHANGE.search(text) and not re.search(r'\b(plan|draft|step|workflow)\b',text,re.I):
        # Keep native inspection, without offering edit or workspace mutation tools.
        d['tools']=[x for x in d['tools'] if x['function']['name'] in ('read','grep','glob','list','workspace_review')]
        return
    if continuation:return
    if not text or len(text)>4000:
        return 'Please send one text goal up to 4000 characters.',None
    return text,key or secrets.token_hex(16)


def answer(scope, request):
    text,key=request
    if not key:return text
    deadline=time.monotonic()+175
    while time.monotonic()<deadline:
        text=exchange(scope,dict(tool='desk_chat',key=key,text=text))
        if not re.fullmatch('B1_WAIT [0-9a-f]{32}',text):
            return text+'\n\n<!--desk:'+key+'-->'
        time.sleep(1)
    return 'Planning timed out. Check the draft before retrying.\n\n<!--desk:'+key+'-->'


def response(d,text):
    base=dict(id='chatcmpl-'+secrets.token_hex(12),model=d['model'],created=int(time.time()))
    if d.get('stream'):
        pieces=[]
        for delta,stop in [(dict(role='assistant',content=text),None),({},'stop')]:
            obj=dict(base,object='chat.completion.chunk',choices=[dict(index=0,delta=delta,finish_reason=stop)])
            pieces.append('data: '+json.dumps(obj)+'\n\n')
        return 'text/event-stream',(''.join(pieces)+'data: [DONE]\n\n').encode()
    obj=dict(base,object='chat.completion',choices=[dict(index=0,message=dict(role='assistant',content=text),finish_reason='stop')])
    return 'application/json',json.dumps(obj).encode()


def manager(scope,p):
    from smart_bridge import editor_scope,respond,c
    if p.get('tool')=='desk_ticket':
        if scope==c.active() and tickets.get((scope,p['digest']),0)>time.monotonic():return 'valid'
        return 'invalid'
    if scope!=c.active() or not re.fullmatch('[a-f0-9]{32}',p['key']) or not 1<=len(p['text'])<=4000:
        raise ValueError('Invalid chat or inactive workspace')
    if p['text'].startswith('watch '):raise ValueError('Use results')
    chat='oc-'+hashlib.sha256((scope+'\0'+p['key']).encode()).hexdigest()
    token=editor_scope.set(scope)
    try:return respond(p['text'],chat)
    finally:editor_scope.reset(token)
