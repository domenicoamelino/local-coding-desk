"""Short-lived owner drafts. No credentials, approval links or assistant output."""
import json
import os
import re
import tempfile
import time

TTL = 86400
HINT = '\n\nReply in this chat, type "show draft" for context or "forget draft" to start over. Nothing started.'
QUESTIONS = {
    'source': 'Would you like to start from scratch or use an existing repository?',
    'name': 'What short local project name should I use? For example, lunar-blog.',
    'repository': 'What is the full public GitHub HTTPS URL? Include a local name with “as name” if you like.',
    'open': 'Which existing local workspace should I open?',
}
SLUG = r'[a-z0-9][a-z0-9_-]{0,40}'
URL = r'https://github\.com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+'
CANCEL = {'forget draft','cancel draft','start over','cancel','discard draft'}
SHOW = {'show draft','what did we discuss?','what were we discussing?'}
STOP = 'I could not resolve that safely. I cleared this draft to avoid repeating the question. Please describe one complete goal. Nothing started.'


def save(root, chat, draft):
    path = root / chat
    if not draft:
        path.unlink(missing_ok=True)
        return
    with tempfile.NamedTemporaryFile(dir=root, mode='w', delete=False) as f:
        json.dump(draft, f)
    os.replace(f.name, path)


def load(state, chat, scope):
    root = state / 'coding-drafts'
    root.mkdir(mode=0o700, exist_ok=True)
    for path in root.iterdir():
        if path.is_file() and path.stat().st_mtime < time.time()-TTL:
            path.unlink(missing_ok=True)
    path = root / chat
    draft = json.loads(path.read_text()) if path.exists() else {}
    if draft and draft['scope'] != scope:
        save(root, chat, None)
        return root, None
    return root, draft


def ask(root, chat, scope, draft, text, key, question):
    previous = draft.get('questions', [])
    if key in previous or len(previous) >= 5 or len(text) > 4000:
        save(root, chat, None)
        return STOP
    save(root, chat, dict(scope=scope, text=text, questions=previous+[key], question=question))
    return question + HINT


def literal_name(line):
    m = re.fullmatch(r"(?:(?:call|name) it |(?:local )?name is |use )?("+SLUG+r")[.!]?", line, re.I)
    if not m or m[1] in ('yes','no','it','okay','ok','sure','continue','whatever','anything','skip'):
        return ''
    return m[1] if re.fullmatch(SLUG, m[1]) else ''


def workspace(text, line, key):
    """Return a question key, a validated workspace operation, or no match."""
    if not key:
        if re.search(r'\b(create|start|set up|make)\b.*\b(blank|empty|new) (?:local )?project[.!?]?$', line, re.I):
            return 'name'
        if (re.search(r'\b(create|build|start|make|develop|want|set up)\b', line, re.I)
                and re.search(r'\b(website|web site|blog|portfolio)\b', line, re.I)
                and not re.search(r'\b(add|fix|change|update|edit|test|modify)\b|\b(in|on|to|for) (my |the )?(current|existing|active)\b|https://|[.](js|tsx|mdx)|\b(named|called)\b',line,re.I)):
            return 'source'
        return
    if key == 'source':
        if re.search(r'\b(scratch|blank|empty)\b',line,re.I) and re.search(r'existing|github|repo',line,re.I):
            return 'source'
        if re.search(r'\b(scratch|blank|empty|new project)\b', line, re.I):
            return 'name'
        if re.search(r'\b(local|workspace)\b',line,re.I) and not re.search('github|https:',line,re.I):
            return 'open'
        if not re.search(r'repo|existing|github', line, re.I):
            return 'source'
        key = 'repository'
    if key == 'repository':
        match = re.fullmatch(r'(?:[Uu]se )?('+URL+r')(?: as ('+SLUG+r'))?',line)
        if not match or '..' in line:
            return 'repository'
        if not match[2]:
            return 'name'
        return 'clone',dict(project=match[2],url=match[1])
    if key in ('name','open'):
        name = literal_name(line)
        if not name:
            return key
        if key == 'open':
            return 'switch', dict(project=name)
        urls = re.findall(URL, text)
        if urls:
            return 'clone', dict(project=name, url=urls[-1])
        return 'create', dict(project=name)
