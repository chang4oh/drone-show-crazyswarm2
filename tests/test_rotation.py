import json
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from trajectory import Show

class RotationTests(unittest.TestCase):
    def test_hold_playback_resume_and_land(self):
        elapsed=[]
        player=SimpleNamespace(advance=elapsed.append,stop=lambda:None)
        show=Show(player,json.loads((ROOT/'spec.json').read_text()))
        show.phase='SHOW'
        show.tick(.2)
        angle=show.angle;positions=show.xyz[:]
        show.rotation_enabled=False
        show.tick(.5)
        self.assertEqual(show.angle,angle)
        self.assertEqual(show.xyz,positions)
        self.assertEqual(elapsed, [.2,.5])
        show.rotation_enabled=True
        show.tick(.2)
        self.assertGreater(show.angle,angle)
        show.rotation_enabled=False
        show.land()
        for _ in range(3000):
            show.tick(.02)
            if show.phase=='DONE':break
        self.assertEqual(show.phase,'DONE')
        self.assertEqual(show.angle,0.)
