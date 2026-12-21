"""Offline contract through actual relay HTTP and proposal socket, no owner confirmation."""
import json, tempfile, time, threading, socket, socketserver, http.client, sys, os
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import conversation as c, smart_bridge as b, architect, desk_chat as dc, project_manager as pm
sys.path.insert(0,str(Path('../web3').resolve()))
import relay

def infer(*a,**kw):
    if kw['schema']==pm.SCHEMA:
        data=dict(intent='team',suite='none',missing='stack',project='')
    else:
        data=dict(steps=[dict(action='Add a theme picker in index.html.',why='Users can select a theme.'),
                         dict(action='Check persistence on reload.',why='Verify the selection survives.')])
    return dict(answer=json.dumps(data),reason='stop',seconds=1)

with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
    root=Path(tmp)
    state=root/'ai-coding/control-state'
    state.mkdir(parents=True)
    tree=root/'demo/tree'
    tree.mkdir(parents=True)
    (tree.parent/'info').touch()
    (tree/'index.html').write_text('<h1>Test</h1>')
    stack.enter_context(patch.dict(os.environ,HOME=tmp))
    stack.enter_context(patch.object(sys,'argv',['relay','local','socket','demo']))
    def mock(obj,k,**kw):return stack.enter_context(patch.object(obj,k,**kw))
    for k,v in dict(TASKS=root,STATE=state,requests={}).items():mock(c,k,new=v)
    mock(c,'active',return_value='demo')
    mock(c,'task',return_value=tree)
    mock(c,'audit')
    fp=mock(c,'fingerprint',return_value='abc')
    run=mock(c,'perform')
    mock(c.pm,'view',return_value=dict(revision='sample',version=0,notes=[]))
    mock(architect,'infer',side_effect=infer)
    for cls,path,handler in [(socketserver.UnixStreamServer,state/'proposals.sock',c.Broker),
                              (relay.Unix,root/'socket',relay.Handler)]:
        server=stack.enter_context(cls(str(path),handler))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        stack.callback(server.shutdown)
    rows=[]
    def editor(text,stream=False):
        rows.append(dict(role='user',content=text))
        d=dict(model='gemma4:26b',messages=rows,stream=stream,tools=[dict(function=dict(name='workspace_team'))])
        conn=http.client.HTTPConnection('localhost',timeout=12)
        conn.sock=socket.socket(socket.AF_UNIX)
        conn.sock.settimeout(12)
        conn.sock.connect(str(root/'socket'))
        conn.request('POST','/v1/chat/completions',json.dumps(d))
        raw=conn.getresponse().read()
        conn.close()
        if stream:
            assert raw.endswith(b'data: [DONE]\n\n')
            reply=json.loads(raw.splitlines()[0][6:])['choices'][0]['delta']['content']
        else:reply=json.loads(raw)['choices'][0]['message']['content']
        rows.append(dict(role='assistant',content=reply))
        return dc.MARK.sub('',reply).strip()
    def smart(text):
        for _ in range(100):
            text=b.respond(text,'a'*64)
            if not text.startswith('B1_WAIT '):return text
            time.sleep(.02)
        raise AssertionError('timeout')
    goal='Add a theme picker to index.html and remember it across reloads.'
    draft=editor(goal,True)
    assert 'Draft plan v1' in draft and 'node' in draft,draft
    assert 'No editable' in smart('show plan')
    assert smart(goal)==draft
    assert editor('explain step 1')==smart('explain step 1')
    assert not c.requests
    fp.return_value='changed'
    assert 'changed' in editor('I approve the plan')
    assert not c.requests
    fp.return_value='abc'
    for channel in (smart,editor):
        answer=channel('I approve the plan')
        assert '[Review team for demo]' in answer,answer
        assert 'No editable' in channel('I approve the plan')
        assert 'No action' in channel('Please commit and push')
    a,o=c.requests.values()
    assert a['data']['origin']=='SMARTINI' and o['data']['origin']=='OpenCode'
    assert a['data']['site']==o['data']['site'] and a['data']['prompt']==o['data']['prompt']
    assert not run.called and all(r['state']=='Pending owner decision' for r in c.requests.values())
    with patch.object(b,'results',return_value='progress'):
        assert smart('Is this task still ongoing?')==editor('Is this task still ongoing?')=='progress'
    def route(text):
        return dc.select(dict(messages=[dict(role='user',content=text)],tools=[dict(function=dict(name='edit'))]),'demo')
    ticket=dc.handoff('demo','Developer. Project root is /task. Test')
    assert not route(ticket) and not route('Review the diff')
    assert route(ticket+' additional instruction')[1] is None
    assert route('Developer. Project root is /task. Test')[1]
    dc.tickets.clear()
    assert route(ticket)[1] is None
    assert not dc.select(dict(messages=[dict(role='user',content=goal)]))
    print('PASS HTTP, SSE, planner parity, separate drafts, replay, stale snapshot, approvals, site binding, status and native inspection')
