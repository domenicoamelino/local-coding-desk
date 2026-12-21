"""Completion evidence. No model output grants authority or verifies a write."""
import re

WRITE = {'write', 'edit', 'apply_patch', 'patch', 'multiedit', 'multi_edit'}
CHANGE = re.compile(r'(?i)^(?:(?:please|now|also|can you|could you|i want you to)\s+)*(?:finish|refactor\w*|implement|add|create|build|fix|remove|delete|update|change|replace|edit|modify|rewrite|complete|rename|correct|repair|introduce|make|develop)\b')
READ_ONLY = re.compile(r'(?i)\b(?:read[- ]only|without (?:changes|editing|writing)|no (?:changes|edits|writes)|do not (?:edit|write|change|modify)|inspect only|plan only)\b')


def direct(job):
    """Classify a completed direct turn from tool receipts, never inferred diffs."""
    if job['state'] != 'done':
        return
    steps = job['steps']
    edits = [s for s in steps if s['name'].lower() in WRITE]
    failed = sum(s['state']=='failed' for s in edits)
    writes = sum(s.get('tool_status')=='completed' for s in edits)
    if edits:
        job['state'] = 'failed' if failed == len(edits) else 'review'
        job['outcome'] = ('No successful edit. ' if failed == len(edits) else
                          'Partial edit activity. ' if failed else 'Edits reported. ')
        job['outcome'] += f'{writes} successful, {failed} failed. No independent verification.'
    elif CHANGE.search(job['title']) and not READ_ONLY.search(job['title']):
        job['state'] = 'review'
        job['outcome'] = 'No confirmed write. Inspect the worktree before accepting.'
    elif any(s['state']=='failed' for s in steps):
        job['state'] = 'review'
        job['outcome'] = 'Tool failure. Check the stage log.'
    else:
        job['outcome'] = 'Conversation ended. No implementation verified.'


def changes(original, current):
    before, after = original['hashes'], current['hashes']
    return sorted(f for f in before.keys() | after.keys() if before.get(f)!=after.get(f))


def record(job, step, files, turn):
    step['observed_changes'] = len(turn)
    job['observed_files'] = len(files)
    job.pop('completion', None)  # a previous test result cannot certify a new edit
    if not files:
        job['outcome'] = 'No net file changes since approval.'
    elif not turn:
        job['outcome'] = 'Correction produced no additional change. Earlier work needs review.'
    else:
        job['outcome'] = 'Changes detected. Verification pending.'


def finalize(job):
    if 'observed_files' not in job or job['state']=='paused':
        return
    count = job['observed_files']
    info = job.get('completion', {})
    if job['state']=='done':
        reviewer = next((s for s in reversed(job['steps']) if s.get('name')=='Reviewer'), {})
        if count and info.get('gate') and reviewer.get('state')=='done' and not job.get('partial'):
            job['outcome']='Verified against required checks and review.'
            return
        job['state']='review'
    if not count:
        job['outcome']='No net file changes since approval.'
    else:
        job['outcome']='Changes detected. Verification incomplete.'
    if job.get('no_op_retry'):
        job['outcome']+=' One correction used.'


def can_retry(job, attempt, request, step):
    return (attempt == 0 and not READ_ONLY.search(request)
            and not job.get('correction_used') and not job.get('no_op_retry')
            and not job.get('partial') and not step.get('denied')
            and not job.get('pending_decision') and not job.get('coordinator'))
