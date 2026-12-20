from pathlib import Path
def edit(name,pairs):
 p=Path(name);s=p.read_text()
 for a,b in pairs:
  assert s.count(a)==1,a
  s=s.replace(a,b)
 compile(s,name,'exec');p.write_text(s)
edit('conversation.py',[("  if data['profile']=='adaptive':", """  import expense_contract as ec
  profile=ec.profile(s,data['suite'],data['prompt'])
  if profile:
   if spec:raise ValueError('Choose one contract')
   data['expense_contract']=profile
   gate='Independent expense v1 checks · '+profile[:16]+' · '+('API, leap months, PostgreSQL, strict bounds, rollups. Only api.py, summary.py, api_test.py.' if data['suite']=='python' else 'TypeScript, amount, repeat parser and form wiring. Only main.tsx, money.ts, money.test.ts. Browser validation follows separately.')
  if data['profile']=='adaptive':""")])
edit('team.py',[("  global current\n  j['recoverable']", """  import expense_contract as ec
  if ec.profile(s,d['suite'],d['prompt'])!=d.get('expense_contract'):raise ValueError('Acceptance contract changed')
  if d.get('expense_contract'):j['expense_contract']=d['expense_contract']
  global current
  j['recoverable']"""),("   log=independent+'\\n'+log","""   if j.get('expense_contract'):
    import expense_contract as ec
    if ec.profile(s,suite,request)!=j['expense_contract']:raise ValueError('Acceptance contract changed')
    p.admit(512,128)
    accepted,independent=ec.check(s,suite,files)
    if not accepted:ok=False;defects.append(independent)
   log=independent+'\\n'+log"""),("   if passed and not target:","   if passed and not target and not j.get('expense_contract'):")])

