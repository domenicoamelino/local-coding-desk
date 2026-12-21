"""Bounded decision records from observed events, never prompt or model prose."""
import json
import re

TOPICS = (
    (r'\b(?:css variables?|custom properties)\b','CSS custom properties'),
    (r'\blocalstorage\b','Browser storage'),
    (r'\bjson\b','JSON handling'),
    (r'\b(?:dialog|modal)\b','Dialog behavior'),
    (r'\b(?:preset|presets)\b','Preset selection'),
    (r'\b(?:rollback|migration)\b','Data migration or rollback'),
    (r'\b(?:permission|approval|authorize)\b','Authorization'),
    (r'\b(?:playwright|chromium|browser tests?)\b','Browser checks'),
    (r'\b(?:unit tests?|unittest|pytest)\b','Unit checks'),
)


def topics(text):
    return [label for pattern,label in TOPICS if re.search(pattern,text,re.I)][:5]


def plan_facts(step):
    try:
        plan=json.loads(step.get('output',''))
    except (ValueError,TypeError):
        return []
    if not isinstance(plan,dict):
        return []
    fields=('files','steps','tests')
    if not all(isinstance(plan.get(k),list) for k in fields):
        return []
    counts=[str(len(plan[k]))+' '+k for k in fields]
    tags=topics(json.dumps(plan['steps']+plan['tests'])[:5000])
    return ['Planned '+', '.join(counts)] + ['Plan mentions '+tag for tag in tags]

ROLES = ('OpenCode', 'Architect', 'Environment Manager', 'Acceptance design',
         'Developer', 'Tester', 'Reviewer')
STATES = ('queued', 'in-progress', 'needs-input', 'review', 'failed', 'done',
          'interrupted', 'paused', 'skipped')
TASK = {
    'OpenCode': 'Record owner approval for this attempt',
    'Architect': 'Design the change and check the plan independently',
    'Environment Manager': 'Check the runtime and resource requirements',
    'Acceptance design': 'Prepare independent acceptance cases',
    'Developer': 'Apply the approved change in the worktree',
    'Tester': 'Check the implementation against required behavior',
    'Reviewer': 'Review the implementation and test evidence',
}
REASONS = {
    'queued': 'No execution recorded yet.',
    'in-progress': 'Work is underway. No final decision yet.',
    'needs-input': 'An unresolved question stopped this stage.',
    'review': 'The evidence does not establish completion.',
    'interrupted': 'Execution stopped before a result was recorded.',
    'paused': 'A checkpoint is waiting for owner review.',
    'failed': 'Stage failed. Inspect its recorded output.',
    'skipped': 'This stage did not run.',
    'done': 'Stage ended. This alone does not verify the feature.',
}


def number(value):
    return type(value) is int and 0 <= value <= 10**9


def describe(job, step):
    role = step.get('name')
    state = step.get('state')
    if role not in ROLES or state not in STATES:
        return
    facts = []
    reason = REASONS[state]
    if role == 'OpenCode' and state == 'done':
        reason = 'Owner approval was recorded for this team request.'
    if role == 'Architect':
        memory=job.get('memory') or {}
        if number(memory.get('notes')):
            facts.append(f"{memory['notes']} project notes available")
        count = step.get('inspected')
        if number(count):
            facts.append(f'{count} files in the planning inventory')
        web = job.get('web_evidence') or {}
        if web:
            facts.append(f'{sum(len(v.get("css_names", [])) for v in web.values())} CSS names in the structural snapshot')
        for review in step.get('reviews', [])[-2:]:
            verdict = review.get('state')
            if verdict in ('accepted','rejected','planning','validating','needs-input','blocked'):
                facts.append('Plan ' + verdict.replace('-', ' '))
            if review.get('checks', {}).get('structure')=='blocked':
                facts.append('Plan structure or scope checks blocked validation')
            if review.get('checks', {}).get('independent') in ('PASS', 'FIX', 'FAIL'):
                facts.append('Independent check ' + review['checks']['independent'])
        if step.get('plan_hash') and state == 'done':
            facts.extend(plan_facts(step))
            latest=(step.get('reviews') or [{}])[-1]
            for field,label in [('delegated','Implementation questions resolved internally'),('bound_checks','Mandatory behavior checks added')]:
                if type(latest.get(field)) is int and latest[field]>0:facts.append(label+': '+str(latest[field]))
            if latest.get('advice'):facts.append('Optional design feedback recorded')
            reason = 'The plan passed validation. Its digest binds subsequent work to this version.'
    if role == 'Environment Manager' and state == 'done':
        if number(step.get('free_mib')) and number(step.get('reserve_mib')):
            facts.append(f"{step['free_mib']} MiB available, {step['reserve_mib']} MiB reserved at admission")
        reason = 'Host checks passed. Provisioning still requires separate permission.'
    if role == 'Acceptance design' and state == 'done' and job.get('seal'):
        reason = 'Independent cases were sealed before editing.'
    if role == 'Developer':
        count = step.get('observed_changes')
        if number(count):
            facts.append(f'{count} measured file changes in this attempt')
            reason = ('Worktree contents changed. Tests and review are still required.' if count else
                      'Before and after file hashes match. No new change was verified.')
        if step.get('denied'):
            reason='A tool reported a permission denial. No additional permission was granted.'
            facts.append('Tool permission denial recorded')
        if step.get('recovery'):
            facts.append('Approved correction after an empty edit')
        if step.get('assignments'):
            facts.append(f"{len(step['assignments'])} file assignments")
    if role == 'Tester':
        checks = step.get('checks_summary', {})
        if step.get('browser'):
            facts.append('Offline browser checks passed' if step['browser'].startswith('PASS') else 'Offline browser checks failed')
        if type(checks.get('gate')) is bool:
            facts.append('Required checks ' + ('passed' if checks['gate'] else 'failed'))
        if number(checks.get('tests')):
            facts.append(str(checks['tests']) + ' tests reported')
        if number(step.get('defect_count')):
            facts.append(str(step['defect_count'])+' gate defects')
        if checks.get('gate') is False and state=='failed':
            reason='The required runner or acceptance checks failed. A model opinion cannot override that result.'
        if step.get('deferred'):
            facts.append('Question deferred for review')
    if role == 'Reviewer' and state == 'done':
        reason = 'Reviewer accepted this stage. Check the overall outcome for remaining limits.'
    if role=='Reviewer' and state in ('review','failed'):
        if step.get('review_gate') is False:
            reason='The required checks did not pass. Completion was withheld.'
        elif step.get('review_source') is False:
            reason='No reviewable source was available.'
        elif state=='review' and step.get('review_gate') is True:
            reason='Runner checks passed but independent acceptance remains incomplete.'
    routed=sum(r.get('role')==role for r in job.get('coordination',[]))
    if routed:
        facts.append(f'{routed} technical questions routed to the design policy')
    if role in job.get('technical_retries',[]):
        facts.append('Consulted approved design for a bounded retry')
    if step.get('escalation'):
        facts.append('Alternate model requested')
    if number(step.get('wait_seconds')):
        facts.append(str(step['wait_seconds']) + 's waiting for capacity')
    if state=='needs-input' and job.get('blocked_at')==role:
        facts.extend('Question concerns '+tag for tag in topics(str(job.get('question',''))[:550]))
        if job.get('answer'):
            facts.append('Owner reply saved separately')
    if state=='needs-input' and job.get('cycle'):
        facts.append('Repeated clarification flagged')
    if state=='review' and job.get('technical_stop'):
        reason = 'Technical recovery stopped. Inspect the worktree before retrying.'
    return dict(role=role, state=state, purpose=TASK[role], reason=reason, evidence=facts)


def capture(job):
    """Persist only meaningful transitions. Called immediately before timeline recording."""
    if job.get('decision_schema')!=1 or job.get('state')=='paused':
        return
    for step in job.get('steps', []):
        if step.get('state') in ('skipped','queued'):
            continue
        entry = describe(job,step)
        if entry:
            step['decision'] = entry


def decorate(job):
    """Read-only projection. Keep historical attribution explicit and controls unchanged."""
    steps = job.get('steps', [])
    if not job.get('profile'):
        return
    for i, step in enumerate(steps):
        entry = describe(job,step)
        if not entry or entry['state'] in ('queued','skipped'):
            continue
        entry['recorded'] = step.get('decision') == entry
        role = entry['role']
        facts = entry['evidence']
        if role=='Developer':
            calls=step.get('calls') or []
            if calls:
                reads=sum(c.get('name') in ('read','grep','glob') for c in calls)
                edits=sum(c.get('name') in ('edit','write','apply_patch') for c in calls)
                facts.append(f'{reads} reads or searches, {edits} edit calls')
                if reads and not edits and 'observed_changes' not in step:
                    entry['reason']='The available tool log shows inspection only. A successful edit is unconfirmed.'
            if 'observed_changes' not in step:
                facts.append('Independent change count unavailable')
        if role=='Tester' and not step.get('checks_summary') and not any(
                n.get('name')=='Tester' and n.get('start') for n in steps[i+1:]):
            info=job.get('completion',{})
            if type(info.get('gate')) is bool:
                facts.append('Required checks ' + ('passed' if info['gate'] else 'failed'))
            if number(info.get('changed')):
                facts.append(str(info['changed'])+' files reported')
        if step.get('model') and step['model'] in ('gemma4:26b','qwen3.5:35b','qwen3.5:9b-q8_0','qwen3-coder:30b'):
            entry['model']=step['model']
        entry['step']=i+1
        entry['at']=step.get('end') or step.get('start') or job.get('start')
        if entry['state']=='needs-input':
            entry['handoff']='Owner response recorded' if job.get('answer') else 'Closed' if job.get('state')=='closed' else 'Owner decision'
        elif any(n.get('start') and n.get('name') in ROLES for n in steps[i+1:]):
            entry['handoff']=next(n['name'] for n in steps[i+1:] if n.get('start') and n.get('name') in ROLES)
        elif entry['state']=='in-progress':
            entry['handoff']='In progress'
        else:
            entry['handoff']='No further handoff recorded'
        step['decision_view']=entry


def chat(job):
    """Only fixed labels and numeric observations are safe for chat."""
    if not job.get('profile'):
        return ''
    stages=[s for s in job.get('steps',[]) if s.get('state') not in ('skipped','queued')]
    step=next((s for s in reversed(stages) if s.get('name')==job.get('blocked_at')),None)
    entry=describe(job,step or stages[-1]) if stages else None
    if not entry:
        return ''
    return '\n\n**Decision log** · '+entry['role']+' · '+entry['reason']+(
        ' '+ ' · '.join(entry['evidence'][:3]) if entry['evidence'] else '')
