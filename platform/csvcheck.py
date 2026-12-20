from parser import parse
from orders import totals
s='sku,qty\r\n'
assert parse(s)==[] and totals(s)=={}
x=s+' A ,2\n\n"a,b",3\nA,5\na,1\n'
assert parse(x)==[('A',2),('a,b',3),('A',5),('a',1)]
assert totals(x)=={'A':7,'a,b':3,'a':1}
for r in [' ,1','a,0','a,-1','a,1.3','a,','a','a,1,2','a,abc']:
 try:parse(s+r)
 except ValueError:continue
 raise AssertionError(r)
print('11 independent checks passed')
