"""Tech Lead only. Compare confirmed reads since the most recent owner turn or mutation."""
from pathlib import Path
import os,json

def window(root,args):
    try:
        path=args.get('path')
        if not isinstance(path,str) or not path:return None
        name=os.path.normcase(os.path.abspath(root/path))
        start=int(args.get('offset') or 1)
        size=int(args.get('limit') or 2000)
        if start<1 or size<1:return None
        return name,start,start+size
    except (OSError,ValueError,TypeError):return None

def same(a,b):
    if not a or not b or a[0]!=b[0]:return False
    overlap=max(0,min(a[2],b[2])-max(a[1],b[1]))
    return overlap>=.85*max(a[2]-a[1],b[2]-b[1])

def prepare(peer,p,history,ids,records):
    peer.read_tail=[]
    peer.read_rejections=0
    if peer.role!='tech-lead' or not peer.journal:return
    for i,m in enumerate(history):
        if m.get('role')=='user':peer.read_tail.clear()
        if m.get('role')!='tool':continue
        key=m.get('tool_call_id')
        name=ids.get(key)
        st=records.get(key,{})
        if name not in ('read','grep','glob') or st.get('status')!='completed':
            peer.read_tail.clear()
        elif name=='read':
            args=st.get('input') or {}
            w=window(peer.root,args)
            if w:peer.read_tail.append((w,i,key,args['path']))
    peer.read_tail=peer.read_tail[-10:]
    if not peer.read_tail:
        if peer.watch.traffic:peer.watch.traffic.count=0
        return
    w,latest,key,name=peer.read_tail[-1]
    matches=[r for r in peer.read_tail if same(w,r[0])]
    if peer.watch.traffic:peer.watch.traffic.count=len(matches)
    if len(matches)<2:return
    # Shorten exact duplicate outputs only in this inference. Preserve the tool protocol and on-disk history.
    for old,index,_,_ in matches[:-1]:
        if old==w and index<latest<len(p['messages']):
            msg=p['messages'][index]
            if msg.get('role')=='tool' and msg.get('content')==p['messages'][latest].get('content'):
                p['messages'][index]=dict(msg,content='Duplicate read omitted here. The same source appears in the latest read.')
    detail=f'{len(matches)} overlapping Lead reads of {name}. Use current evidence; do not repeat this range.'
    if key not in peer.watch.seen:
        peer.watch.seen.add(key)
        peer.watch.notice('Lead read review',detail)
        peer.journal.record('decisions',dict(role='tech-lead',recovery=detail))
    p['messages'].append(dict(role='system',content=detail+' Verify the outstanding assignment. Use a smaller targeted range or search only if evidence is missing. Otherwise make a verified edit, delegate a different slice, check the result, or explain a concrete blocker. Never repeat a completed or denied action.'))

def redirect(peer,p,m):
    if peer.role!='tech-lead' or not getattr(peer,'read_tail',None):return None
    for call in m.get('tool_calls') or []:
        f=call.get('function',{})
        if f.get('name')!='read':continue
        w=window(peer.root,f.get('arguments') or {})
        matched=[item for item in peer.read_tail if same(w,item[0])]
        if len(matched)<2:continue
        peer.read_rejections+=1
        label=matched[-1][3]
        detail=f'Repeated read withheld for {label}. No tool in this response ran. Use the latest numbered source and the recorded failure.'
        if peer.read_rejections==1:
            detail+=' Try a distinct targeted search, insert_before, insert_after, patch_lines, or the documented check. Honor existing approvals.'
        elif peer.read_rejections==2:
            p['tools']=[t for t in p.get('tools',[]) if t['function']['name']!='read']
            detail+=' Read is unavailable for this correction only. Choose a safe alternative or state the precise missing evidence.'
        peer.watch.notice('Lead read redirected',detail)
        peer.journal.record('decisions',dict(role='tech-lead',rejected_read=label,attempt=peer.read_rejections))
        return detail
    return None

