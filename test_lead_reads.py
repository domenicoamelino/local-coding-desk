from unittest import TestCase
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile,json,copy
import coordination,engineering,lead_reads,peers,gemma_context

class ReadRecovery(TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name).resolve()/'project';self.root.mkdir()
  (self.root/'file.txt').write_text('abc')
  self.peer=peers.Peers(self.root,Mock(),False)
  self.peer.journal=engineering.Journal(self.root)
 def prepare(self,entries,developer=False):
  history=[dict(role='user',content='task')];records={}
  for i,item in enumerate(entries):
   if item=='new':
    history.append(dict(role='user',content='new request'));continue
   name='read' if isinstance(item,dict) else item
   args=item if isinstance(item,dict) else {}
   history.extend([dict(role='assistant',tool_calls=[dict(id=str(i),function=dict(name=name,arguments=json.dumps(args)))]),dict(role='tool',tool_call_id=str(i),content='1: abc')])
   records[str(i)]=dict(status='completed',input=args,content=[dict(text='1: abc')])
  data=dict(messages=history,tools=[dict(type='function',function=dict(name=x)) for x in (['edit','read'] if developer else ['edit','read','subagent'])])
  self.p=gemma_context.request(data)
  with patch('recovery.results',return_value=records):self.peer.before(self.p,data)
  self.assertEqual(history[-1]['content'],'1: abc')
 def message(self,**kw):
  return dict(tool_calls=[dict(function=dict(name='read',arguments=dict(path='file.txt',**kw)))])
 def test_existing_triple(self):
  self.prepare([dict(path='file.txt')]*3)
  self.assertTrue(lead_reads.redirect(self.peer,self.p,self.message()))
  self.assertEqual(sum(m.get('content')=='1: abc' for m in self.p['messages']),1)
 def test_distinct(self):
  self.prepare([dict(path='file.txt')]*2)
  self.assertIsNone(lead_reads.redirect(self.peer,self.p,self.message(offset=3,limit=15)))
 def test_new_request_and_edit(self):
  for key in ['new','edit','write','shell','subagent']:
   self.prepare([dict(path='file.txt'),key,dict(path='file.txt')])
   self.assertIsNone(lead_reads.redirect(self.peer,self.p,self.message()))
 def test_window_alias(self):
  self.prepare([dict(path='file.txt',offset=10,limit=70),dict(path='./file.txt',offset=11,limit=70)])
  self.assertTrue(lead_reads.redirect(self.peer,self.p,self.message(offset=13,limit=70)))
 def test_other_file(self):
  self.prepare([dict(path='file.txt')]*2)
  self.assertIsNone(lead_reads.redirect(self.peer,self.p,dict(tool_calls=[dict(function=dict(name='read',arguments=dict(path='other.txt')))])))
 def test_exhausted(self):
  self.prepare([dict(path='file.txt')]*2)
  invoke=Mock(return_value=dict(message=self.message()))
  result=engineering.coordinate(self.peer,self.p,invoke)
  self.assertEqual(invoke.call_count,3)
  self.assertNotIn('tool_calls',result['message'])
  self.assertIn('Blocked',result['message']['content'])
 def test_nonread(self):
  with self.assertRaisesRegex(ValueError,'Repeated identical calls'):self.prepare(['grep']*3)
 def test_developer(self):
  self.prepare([dict(path='file.txt')]*3,True)
  self.assertEqual(self.peer.watch.last_count,3)
  self.assertFalse(self.peer.read_tail)

