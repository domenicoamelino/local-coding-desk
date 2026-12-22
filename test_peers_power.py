import unittest
from unittest.mock import Mock
from peers_power import Awake

class PowerTests(unittest.TestCase):
 def test_lifecycle(self):
  api=Mock();api.PowerCreateRequest.return_value=17
  with Awake(api) as a:
   a.update(False)
   api.PowerCreateRequest.assert_not_called()
   a.update(True);a.update(True)
   api.PowerSetRequest.assert_called_once_with(17,1)
   a.update(False);a.update(False)
   api.PowerClearRequest.assert_called_once_with(17,1)
   api.CloseHandle.assert_called_once_with(17)
   a.update(True)
  self.assertEqual(api.PowerClearRequest.call_count,2)
  self.assertEqual(api.CloseHandle.call_count,2)
 def test_failed(self):
  api=Mock();api.PowerCreateRequest.return_value=12
  api.PowerSetRequest.return_value=False
  with Awake(api) as a:
   self.assertIn('unavailable',a.update(True))
   self.assertIsNone(a.handle)
   api.CloseHandle.assert_called_once_with(12)
 def test_exception(self):
  api=Mock();api.PowerCreateRequest.return_value=99
  with self.assertRaises(RuntimeError):
   with Awake(api) as a:
    a.update(True);raise RuntimeError('exit')
  api.PowerClearRequest.assert_called_once_with(99,1)
 def test_native(self):
  with Awake() as a:
   self.assertEqual(a.update(True),'System awake requested')
   self.assertEqual(a.update(False),'Idle sleep allowed')

