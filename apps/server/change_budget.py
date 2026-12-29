"""Owner WebUI Expert budget. Serialize reservations with the existing account lock."""
import time
import engine as e
import syncfiles as sf
import brief_budget as bb

LIMIT = 15000

def count(usage):
    return max(usage.get('total_tokens') or 0,
               (usage.get('input_tokens') or 0)+(usage.get('output_tokens') or 0))

def status(home,flow):
    path=home/'expert-budget.json'
    if path.exists():
        entries=e.read(path)
    else:
        # Seed existing changes exactly once on their next submission.
        entries=[]
        for reply in home.glob('*.reply.json'):
            entries.append(dict(usage=e.read(reply).get('usage',{})))
        if (home/'corrected.json').exists():
            entries.append(dict(usage=e.read(home/'corrected.json').get('usage',{})))
        for jid in flow.get('runs',[]):
            for result in e.locate(jid).glob('expert-*.json'):
                if result.stem.startswith(('expert-intervention','expert-timeout')):
                    entries.append(dict(usage=e.read(result).get('usage',{})))
    used=sum(count(x.get('usage',{})) for x in entries)
    reserved=sum(x.get('reserve',0) for x in entries if not count(x.get('usage',{})))
    return dict(limit=LIMIT,used=used,reserved=reserved,remaining=max(0,LIMIT-used-reserved),
                calls=len(entries),entries=entries)

def reserve(home,text,phase):
    bb.require(text)
    state=status(home,e.read(home/'state.json'))
    # CLI instructions and output allowance. The subscription CLI has no hard billing cap.
    amount=bb.estimate(text,None)['tokens']+1100+(700 if phase=='plan' else 350)
    if (phase.startswith('checkpoint') or phase.startswith('intervention')) and state['remaining']-amount<2600:raise ValueError('Expert budget reserved for final review')
    if amount>state['remaining']:
        raise ValueError(f"Expert budget · {state['remaining']} of {LIMIT} tokens left, estimated {amount} needed. Nothing sent.")
    entries=state['entries']
    entries.append(dict(time=time.time(),phase=phase,reserve=amount))
    sf.save(home/'expert-budget.json',entries)
    return entries

def send(home,entries,account,*args):
    result,usage=account.ask(*args)
    entries[-1]['usage']=usage
    sf.save(home/'expert-budget.json',entries)
    return result,usage
