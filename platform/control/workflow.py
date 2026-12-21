"""One logical workflow per verified chain of owner-approved attempts.

This read model never resolves authority. Actions still require the exact
attempt id, project, checkpoint, snapshot and owner checks.
"""
import json
import re


def records(folder):
    for path in folder.glob('*.json'):
        if path.is_symlink() or not re.fullmatch('[a-f0-9]{20}', path.stem):
            continue
        row = json.loads(path.read_text())
        if row.get('id') == path.stem:
            yield row


def chains(rows):
    """Only join reciprocal, same-project links. Leave orphans and cycles visible."""
    index = {row['id']: row for row in rows}
    edges = {}
    for key, row in index.items():
        child = row.get('followup')
        if not isinstance(child, str) or child not in index or child == key:
            continue
        next_row = index[child]
        if (row.get('state') == 'answered' and row.get('project')
                and row['project'] == next_row.get('project')
                and next_row.get('parent') == key):
            edges[key] = child
    seen = set()
    for key in index.keys() - set(edges.values()):
        chain = []
        while key not in seen:
            seen.add(key)
            chain.append(index[key])
            if key not in edges:
                break
            key = edges[key]
        yield chain
    for key in index.keys() - seen:
        yield [index[key]]


def project(rows, detailed=False):
    for chain in chains(rows):
        first, current = chain[0], chain[-1]
        view = dict(current, workflow_id=first['id'], attempt_count=len(chain),
                    workflow_start=first['start'], workflow_source=first['source'],
                    workflow_title=first['title'], attempt_ids=[r['id'] for r in chain])
        if detailed:
            view['history'] = [
                {k: row[k] for k in ('id', 'start', 'end', 'state', 'source', 'title',
                                     'blocked_at', 'question', 'answer', 'steps', 'timeline',
                                     'resolved', 'resumes', 'profile') if k in row}
                for row in chain[:-1]]
        yield view


def identity(row, folder):
    if not row.get('parent'):
        return row['id']
    for group in chains(records(folder)):
        if any(item['id'] == row['id'] for item in group):
            return group[0]['id']
    return row['id']
