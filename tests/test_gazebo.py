import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('make_world',ROOT/'gazebo/make_world.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class GazeboTests(unittest.TestCase):
 def test_preview_and_drop_world(self):
  c=module.load_spec(ROOT/'spec.json')
  for drop in (False,True):
   world=ET.fromstring(module.build_world('file:///tmp/example.dae',c,drop)).find('world')
   drones=[m for m in world.findall('model') if m.get('name').startswith('cf')]
   self.assertEqual(len(drones),1 if drop else 9)
   self.assertEqual(drones[0].findtext('static'),'false' if drop else 'true')
   self.assertEqual(len(world.findall('plugin')),3)
   self.assertIsNotNone(drones[0].find('link/inertial/inertia'))
if __name__=='__main__':unittest.main()
