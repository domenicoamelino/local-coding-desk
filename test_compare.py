import unittest,gemma_context as gc
from unittest.mock import patch

class Protocol(unittest.TestCase):
    def setUp(self):
        self.data=dict(messages=[dict(role='user',content='show changed code')],tools=[dict(type='function',function=dict(name='read'))])
        self.call=dict(tool_calls=[dict(function=dict(name='read',arguments=dict(path='index.html')))])
    def test_fragment_turn(self):
        p=gc.prepare(self.data,'qwen3-coder:30b',True)
        self.assertNotIn('tools',p)
        self.assertEqual(len(self.data['messages']),1)
        with self.assertRaises(ValueError):gc.validate_calls(self.call,p)
    def test_native(self):
        p=gc.prepare(self.data,'qwen3-coder:30b')
        gc.validate_calls(self.call,p)
        self.call['tool_calls'][0]['function']['name']='edit'
        with self.assertRaises(ValueError):gc.validate_calls(self.call,p)
    def test_replay_xml(self):
        with self.assertRaises(ValueError):
            gc.validate_calls(dict(content='<function=read>\n<parameter=path>\nindex.html\n</parameter>\n</function>\n</tool_call>'),{})
    def test_context_isolated(self):
        with patch.object(gc,'CONTEXT',131072):
            self.assertEqual(gc.prepare(self.data,'qwen3-coder:30b',True)['options']['num_ctx'],131072)
        self.assertEqual(gc.CONTEXT,262144)

