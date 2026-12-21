"""Bind implementation discretion to reviewed behavior. No execution authority."""
import re

DESIGN = (
    'Plan the smallest working change. Give observable outcomes, scoped files, short '
    'implementation steps and executable checks. The Developer chooses private names, '
    'helpers and internal representations within the contract. Do not prescribe '
    'unrequested public APIs or new dependencies. Ask only for unresolved behavior, '
    'compatibility, access or scope. Include all mandated checks.'
)
AUDIT = (
    ' Block concrete contradictions, omitted required behavior or checks, unsafe '
    'actions and scope violations in defects. Cite the requirement and failed step. '
    'An issue already covered by a mandatory implementation step and its test is not '
    'an omission. The Developer may choose private names, refactoring order and '
    'internal representation where unconstrained. Put only optional preferences '
    'in advice. Never put a required fix in advice.'
)
BUILD = (
    'You own private implementation choices within the reviewed contract. Use existing '
    'conventions. Make a minimal working edit early, preserve unrelated code and leave '
    'execution to Tester. Do not delegate a private naming choice to the owner. '
)
IMPORT = 'Validate imported JSON syntax, object structure and color values before mutation. Reject invalid files without changing current or saved colors.'
IMPORT_TEST = 'Round-trip exported JSON. Reject malformed JSON, wrong shape and invalid colors without mutating the theme.'


def decisions(job, request):
    site = job.get('site') or {}
    if not site.get('theme'):
        return {}
    # Only an explicit reference to the existing dialog resolves modality.
    reference = bool(site.get('gantt') and re.search(
        r'(?i)\bdialog like (?:the )?new workstream\b', request)
        and not re.search(r'(?i)\b(?:not like|non[- ]?modal|modeless|instead|unlike|except|different|ignore)\b',request))
    schema = bool(site.get('transfer') and re.search(
        r'(?i)\b(?:architect|developer|team) (?:chooses|decides|defines) (?:css variable names and )?(?:the )?json (?:structure|schema)\b',request)
        and not re.search(r'(?i)\b(?:legacy|compatib\w*|third.party|versioned|external|existing json|public schema)\b',request))
    return dict(reference_dialog=reference, internal_json=schema)


def topic(job, question):
    choices = job.get('implementation') or {}
    if choices.get('reference_dialog') and re.fullmatch(
            r'(?i)should the (?:theme )?(?:dialog|window) be modal or non-modal\?',question):
        return 'match existing dialog'
    if choices.get('internal_json') and re.fullmatch(
            r'(?i)how should the json (?:structure|schema) for themes be defined\?',question):
        return 'delegated theme schema'


def bind(job, plan, item):
    site = job.get('site') or {}
    if not site.get('theme'):
        return
    rules=[]
    if site.get('transfer'):
        rules.append((IMPORT,IMPORT_TEST))
    if job.get('implementation',{}).get('reference_dialog'):
        rules.append(('Match the existing New Workstream dialog behavior.', 'Compare opening and dismissal with New Workstream.'))
    if job.get('owner_choices',{}).get('apply_closes'):
        rules.append(('Preset selection keeps the dialog open. Apply saves and closes.', 'Check the dialog remains open after selection and closes on Apply.'))
    for action,check in rules:
        plan['steps'].append(action)
        plan['tests'].append(check)
    item['bound_checks']=len(rules)
