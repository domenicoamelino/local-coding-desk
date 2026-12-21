"""Owner obligations and bounded, non-authorizing diagnostics."""
import re,time
def requirements(request,full,c):
 rows=[('File',v) for v in c['files']]+[('Interface',v) for v in c['api']]+[('Term',v) for v in c['terms']]
 if full and full.get('category'):
  rows+=[('Category',full['category']),('Form','Selector'),('Display','Monthly category breakdown'),('Test','Unknown category rejection')]
 for part in re.split(r'(?<=[.!?])\s+|\n+',request):
  if part.strip():rows.append(('Owner',part.strip()))
 return rows
def monthly(text):
 return any(re.search(r'(?i)\b(?:breakdown|category totals|monthly summary|(?:month\w*|monthly).{0,55}(?:by category|per category|category (?:sum|total|aggregat)\w*)|(?:per.category|by category|category (?:sum|total|aggregat)\w*).{0,50}month\w*)\b',s) and not re.search(r'(?i)\b(?:skip|ignore|omit|exclude|without|never|not|disable)\b',s) for s in re.split(r'[.;\n]',text))
def bind(d,request,full,item):
 if not full or not full.get('category') or not isinstance(d,dict) or not isinstance(d.get('steps'),list) or not all(isinstance(x,str) for x in d['steps']):return
 if not re.search(r'(?i)\bmonthly category breakdown\b',request) or re.search(r'(?i)\b(skip|ignore|omit|exclude|without|never|not|disable)\b',request):return
 text='\n'.join(d['steps'])
 if monthly(text) or re.search(r'(?i)\b(skip|ignore|omit|exclude|without|never|not|disable)\b',text):return
 if 'main.tsx' not in (d.get('files') or []):return
 item['repair']='Carry forward explicit owner requirement for monthly category breakdown. Verify with independent browser check.'
 d['steps'].append('In main.tsx include '+full['category']+' in the monthly category breakdown. Verify the selected month, transaction and total after reload.')
def record(j):
 if not j.get('profile'):return
 rows=j.setdefault('timeline',[])
 for i,n in enumerate(j.get('steps',[])):
  if n.get('state') in ('queued',None):continue
  key=[i,n['state'],len(n.get('reviews',[])),[[r['state'],len(r['attempts'])] for r in n.get('assignments',[])]]
  if n.get('_logged')==key:continue
  n['_logged']=key
  rows.append(dict(at=time.time(),role=n.get('name','Intake'),state=n['state'],model=n.get('model',''),step=i+1,files=[r['file']+' '+r['state'] for r in n.get('assignments',[])]))
  if n.get('decision'):rows[-1]['decision']=n['decision']
 del rows[:-180]
def explicit(j,text,request):
 if re.search(r'(?i)\b(?:not|never|except|unless|skip|omit|without|instead|maybe|optional|exclude|ignore|don.t|no)\b',request):return
 cat=(j.get('full') or {}).get('category')
 if cat and re.fullmatch(r'(?i:should )'+re.escape(cat)+r'(?i: (?:appear|be included|be shown) in the monthly category breakdown\?)',text) and re.search(r'\b'+re.escape(cat)+r' in the monthly category breakdown\b',request):
  return 'The owner explicitly requested '+cat+' in the monthly category breakdown.'
 match=re.fullmatch(r'(?i:what (?:is|should be) the (?:site|website|project) title\?)',text)
 values=re.findall(r'(?im)^\s*(?:site|website|project) title: *([\w .-]{1,80})$',request)
 if match and len(values)==1:return 'Explicit title from owner request: '+values[0]

def observed(j,n,text,digest):
 # Only trusted browser adapter results tied to the exact current snapshot.
 f=j.get('full') or {}
 cat=f.get('category')
 if not cat or n.get('name')!='Tester' or not digest or n.get('checked_revision')!=digest:return
 if 'PASS browser selector, transaction, category and total with synthetic API' not in n.get('acceptance',[]):return
 name=re.escape(cat)
 clean=text.replace('`','').replace('"','').replace("'","")
 patterns=[r'Does the frontend main\.tsx require a new dropdown option for '+name+r' to match the backend validation, or is it already present\?',r'Is '+name+r' (?:already )?(?:present|available|included) in the (?:category )?(?:dropdown|selector)\?',r'Does (?:the )?(?:category )?(?:selector|dropdown) (?:already )?(?:include|contain) '+name+r'\?']
 if any(re.fullmatch(p,clean,re.I) for p in patterns) and cat in clean:
  return 'Offline Chromium selected the month and confirmed '+cat+' in the dropdown and breakdown with a synthetic API.'
