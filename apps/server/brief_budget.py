"""Local Expert estimates. No billing or tokenizer network request."""
DEFAULT=8192
MAX_GOAL=10000
RATES={'gpt-6.3-astra':(8,40),'gpt-6.2-astra':(8,40),'gpt-6.2-sol':(2,10),'gpt-6.1-terra':(1,5)}

def limit():
    import administration as admin
    import engine as e
    p=admin.STORE/'current.json'
    return e.read(p).get('expertBudget',DEFAULT) if p.is_file() else DEFAULT

def estimate(text,model):
    tokens=(len(text.encode())+2)//3
    budget=limit()
    rate=RATES.get(model)
    return dict(tokens=tokens,budget=budget,over=tokens>budget,
        usd=round(((tokens+1100)*rate[0]+300*rate[1])/1e6,6) if rate else None)

def require(text):
    s=estimate(text,None)
    if s['over']:
        raise ValueError(f"Estimated {s['tokens']} input tokens exceeds {s['budget']}. Edit the brief or adjust the Expert budget in Settings. Nothing sent.")
