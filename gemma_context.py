"""Translate local text/tool turns to native Ollama to pin the context per request."""
import json, time, uuid, http.client

CONTEXT=262144
OUTPUT=8192
MODEL='gemma4:26b'

SUPPORTED=(MODEL,'qwen3-coder:30b','qwen3.5:9b')

def request(data,selected=MODEL):
    if selected not in SUPPORTED:raise ValueError('Unsupported inference model')
    messages=[]
    names={}
    for msg in data['messages']:
        content=msg.get('content') or ''
        if isinstance(content,list):
            if any(part.get('type')!='text' for part in content):
                raise ValueError('Only text messages supported')
            content='\n'.join(part['text'] for part in content)
        entry=dict(role=msg['role'],content=content)
        if entry['role']=='developer':entry['role']='system'
        if msg.get('tool_calls'):
            entry['tool_calls']=[]
            for call in msg['tool_calls']:
                fn=call['function']
                args=fn['arguments']
                names[call['id']]=fn['name']
                entry['tool_calls'].append(dict(function=dict(name=fn['name'],arguments=json.loads(args) if isinstance(args,str) else args)))
        if entry['role']=='tool':
            entry['tool_name']=names.get(msg.get('tool_call_id'),msg.get('name',''))
        messages.append(entry)
    options={'num_ctx':CONTEXT,'num_predict':OUTPUT}
    for key in ('temperature','top_p','seed','stop'):
        if data.get(key) is not None:options[key]=data[key]
    return dict(model=selected,stream=False,think=False,messages=messages,tools=data.get('tools') or [],options=options)

def model_state(port,selected=MODEL):
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
    try:
        conn.request('GET','/api/ps')
        response=conn.getresponse()
        if response.status!=200:raise ValueError('Model state unavailable')
        models=json.load(response)['models']
        if models and (len(models)!=1 or models[0]['name']!=selected or models[0]['context_length']!=CONTEXT):
            raise ValueError('Wait for the other model or context to unload')
        return models[0] if models else None
    finally:conn.close()

def check(port,selected=MODEL):
    return bool(model_state(port,selected))

def ensure_model(server,port,selected):
    from peers_runtime import admit,AdmissionError
    if selected!=MODEL or CONTEXT!=262144:
        raise AdmissionError('Peers requires the pinned Gemma model and 256K context.')
    state=model_state(port,selected)
    if not state:
        event='reload' if getattr(server,'resident',False) else 'cold_start'
        server.activity.log(event,model=selected)
        admit(False)
        state=model_state(port,selected)
    if state and getattr(server,'pinned_digest',None) and state.get('digest')!=server.pinned_digest:
        raise AdmissionError('Gemma version changed. Restart Peers to review the new model.')

def prepare(data,selected,fragments=False):
    payload=request(data,selected)
    if fragments:
        payload.pop('tools',None)
        payload['messages']=payload['messages']+[dict(role='system',content='You are a source fragment generator. No tools available. Return the requested plain text directly. Never emit tool calls or XML.')]
        payload['keep_alive']='55s'
    return payload

def validate_calls(raw,payload):
    # Never reinterpret model-generated markup as an authorized action.
    import re
    if re.search(r"(?im)^\s*<(?:tool_call>|function=|parameter=)",raw.get('content') or ''):
        raise ValueError('Unstructured tool message')
    offered={t['function']['name'] for t in payload.get('tools',[]) if t.get('type')=='function'}
    for call in raw.get('tool_calls') or []:
        fn=call['function']
        if fn['name'] not in offered or not isinstance(fn.get('arguments'),dict):
            raise ValueError('Invalid native tool call')

def respond(handler,data,port):
    selected=getattr(handler.server,'selected',MODEL)
    if not getattr(handler.server,'peers',None) and not check(port,selected) and getattr(handler.server,'resident',False):
        raise ValueError('Model unloaded. Restart session.')
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=600)
    try:
        payload=prepare(data,selected,getattr(handler.server,'fragment_only',False))
        peers=getattr(handler.server,'peers',None)
        result=peers.before(payload,data) if peers else None
        synthetic=result is not None
        if not synthetic and peers:
            from peers_inference import infer
            result=infer(handler.server,port,payload)
        elif not synthetic:
            conn.request('POST','/api/chat',json.dumps(payload),{'Content-Type':'application/json'})
            response=conn.getresponse()
            if response.status!=200:return handler.failure('Gateway HTTP '+str(response.status),response.status)
            result=json.load(response)
    finally:conn.close()
    if not synthetic:
        state=model_state(port,selected)
        if not state or result.get('model')!=selected or not result.get('done'):
            raise ValueError('Context could not be verified')
        if peers:
            digest=state.get('digest')
            if not digest or getattr(handler.server,'pinned_digest',digest)!=digest:
                raise ValueError('Gemma version could not be verified')
            handler.server.pinned_digest=digest
        handler.server.resident=True
    raw=result['message']
    validate_calls(raw,payload)
    if peers:peers.after(raw)
    message=dict(role='assistant',content=raw.get('content',''))
    calls=raw.get('tool_calls') or []
    finish='length' if result.get('done_reason')=='length' else ('tool_calls' if calls else 'stop')
    if calls and finish=='tool_calls':
        message['tool_calls']=[]
        for i,call in enumerate(calls):
            fn=call['function']
            item=dict(id='call_'+uuid.uuid4().hex[:16],type='function',function=dict(name=fn['name'],arguments=json.dumps(fn['arguments'])))
            if data.get('stream'):item['index']=i
            message['tool_calls'].append(item)
    meta=dict(id='chatcmpl-'+uuid.uuid4().hex,model=selected,created=int(time.time()))
    a,b=result.get('prompt_eval_count',0),result.get('eval_count',0)
    usage=dict(prompt_tokens=a,completion_tokens=b,total_tokens=a+b)
    handler.server.activity.complete(usage,finish,calls)
    if data.get('stream'):
        def chunk(delta,reason):
            packet=dict(**meta,object='chat.completion.chunk',choices=[dict(index=0,delta=delta,finish_reason=reason)])
            if reason:packet['usage']=usage
            return 'data: '+json.dumps(packet)+'\n\n'
        body=(chunk(message,None)+chunk({},finish)+'data: [DONE]\n\n').encode()
        mime='text/event-stream'
    else:
        body=json.dumps(dict(**meta,object='chat.completion',choices=[dict(index=0,message=message,finish_reason=finish)],usage=usage)).encode()
        mime='application/json'
    handler.send_response(200)
    handler.send_header('Content-Type',mime)
    handler.send_header('Content-Length',str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)
