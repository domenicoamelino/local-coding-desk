from invoice import total
from decimal import Decimal,ROUND_HALF_UP
for p in (0,1,5,99,125,10**16+1):
 for d in range(101):
  lines=[(p,1),(3,2)]
  expected=int((Decimal(p+6)*(100-d)/100).quantize(Decimal(1),rounding=ROUND_HALF_UP))
  assert total(lines,discount=d)==expected,(lines,d)
for d in (-1,101):
 try:total([(10,1)],discount=d)
 except ValueError:continue
 raise AssertionError(d)
assert total([(5,1)])==5
print('609 independent checks passed')
