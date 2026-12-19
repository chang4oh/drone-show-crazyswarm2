import unittest,tempfile,json,math
from pathlib import Path
from inbox import Inbox
from playback import Font
from geometry import collision_center
ROOT=Path(__file__).resolve().parents[1]
class SharedChat(unittest.TestCase):
    def test_names_colors_shared_history_and_snapshots(self):
        with tempfile.TemporaryDirectory() as d:
            box=Inbox(Path(d)/'db');font=Font.load(ROOT/'font.yaml')
            a=box.join(name='Chang',color='violet');b=box.join(name='Alex',color='green')
            with self.assertRaises(ValueError):box.join(name='Other',color='violet')
            box.submit(a['token'],'HELLO',font)
            message=box.status(b['token'])['messages'][0]
            self.assertEqual((message['name'],message['color']),('Chang','violet'))
            box.join(a['token'],name='Changed',color='red')
            self.assertEqual(box.status()['messages'][0]['name'],'Chang')
            self.assertNotIn('token',message)
    def test_offset_rotates_with_body(self):
        self.assertEqual(collision_center((0,0,1),(0,0,0,1)),(0,0,.98175))
        p=collision_center((0,0,1),(0,math.sqrt(.5),0,math.sqrt(.5)))
        self.assertAlmostEqual(p[0],-.01825);self.assertAlmostEqual(p[2],1)
    def test_generated_physical_dimensions_and_dark_scene(self):
        import xml.etree.ElementTree as ET
        from gazebo.make_world import build_world
        root=ET.fromstring(build_world('mesh.dae',json.loads((ROOT/'spec.json').read_text())))
        self.assertEqual(root.findall('world/light'),[])
        collision=root.find("world/model[@name='cf1']/link/collision")
        self.assertEqual(collision.find('geometry/box/size').text,'0.092 0.092 0.0365')
        self.assertEqual(collision.find('pose').text,'0.0 0.0 -0.01825 0 0 0')
