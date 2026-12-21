"""Completion policy. Suggestions never supply permissions or replace a gate."""
import re

TESTER = ('Assess failures and coverage against the owner requirement in 90 words. '
          'Only use NEEDS_INPUT: followed by one question if a missing decision prevents '
          'verification of required behavior. Do not invent requirements. For example, '
          'an integer-only function need not handle floats unless requested. '
          'For nonblocking improvements end with a separate line OPTIONAL: and one suggestion. '
          'Never label defects, scope, safety or permission decisions optional. Test gate ')

OUTSIDE = 'Non-integer handling is outside the requested integer contract.'
EXTRA = 'Additional stress testing is optional for this contract.'
RISK = re.compile(r'\b(?:security|auth\w*|credential\w*|private|secret\w*|permission\w*|access|deploy\w*|install\w*|git|push|commit|network|database|data loss|corrupt\w*|delete\w*|unsafe|injection|vulnerab\w*|billing|payment\w*|failed|failure|incorrect|wrong|broken|mismatch|regression|crash\w*|required|mandatory|bypass|missing test|not implemented|ignore)\b',re.I)


def suggestion(request, question, suite):
    """High precision fallback for a single question about extending an explicit domain."""
    goal=request.split('\n\nImplementation plan v',1)[0]
    if suite!='unittest' or not question or len(question)>=550 or question.count('?')!=1:
        return ''
    if RISK.search(question) or re.search(r'(?i)owner clarification:|non[- ]?int|float|string|none\b|null\b|invalid|validat\w*|raises?|exception|type check|coerc\w*|reject\w*|error|overflow|bounds?|limit|stress|performance|large int|negative input|edge case',request):
        return ''
    if not re.search(r'(?i)\b(?:integer(?:s)?(?:[- ]only)? (?:[a-z]\b|input|argument|values?)|(?:input|argument|parameter|takes?|accepts?) (?:is |an |only )*integers?|integer[- ]only)\b',goal):
        return ''
    first,tail=question.split('?')
    # Only coverage commentary may follow a question. Any unrelated clause stays blocking.
    if tail.strip():
        words=set(re.findall(r'[a-z]+',tail.lower()))
        allowed=set('test gate true edge cases missing float inputs floats strings large integers causing overflow in fixed width environments and none values coverage is limited to standard integer ranges no stress testing exists tests additional for'.split())
        if words-allowed or not tail.strip().startswith('Test gate True.'):
            return ''
    if re.fullmatch(r'(?i)(?:does the business logic require handling|should (?:we|the function|this function|it) (?:also )?(?:handle|support|accept|reject|validate|test)) non[- ]integer (?:inputs|values)(?: \(e\.g\., floats or strings\))?(?: for [\x60\x27"]?[a-z_]\w*[\x60\x27"]?)?(?: to prevent silent type coercion errors)?',first):
        if re.search(r'(?i)\b(?:and|or|except|unless|but|without|instead)\b',first.replace('floats or strings','')):
            return ''
        return OUTSIDE
    if re.fullmatch(r'(?i)should we (?:also )?add stress tests(?: for large integers)?',first):
        return EXTRA
    return ''


def resolve(j, request, ok, independent, verdict, code, target):
    if (not ok or not target or not code or j.get('partial') or j.get('recoverable_failure')
            or not re.fullmatch(r'PASS[.!]?',verdict.strip('* \n'),re.I)):
        return ''
    m=re.search(r'(?m)^Independent checks: ([1-9]\d*)/\1\b',independent)
    if not m:
        return ''
    return suggestion(request,j.get('pending_decision',''),j['suite'])


def evidence(files, gate, independent, log, report):
    data=dict(gate=bool(gate),changed=len(set(files)),optional=bool(re.search(r'(?i)\bOPTIONAL:',report)))
    m=re.search(r'(?m)^Independent checks: (\d{1,6}/\d{1,6})\b',independent)
    if m:data['checks']=m[1]
    matches=re.findall(r'(?m)^Ran (\d{1,7}) tests? in ',log)
    if matches:data['tests']=int(matches[-1])
    return data


def summary(j):
    state=j.get('state')
    info=j.get('completion',{})
    lines=[]
    if any(r.get('advice') for s in j.get('steps',[]) for r in s.get('reviews',[]) if r.get('state')=='accepted'):
        lines.append('Optional design feedback recorded')
    if j.get('web_evidence'):
        lines.append('Web source inspected')
    if j.get('coordination'):
        lines.append('Technical questions routed internally')
    if state=='review' and j.get('technical_stop'):
        lines.append('Technical recovery stopped. Inspect the blocked stage. No implementation answer required.')
    if 'gate' in info:
        lines.append('Required checks '+('passed' if info['gate'] else 'failed'))
    if 'tests' in info:lines.append(str(int(info['tests']))+' tests run')
    if re.fullmatch(r'\d+/\d+',info.get('checks','')):lines.append('Independent checks '+info['checks'])
    if j.get('unverified_changes'):
        lines.append('File changes could not be verified. Inspect the worktree.')
    if 'observed_files' in j:
        count=int(j['observed_files'])
        lines.append(str(count)+' independently observed file changes' if count else 'No net file changes since approval')
        if not count:lines.append('No implementation verified')
        elif state=='done':lines.append('Verified against required checks and review')
        else:lines.append('Verification incomplete')
        if j.get('no_op_retry'):lines.append('One correction used after an empty edit')
    elif 'changed' in info:lines.append(str(int(info['changed']))+' reported files')
    stages=j.get('steps',[])
    browser=next((x.get('browser') for x in reversed(stages) if x.get('name')=='Tester' and x.get('start')),None)
    if browser:lines.append('Desktop and mobile browser checks passed' if browser.startswith('PASS') else 'Browser checks failed')
    reviewed=next((x.get('state') for x in reversed(stages) if x.get('name')=='Reviewer'),None)
    if reviewed=='done':lines.append('Reviewer passed')
    if j.get('end') and j.get('start'):lines.append(str(round(j['end']-j['start']))+'s')
    note=info.get('advisory')
    if note not in (OUTSIDE,EXTRA):note=''
    # Older saved reports can contain an inline marker. Do not copy model prose into chat.
    last=next((x.get('output','') for x in reversed(stages) if x.get('name')=='Tester'),'')
    optional=info.get('optional') or (info and re.search(r'(?i)\bOPTIONAL:',last.rsplit('\n\n',1)[-1]))
    if not note and optional:note='See the Tester stage for an optional suggestion.'
    outcome={'done':'Completed with suggestions' if note else 'Completed',
             'failed':'Failed — inspect the failed stage before retrying.',
             'review':'Manual review required. Check the evidence before accepting.',
             'paused':'Paused — resuming requires owner review.',
             'needs-input':'Decision required. No further work will start automatically.'}.get(state,'')
    return '\n\n'.join(filter(None,[outcome,' · '.join(lines),('Optional — '+note if note else '')]))
