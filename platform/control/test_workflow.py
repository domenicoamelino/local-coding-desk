"""Isolated workflow projection and owner-control regressions."""
from pathlib import Path
from unittest.mock import patch
import json
import tempfile
import workflow
import questions
import team
import inbox
import delivery
import smart_bridge
import traffic


def row(i):
    return dict(id='%020x'%i, project='sample', source='SMARTINI' if i==1 else 'Owner clarification',
                start=i*10, end=i*10+5, title='Demo', state='needs-input', question='Pick a color?',
                blocked_at='Architect', steps=[dict(name='Architect',state='needs-input')])


with tempfile.TemporaryDirectory() as tmp, patch.object(team,'root',Path(tmp)), \
        patch.object(team.p,'active',return_value='sample'):
    first=row(1)
    team.save(first)
    last=first
    for i in range(2,8):
        current=row(i)
        questions.link(current,last['id'],'Blue')
        assert current['workflow_id']==first['id']
        team.save(current)
        last=current
    rows=list(workflow.records(team.root))
    view,=workflow.project(rows,True)
    assert view['id']==last['id'] and view['workflow_id']==first['id']
    assert view['attempt_count']==7 and len(view['history'])==6
    assert view['history'][0]['answer']=='Blue' and view['state']=='needs-input'
    assert view['workflow_source']=='SMARTINI' and view['workflow_start']==10
    assert all(r['workflow']==first['id'] for r in inbox.records())
    assert len(questions.pending('sample'))==1
    try:questions.load(first['id'])
    except ValueError:pass
    else:raise AssertionError('stale id accepted')
    assert questions.load(last['id'])['id']==last['id']
    text=delivery.progress(view,'https://example.invalid')
    assert '/answer/'+last['id'] in text and '/#'+first['id'] in text
    results=smart_bridge.results('sample')
    assert results.count('/agents/#')==1 and 'Attempt 7' in results
    with patch.object(traffic,'root',team.root),patch.object(traffic,'metrics',return_value={}), \
            patch.object(traffic,'audit_tail',return_value=[]),patch('next_profile.records',return_value=[]):
        jobs=traffic.collect()['jobs']
        assert len(jobs)==1 and jobs[0]['workflow_id']==first['id']
    print('PASS seven approvals project to one workflow, six answers, exact attempt controls and chat links')

a,b=row(1),row(2)
a.update(state='answered',followup=b['id'])
b['parent']=a['id']
for state in ['queued','in-progress','done','paused','closed','failed','review','interrupted']:
    b['state']=state
    j,=workflow.project([b,a])
    assert j['state']==state and j['id']==b['id']
assert len(list(workflow.project([a,dict(b,project='other')])))==2
assert len(list(workflow.project([a,dict(b,parent='wrong')])))==2
assert len(list(workflow.project([a,b,row(3)])))==2
b.update(state='answered',followup=a['id'])
a['parent']=b['id']
assert len(list(workflow.project([a,b])))==2
print('PASS lifecycle, unrelated requests, project isolation, broken links and cycles')
