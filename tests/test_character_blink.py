import unittest,json
from pathlib import Path
from playback import Playback,Font,OFF,from_config
ROOT=Path(__file__).resolve().parents[1]
class BlinkTests(unittest.TestCase):
    def player(self,text):
        p=Playback(Font.load(ROOT/'font.yaml'));p.enqueue(text);p.start();return p
    def test_repeated_character_goes_dark_then_relights(self):
        p=self.player('LL');lit=p.pattern
        p.advance(.399);self.assertEqual(p.pattern,lit)
        p.advance(.001);self.assertEqual(p.pattern,OFF)
        p.advance(.099);self.assertEqual(p.pattern,OFF)
        p.advance(.001);self.assertEqual(p.pattern,lit);self.assertEqual(p.index,1)
    def test_different_characters_have_all_lights_off(self):
        p=self.player('AB');p.advance(.4);self.assertEqual(p.pattern,OFF)
        p.advance(.1);self.assertEqual(p.pattern,p.font.patterns['B'])
    def test_word_gap_and_message_priority_preserved(self):
        p=self.player('A B');p.enqueue('NEW');p.advance(1.499)
        self.assertEqual(p.current.text,'A B');p.advance(.001);self.assertEqual(p.current.text,'NEW')
    def test_no_startup_messages_then_online_submission(self):
        p=from_config(Font.load(ROOT/'font.yaml'),ROOT/'messages.json');p.start();p.advance(30)
        self.assertIsNone(p.current);self.assertEqual(p.pattern,OFF)
        p.enqueue('ONLINE');self.assertEqual(p.current.text,'ONLINE')
    def test_invalid_blink_rejected(self):
        for v in (-1,251,float('nan'),True):
            with self.assertRaises(ValueError):Playback(Font.load(ROOT/'font.yaml'),character_gap_ms=v)
    def test_gui_has_camera_plugin_and_launcher_uses_config(self):
        self.assertIn('filename="CameraTracking"',(ROOT/'gazebo/gui.config').read_text())
        self.assertIn('--gui-config',(ROOT/'scripts/supervise_gazebo.py').read_text())
