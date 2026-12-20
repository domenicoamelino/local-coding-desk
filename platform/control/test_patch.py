from pathlib import Path
import tempfile
import exact_patch as x,patch_worker as w,coverage_gate as c,review_evidence as rev
def deny(fn):
 try:fn()
 except (ValueError,SyntaxError):return
 raise AssertionError('Expected refusal')
for path in ['../bad.py','/tmp/bad.py','.git','dir/../m.py','secrets.py','file.sh']:deny(lambda:x.target([path]))
for pairs in [[['x','y']],[['a','b']],[['abc','abcd'],['bc','cd']],[['','a']],[['abc','abc']]]:deny(lambda:w.apply('abca',pairs))
assert w.apply('ab cd',[['cd','ef'],['ab','cd']])=='cd ef'
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'.git').write_text('protected');f=p/'a.py'
 f.write_text('a=1\nb=2\n')
 edits=[dict(file=f.name,old='a=1',new='a=3'),dict(file=f.name,old='b=2',new='b=4')]
 packet,out=x.prepare(f.name,f.read_text(),edits)
 deny(lambda:x.sandbox(p,dict(packet,after='bad')))
 assert f.read_text()=='a=1\nb=2\n'
 x.sandbox(p,packet)
 assert out==f.read_text()=='a=3\nb=4\n'
 deny(lambda:x.sandbox(p,packet))
 deny(lambda:x.sandbox(p,dict(packet,name='../a.py')))
 test=p/'other.py';test.write_text('a=1\nb=2\n');f.unlink();f.symlink_to(test)
 deny(lambda:x.sandbox(p,packet))
 f.unlink();f.hardlink_to(test)
 deny(lambda:x.sandbox(p,packet))
 assert test.read_text()=='a=1\nb=2\n' and (p/'.git').read_text()=='protected'
print('PASS sandbox isolation, replay, stale hash, overlap, hardlink, symlink, traversal and exact multi-replacement')
for f,old,new,log in [('test_a.py','def test_one():\n assert a==1','def test_one():\n assert True','test_a.py::test_one PASSED'),('money.test.ts',"test('one',()=>{assert.equal(a,1)})","test('one',()=>{assert.ok(true)})",'✔ one (1ms)')]:
 def check(text,result=log):return c.compare('expense-validation',{f:old},{f:text},result)[0]
 assert check(new) and check('') and check(old+'\n'+old) and check(old+'\n','')
 assert not check(old+'\n')
 assert check(old.replace("test(","test.skip(") if f.endswith('ts') else '@pytest.mark.skip\n'+old)
print('PASS same-count assertion weakening, removed/skipped, duplicate and unexecuted tests')
data=rev.packet({'a.py':'x=0'},{'a.py':'x=1'},'passed',[],str)
assert rev.evaluate('PASS',data,False)[0]=='FIX'
assert rev.evaluate('PASS',data,True)[0]=='PASS'
for v in ['PASS despite failure','FIX\nb.py\nx=1\nwrong','FIX\na.py\nx=4\nwrong','FIX guessing']:assert rev.evaluate(v,data,True)[0]=='review'
assert rev.evaluate('FIX\na.py\nx=1\nMust return two',data,True)[0]=='FIX'
print('PASS unsupported review blocked and runner veto preserved')
