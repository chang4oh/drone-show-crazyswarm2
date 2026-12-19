import math
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gazebo.flight_world import flight_world,bridges
from gazebo.position_control import command
from trajectory import load_spec
SPEC=load_spec(Path(__file__).resolve().parents[1]/'spec.json')
class PoweredGazeboTests(unittest.TestCase):
    def test_nine_powered_models(self):
        root=ET.fromstring(flight_world('file:///test/model.dae',SPEC))
        for i in range(1,10):
            m=root.find(f"world/model[@name='cf{i}']")
            self.assertEqual(m.findtext('static'),'false')
            self.assertEqual(len(m.findall('joint')),4)
            self.assertAlmostEqual(sum(float(l.findtext('inertial/mass')) for l in m.findall('link')),.029)
            joints={j.attrib['name'] for j in m.findall('joint')}
            motors=m.findall("plugin[@name='gz::sim::systems::MulticopterMotorModel']")
            self.assertEqual(len(motors),4)
            self.assertEqual({p.findtext('jointName') for p in motors},joints)
            control=m.find("plugin[@name='gz::sim::systems::MulticopterVelocityControl']")
            self.assertEqual({r.findtext('jointName') for r in control.findall('rotorConfiguration/rotor')},joints)
            self.assertIsNotNone(m.find(f"link[@name='cf{i}_body']/visual[@name='led']"))
    def test_bridge_isolation(self):
        b=bridges();self.assertEqual(len(b),28)
        self.assertEqual(sum(x['ros_topic_name']=='/clock' for x in b),1)
        self.assertTrue(all(x['ros_topic_name'].startswith('/gazebo_show/') for x in b[1:]))
        self.assertEqual(len({x['ros_topic_name'] for x in b}),28)
    def test_body_frame_includes_pitch(self):
        q=(0,math.sin(math.pi/8),0,math.cos(math.pi/8))
        v,y=command((.1,0,0),(0,0,0),(0,0,0),q,.1,SPEC)
        self.assertAlmostEqual(v[0],math.sqrt(.5));self.assertAlmostEqual(v[2],math.sqrt(.5))
    def test_world_speed_limits(self):
        for target,expected_z in [((4,4,4),.5),((-4,-4,-4),-.2)]:
            v,y=command(target,(0,0,0),(0,0,0),(0,0,0,1),.02,SPEC)
            self.assertAlmostEqual(math.hypot(*v[:2]),1);self.assertEqual(v[2],expected_z)
    def test_zero_error_hold_and_invalid_orientation(self):
        v,y=command((0,0,1),(0,0,1),(0,0,1),(0,0,0,1),.02,SPEC)
        self.assertEqual(v,[0,0,0]);self.assertEqual(y,0)
        with self.assertRaises(ValueError):command((0,0,0),(0,0,0),(0,0,0),(0,0,0,0),.02,SPEC)
