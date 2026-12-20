"""Host-independent team settings. Only trusted deployment files are read."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = 'gemma4:26b'
Q = 'qwen3.5:9b-q8_0'
NEW = 'qwen3.5:35b'
CODER = 'qwen3-coder:30b'
ROLES = ['Architect', 'Environment Manager', 'Developer', 'Tester', 'Reviewer']
EDITABLE = ['Environment Manager', 'Tester', 'Reviewer']


def validate(data):
    if not isinstance(data, dict) or set(data) != {'mixed', 'adaptive'}:
        raise ValueError('Expected mixed and adaptive profiles')
    for profile, row in data.items():
        if not isinstance(row, dict) or set(row) != set(EDITABLE):
            raise ValueError('Expected exactly ' + ', '.join(EDITABLE))
        if any(tag not in (G, Q) for tag in row.values()):
            raise ValueError('Unsupported text model in ' + profile)
    return data


def load():
    settings = validate(json.loads((HERE / 'roles.json').read_text(encoding='utf8')))
    editor = json.loads((HERE.parent / 'web3/profile.json').read_text(encoding='utf8'))
    model = editor['model']
    if model not in ('local/' + G, 'local/' + Q):
        raise ValueError('OpenCode needs an approved local model')
    if not {G, Q} <= set(editor['providers']['local']['models']):
        raise ValueError('Both editor models must be declared')
    developer = model.split('/', 1)[1]
    result = {'gemma': [G, G, developer, G, G]}
    for name, row in settings.items():
        result[name] = [NEW, row['Environment Manager'], developer, row['Tester'], row['Reviewer']]
    return result


PROFILES = load()


def route(profile):
    models = dict(zip(ROLES, PROFILES[profile]))
    primary = models['Architect']
    return dict(model=primary, validator=CODER if primary == G else G,
                repair_model=primary if primary == G else CODER,
                thinking=False, roles=models)
