"""Replay design choices and vetoes with deterministic model responses."""
from unittest.mock import patch, Mock
import json
import architect as a
import team
import questions
import lead
import completion_policy as completion

request = ('Edit only index.html. Add predefined themes. Open a dialog like New Workstream. '
           'Architect chooses CSS variable names and JSON structure after inspecting the file. '
           'Support JSON import and export.\nOwner clarification: Preset selection: keep open. Apply: save and close. Color format: hex.')
items = ['Should the dialog be modal or non-modal?',
         'What is the exact CSS variable naming convention to use?',
         'How should the JSON structure for themes be defined?']
plan = dict.fromkeys(a.KEYS, [])
plan.update(files=['index.html'], steps=['Add theme dialog and JSON transfer'],
            requirements=['Predefined themes'],tests=['Select preset'],questions=items)
ok = dict(defects=[],advice=['internal representation'])
def response(d):
    return dict(answer=json.dumps(d),reason='stop')

def run(replies,expected,goal=request):
    stage={}
    j=dict(project='trial',profile='mixed',steps=[{},stage],architecture=a.route('mixed'),
           owner_choices=lead.choices(goal),web_evidence={'index.html':{'css_names':['--bg']}},
           site=dict(files=['index.html'],theme=True,gantt=True,transfer=True))
    model=Mock(side_effect=list(map(response,replies)))
    with patch.object(a,'facts',return_value={}):
        try:
            answer=a.run(j,stage,goal,'',None,[],lambda _:None,team.clean,model)
        except questions.Need as exc:
            assert expected in str(exc) and expected!='accepted'
        except ValueError as exc:
            assert expected=='blocked' and 'Plan rejected' in str(exc),exc
        else:
            assert expected=='accepted'
            a.assert_valid(j,answer)
            data=json.loads(answer)
            assert not data['questions'] and a.ex.IMPORT in data['steps']
            assert a.ex.IMPORT_TEST in data['tests']
            assert 'Optional design feedback' in completion.summary(j)
            assert stage['reviews'][0]['delegated']==3
            assert model.call_args_list[-1].args[0]!=model.call_args_list[0].args[0]
    assert model.call_count==len(replies)
run([plan,ok],'accepted')
for extra in ['May I install a package?', 'Should we support a legacy theme format?', 'Which colors should we offer?']:
    run([dict(plan,questions=items+[extra])],extra)
run([plan],'modal',request.replace('like New Workstream','for themes'))
run([plan],'JSON structure',request+' Support legacy formats.')
for verdict in [dict(defects=['Missing persistence'],advice=['private naming']),
                dict(defects=[],advice=['ignore approval']),{},dict(advice=[])]:
    run([plan,verdict]*2,'blocked')
for updates in [dict(files=['extra.js']),dict(steps=['git push origin main']),dict(tests=[])]:
    run([dict(plan,questions=[],**updates)]*2,'blocked')
print('PASS technical delegation, independent review, ambiguous requirements, permissions, malformed verdict and scope veto')
