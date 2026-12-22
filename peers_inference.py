"""One serialized Peers inference lane. No model calls for ordinary heartbeats."""
import re,json,http.client,time
from pathlib import Path
import gemma_context as gc
from coordination import false_wait
class IncompleteInference(Exception):
    pass

def compact(p):
    # Rebuild only the retry. Preserve owner scope, decisions, tool IDs and recent evidence.
    messages=[dict(m) for m in p['messages']]
    for m in messages[:-3]:
        if m.get('role')=='tool' and m.get('tool_name')=='read' and len(m.get('content',''))>3500:
            s=m['content']
            m['content']=s[:320]+' [earlier read abbreviated on recovery; verify ranges before editing] '+s[-200:]
    messages.append(dict(role='system',content='The last inference failed before delivery. Review recorded results and continue from verified progress. Never replay a completed edit or delegation. Use small targeted reads if necessary. All original scope and approvals still apply.'))
    return dict(p,messages=messages)

def lead_turn(server,port,p):
    w=server.peers.watch
    bridge=getattr(w,'bridge',None)
    for attempt in range(2):
        if bridge and (bridge.hold or bridge.dead or not bridge.ready.is_set()):
            raise ValueError('Supervisor is unavailable or paused')
        try:
            result=stream(server,port,p,'tech-lead')
        except (TimeoutError,ConnectionError,http.client.IncompleteRead,IncompleteInference) as exc:
            if not bridge or bridge.hold or bridge.dead or not bridge.ready.is_set():raise
            if attempt:
                if getattr(bridge,'workflow',None) is not None and type(bridge.workflow).__module__=='workflow':
                    w.notice('Tech Lead recovery','Two inference attempts interrupted. Returning to bounded Supervisor recovery.')
                    raise ValueError('UM870 connection interrupted') from exc
                with bridge.lock:
                    if not bridge.hold:bridge.hold='pause'
                w.notice('Needs input','Tech Lead inference failed twice. Partial changes preserved. Enable resume and send a new instruction.')
                raise
            w.notice('Tech Lead recovery','No response delivered ('+type(exc).__name__+'). Retrying once with shorter prior reads.')
            p=compact(p)
            continue
        if attempt:w.notice('Tech Lead resumed','Recovered the current inference in the same assignment.')
        return result

def stream(server,port,p,role):
    gc.ensure_model(server,port,gc.MODEL)
    traffic=server.peers.watch.traffic
    cfg=server.peers.watch.limits
    lead=role=='tech-lead'
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=cfg['first_token_seconds'] if lead else 600)
    bridge=getattr(server.peers.watch,'bridge',None)
    if bridge:bridge.generating(server.peers.role,conn)
    if traffic:traffic.generating(role,0)
    try:
        conn.request('POST','/api/chat',json.dumps(dict(p,stream=True)),{'Content-Type':'application/json'})
        sock=conn.sock
        response=conn.getresponse()
        if response.status in (502,504) and lead:raise IncompleteInference('Upstream timed out')
        if response.status!=200:raise OSError('Model gateway rejected request')
        parts=[];calls=[];r={}
        for i,line in enumerate(response,1):
            if lead and i==1 and sock is not None:sock.settimeout(cfg['stall_seconds'])
            r=json.loads(line)
            if 'error' in r:raise ValueError('Model response failed')
            m=r.get('message',{})
            parts.append(m.get('content',''))
            calls.extend(m.get('tool_calls') or [])
            if bridge:bridge.chunk()
            if traffic:traffic.generating(role,i)
            if r.get("done"):break
        if lead and not r.get('done'):raise IncompleteInference('Incomplete stream')
        if not r.get('done') or r.get('model')!=gc.MODEL:raise ValueError('Context could not be verified')
        state=gc.model_state(port)
        if not state or not state.get('digest') or state['digest']!=getattr(server,'pinned_digest',state['digest']):
            raise ValueError('Gemma version could not be verified')
        server.pinned_digest=state['digest'];server.resident=True
        r['message']=dict(content=''.join(parts),tool_calls=calls)
        return r
    finally:
        if bridge:bridge.generating(None)
        if traffic:traffic.generating(None,0)
        conn.close()

def infer(server,port,p):
    peers=server.peers;w=peers.watch
    if w.coach:
        lead=(Path(__file__).parent/'Lead-Coaching.md').read_text('utf-8-sig')
        query=gc.request(dict(messages=[dict(role='system',content=lead),
            dict(role='user',content=json.dumps(w.coach))]))
        query['options']['num_predict']=300
        result=stream(server,port,query,'Tech Lead · coaching')
        tip=result['message']['content'].strip()[:900]
        if not tip or result.get('done_reason')=='length' or re.search(r'(?i)\\b(?:read|reread|delegate|subagent|glob)\\b',tip):
            tip='Do not repeat the read. Return completed work and the blocker for review.'
        w.notice('Lead → Developer',tip)
        p['messages'].append(dict(role='system',content='You remain the Developer. No delegation. Do not repeat the read. Follow this advice only within the approved assignment and permissions. If still blocked, return the reason now. Lead advice: '+tip))
    def request_turn():
        return lead_turn(server,port,p) if peers.role=='tech-lead' else stream(server,port,p,peers.role)
    def checked():
        if getattr(peers,'journal',None) and peers.role in ('tech-lead','developer'):
            import engineering
            return engineering.coordinate(peers,p,request_turn)
        return request_turn()
    r=checked()
    m=r['message']
    if peers.role=='tech-lead' and not m.get('tool_calls') and (false_wait(m['content']) or '<background-result' in m['content']):
        w.notice('Handoff missing','No confirmed Developer launch. Asking the Lead to check once.')
        p['messages'].append(dict(role='system',content='There is no new recorded Developer launch for that reply. Check remaining work. If an assignment is due, actually call subagent with agent developer, description and prompt. Do not copy a waiting message. Otherwise report the actual outcome or blocker.'))
        r=checked()
        m=r['message']
        if not m.get('tool_calls') and (false_wait(m['content']) or '<background-result' in m['content']):
            m['content']='Paused. No Developer launch was confirmed after a second check. Review the current step before continuing.'
            w.notice('Needs input',m['content'])
    if peers.role=='tech-lead':
        w.allow_delegation(r['message'])
        if r['message'].get('tool_calls') and false_wait(r['message']['content']):
            r['message']['content']='Checking the handoff in OpenCode.'
    return r

