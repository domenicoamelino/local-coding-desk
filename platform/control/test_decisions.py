"""Exercise structured decision evidence without opening any real project."""
import copy
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import decisions
import delivery
import team

secret='DO_NOT_FORWARD'
steps=[
    dict(name='OpenCode',state='done',start=1,end=2),
    dict(name='Architect',state='done',start=2,end=3,inspected=2,plan_hash='x',
         reviews=[dict(state='accepted',reason=secret,checks=dict(independent='PASS'))]),
    dict(name='Developer',state='failed',start=3,end=4,observed_changes=0,
         output=secret,session=secret),
    dict(name='Tester',state='skipped'),
    dict(name='Reviewer',state='skipped')]
j=dict(id='a'*20,decision_schema=1,profile='mixed',project='sample',state='failed',start=1,end=4,
       web_evidence={'index.html':dict(css_names=[secret])},steps=steps)
with tempfile.TemporaryDirectory() as d,patch.object(team,'root',Path(d)):
    team.save(j)
    team.save(j)
    saved=json.loads((Path(d)/(j['id']+'.json')).read_text())
    assert len(saved['timeline'])==5
    assert saved['timeline'][2]['decision']['state']=='failed'
    assert secret not in json.dumps(saved['timeline'])
    old=copy.deepcopy(saved)
    decisions.decorate(saved)
    assert old==json.loads((Path(d)/(j['id']+'.json')).read_text())
    entries=[s['decision_view'] for s in saved['steps'] if 'decision_view' in s]
    assert len(entries)==3 and all(e['recorded'] for e in entries)
    assert entries[1]['handoff']=='Developer'
    assert 'hashes match' in entries[2]['reason']
    assert secret not in json.dumps(entries)
    reply=delivery.progress(j,'https://example.invalid')
    assert secret not in reply and 'Decision log' in reply
    del old['steps'][2]['decision']
    old['steps'][2]['calls']=[{'name':'read','output':secret}]*7
    decisions.decorate(old)
    restored=old['steps'][2]['decision_view']
    assert not restored['recorded'] and '7 reads or searches, 0 edit calls' in restored['evidence']
    assert secret not in json.dumps(restored)
    sample=dict(output=json.dumps(dict(files=[secret],steps=['Use CSS variables and localStorage',secret],tests=['Chromium'])))
    tags=decisions.plan_facts(sample)
    assert 'Plan mentions CSS custom properties' in tags and secret not in str(tags)
    legacy=dict(profile='mixed',steps=[dict(name='Developer',state='done')])
    decisions.capture(legacy)
    assert 'decision' not in legacy['steps'][0]
    assert 'withheld' in decisions.describe(j,dict(name='Reviewer',state='failed',review_gate=False))['reason']
    assert not decisions.chat(dict(profile='mixed',steps=[dict(name=secret,state='done')]))
print('PASS persisted evidence, idempotency, privacy, handoffs, reconstruction, review veto and chat')
