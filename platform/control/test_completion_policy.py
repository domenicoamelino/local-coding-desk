import unittest
import completion_policy as policy


class Decisions(unittest.TestCase):
    def setUp(self):
        self.j=dict(suite='unittest',pending_decision='Should we also handle non-integer inputs?')
        self.args=[self.j,'Return twice the integer n.',True,'Independent checks: 3/3','PASS','def double(n): return n*2',True]

    def test_outside(self):
        self.assertEqual(policy.resolve(*self.args),policy.OUTSIDE)
        self.j['pending_decision']='Should we add stress tests?'
        self.assertEqual(policy.resolve(*self.args),policy.EXTRA)

    def test_blockers(self):
        for question in ('Should we handle non-integer inputs and negative numbers?',
                         'Should we also handle non-integer inputs? Data loss observed.',
                         'Should we handle non-integer inputs? Should we install a package?',
                         'Which currency should I use?', 'Should we access the database?',
                         'Should we handle non-integer inputs for security?'):
            self.j['pending_decision']=question
            self.assertFalse(policy.resolve(*self.args))

    def test_gates(self):
        for index,value in [(1,'Return twice n.'),(1,'Validate integer n and reject floats.'),(2,False),
                            (3,'Independent checks: 2/3'),(4,'FIX'),(4,'PASS but unsafe'),(5,''),(6,None)]:
            args=self.args.copy()
            args[index]=value
            self.assertFalse(policy.resolve(*args))
        self.j['partial']=True
        self.assertFalse(policy.resolve(*self.args))

    def test_inline_note(self):
        text='Passed. OPTIONAL: private suggestion'
        self.assertTrue(policy.evidence([],True,'','',text)['optional'])
        j=dict(state='done',completion=dict(gate=True,optional=False),steps=[dict(name='Tester',output=text)])
        shown=policy.summary(j)
        self.assertIn('Completed with suggestions',shown)
        self.assertNotIn('private suggestion',shown)

    def test_summary(self):
        data=policy.evidence(['a','b'],True,'Independent checks: 3/3','Ran 49 tests in 0.1s','OPTIONAL: private opinion')
        for state,label in [('done','Completed with suggestions'),('review','Manual review'),('failed','Failed'),
                            ('paused','Paused'),('needs-input','Decision required')]:
            shown=policy.summary(dict(state=state,completion=data))
            self.assertIn(label,shown)
            self.assertIn('49 tests run',shown)
            self.assertNotIn('private opinion',shown)
            if state!='done':self.assertNotIn('Completed',shown)


if __name__=='__main__':
    unittest.main()
