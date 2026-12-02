import unittest
from unittest.mock import Mock
from status_light import apply
class LightTest(unittest.TestCase):
    def test_states(self):
        led=Mock()
        apply(led,{"cameras":2});led.on.assert_called_once()
        apply(led,{"cameras":2,"recording":True});led.blink.assert_called_with(on_time=.8,off_time=.8)
        apply(led,{"cameras":1});led.blink.assert_called_with(on_time=.15,off_time=.15)
