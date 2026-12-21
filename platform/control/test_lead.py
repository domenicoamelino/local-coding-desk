"""Run from the staged Linux control directory with no live model calls."""
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import architect as a
import lead
import questions
import team

with tempfile.TemporaryDirectory() as tmp, patch.object(a.rt, 'task', return_value=Path(tmp)):
    root = Path(tmp)
    source = root / 'index.html'
    source.write_text(' ' * 490000 + """
        <style>:root{--bg-color:red; --text-color:#111;--secret-key:hidden}
        /* --ignored:blue; */</style><dialog></dialog>
        <script>const s = '<div style="width:2px;--day-width:1px">';</script>""")
    web = lead.collect(root, 'Inspect index.html')
    row = web['index.html']
    assert lead.collect(root, 'Add a theme switcher') == web
    assert not lead.collect(root, 'Edit themes in ../index.html')
    assert row['css_names'] == ['--bg-color', '--day-width', '--text-color'], row
    assert row['dialogs'] == 1 and 'hidden' not in str(web)
    (root/'linked.css').symlink_to(source)
    (root/'large.css').write_bytes(b'x' * (lead.LIMIT+1))
    os.mkfifo(root/'pipe.css')
    assert not lead.collect(root, 'linked.css large.css pipe.css')
    assert not lead.collect(root, '../index.html')
    os.link(source, root/'double.html')
    assert not lead.collect(root, 'index.html')
    (root/'double.html').unlink()
    req = 'Implement themes in index.html\nOwner clarification: Use the hex.'
    assert lead.choices(req)['hex']
    assert not lead.choices(req + '\nOwner clarification: use RGB')['hex']
    tech = 'What are the exact CSS variable names in the current styles?'
    owner = 'Should the dialog close on Apply?'
    j = dict(project='trial', web_evidence=web, owner_choices=lead.choices(req))
    assert lead.route(j, 'Tester', tech+' '+owner) == owner
    assert lead.route(j, 'Reviewer', tech+' May I install Node?') == 'May I install Node?'
    assert lead.route(j, 'Architect', 'What CSS variables can I delete?')
    assert lead.route({}, 'Architect', tech) == tech
    assert not lead.route({}, 'Architect', 'Which private helper name should we use?')
    assert not lead.route(j, 'Tester', 'Should custom colors be saved as hex or RGB strings?')
    assert lead.route(j, 'Reviewer', 'Should we support importing existing JSON files?')
    assert not lead.route(j, 'Environment Manager', tech)
    for technical in ['Which CSS custom properties should we reuse?',
                      'Should colours be stored in RGB or HEX?',
                      'What is the validation pattern for invalid JSON?']:
        assert not lead.route(j, 'Tester', technical), technical
    for protected in ['Which CSS variables must preserve legacy compatibility?',
                      'Which CSS variables should we delete?', 'May I access the network?',
                      'Which CSS variables are required by the external schema?']:
        assert lead.route(j, 'Developer', protected)==protected
    assert not lead.route(j, 'Developer', tech)
    def answer(value):
        return dict(answer=json.dumps(value), reason='stop')
    plan = dict.fromkeys(a.KEYS, [])
    plan.update(files=['index.html'], steps=['Reuse CSS variables in index.html'],
                requirements=['Theme selection'], tests=['Check theme selection'])
    question = answer(dict(plan, questions=[tech]))
    for replies, expected in [
            ([question, answer(dict(defects=[],advice=['private naming']))], 'ok'),
            ([answer(dict(plan,steps=[],questions=[tech]))]*2, 'review'),
            ([answer(dict(plan, questions=[tech,owner]))], 'owner')]:
        n = {}
        flow = dict(j, steps=[{},n], architecture=a.route('mixed'), profile='mixed')
        call = Mock(side_effect=replies)
        try:
            result = a.run(flow,n,req,json.dumps(web),None,[],lambda _:None,team.clean,call)
        except lead.Blocked:
            assert expected=='review'
        except questions.Need as exc:
            assert expected=='owner' and str(exc)==owner
        else:
            assert expected=='ok'
            a.assert_valid(flow,result)
            assert call.call_args_list[0].args[0]!=call.call_args_list[-1].args[0]
        assert call.call_count==len(replies)
print('PASS bounded web inspection, protected decisions, mixed questions, plan validation and retry ceiling')

# Exercise the real team loop with synthetic model outputs. Never call an editor.
from contextlib import ExitStack
import arch_fixture
with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
    p = Path(tmp)
    (p/'index.html').write_text('<style>:root{--surface:#fff}</style>')
    for obj,attr,ret in [(team.p,'active','trial'),(team.p,'fingerprint','fp'),
                         (a.rt,'task',p),(team.p,'task',p),(team,'api',{}),
                         (team.p,'admit',dict(free=50000,reserve=12288)),
                         (team.p,'audit',None),(team,'save',None)]:
        stack.enter_context(patch.object(obj,attr,return_value=ret))
    stack.enter_context(arch_fixture.fake())
    dev = stack.enter_context(patch.object(team,'developer'))
    for question,expected,count in [(tech,'review',2),(tech+' '+owner,'needs-input',1),
                                    ('May I install a dependency?', 'needs-input',1)]:
        job=dict(project='trial',id='fixture',profile='mixed',suite='node',
                 architecture=a.route('mixed'))
        job['steps']=[dict(state='done')]+[team.node(job,i) for i in range(5)]
        def reply(m,role,prompt):
            assert '--surface' in prompt
            return 'PASS' if role=='Architect' else 'NEEDS_INPUT: '+question
        with patch.object(team,'model',side_effect=reply) as service:
            assert team.lock.acquire(False)
            team.work(job,'Edit only index.html. Add themes.','fp')
            assert job['state']==expected, job
            if expected=='review':
                assert not job.get('question') and job['technical_stop']
            else:
                assert job['question']==(owner if tech in question else question)
            assert service.call_count==count+1
            dev.assert_not_called()
print('PASS shared evidence, no editor on unresolved technical retry, approval or owner decision')

answer='Preset selection: keep open. Apply: save and close. Color format: hex.'
known=lead.choices(req+'\nOwner clarification: '+answer)
assert known['preset_open'] and known['apply_closes'] and known['hex']
case=dict(web_evidence=web,owner_choices=known)
asked='Should the modal close automatically after selecting a preset or applying custom colors?'
assert not lead.route(case,'Architect',asked)
assert lead.route(case,'Architect',asked+' Should I install a dependency?')=='Should I install a dependency?'
assert not lead.choices(req+'\nOwner clarification: '+answer+' Or something else?').get('apply_closes')
assert not lead.choices(req+'\nOwner clarification: '+answer+'\nOwner clarification: Leave open.').get('apply_closes')
print('PASS confirmed dialog behavior, conflicting and mixed questions')

loc='Confirm exact line numbers for "Import JSON" and "Export JSON" anchors to place the new Theme button correctly without disrupting existing layout.'
assert not lead.route({'site':{'theme':True}},'Environment Manager',loc)
assert lead.route({'site':{'theme':True}},'Environment Manager',loc+' May I install a package?')
assert lead.choices(req+'\nOwner clarification: '+answer+'\nOwner clarification: Source evidence: #importBtn and #exportBtn are on line 136 of index.html.')==known
