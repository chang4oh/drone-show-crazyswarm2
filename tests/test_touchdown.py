import math
import unittest
from gazebo.touchdown import Touchdown
from trajectory import Show, load_spec
from pathlib import Path

class Player:
    def stop(self): pass

class LandingTests(unittest.TestCase):
    def setUp(self):
        self.t=Touchdown([.092,.092,.0365],[0,0,-.01825])
    def sample(self,z,t,eligible=True,q=(0,0,0,1)):
        return self.t.update(0,(0,0,z),q,t,eligible)
    def test_hover_is_not_ground(self):
        for k in range(100):self.sample(.09,k*.02)
        self.assertFalse(self.t.grounded[0])
    def test_floor_dwell_and_latch(self):
        self.assertFalse(self.sample(.0365,0))
        for k in range(1,50):self.assertFalse(self.sample(.0365,k*.02))
        for k in range(50,60):self.sample(.0365,k*.02)
        self.assertTrue(self.t.grounded[0])
        self.assertTrue(self.sample(.4,2,False))
    def test_duplicate_and_stale_samples(self):
        for _ in range(100):self.sample(.0365,0)
        self.assertFalse(self.t.grounded[0])
        for k in range(1,30):self.sample(.0365,k*.02)
        self.assertFalse(self.sample(.0365,2))
        self.assertFalse(self.sample(.0365,2.02))
    def test_motion_tilt_and_ineligible_rejected(self):
        for k in range(100):self.sample(.0365,k*.02,False)
        self.assertFalse(self.t.grounded[0])
        q=(math.sin(math.pi/8),0,0,math.cos(math.pi/8))
        for k in range(100,200):self.sample(.0365,k*.02,q=q)
        self.assertFalse(self.t.grounded[0])
        for k in range(200,300):self.sample(.0365+(k%2)*.001,k*.02)
        self.assertFalse(self.t.grounded[0])
    def test_rows_wait_for_feedback_and_final_speed(self):
        spec=load_spec(Path(__file__).resolve().parents[1]/'spec.json')
        s=Show(Player(),spec);s.phase='LANDING';s.xyz=s.home[:]
        s.landing_height=.0345;s.final_descent_m_s=.05
        landed=[False]*9;s.landing_gate=lambda i:landed[i]
        for _ in range(1000):s.tick(.02)
        self.assertEqual(s.row,0);self.assertEqual(s.phase,'LANDING')
        self.assertEqual(s.xyz[3],s.home[3])
        landed[:3]=[True]*3;s.tick(.02)
        self.assertEqual(s.row,1)
        for _ in range(2000):s.tick(.02)
        self.assertEqual(s.row,1)
        landed[3:6]=[True]*3;s.tick(.02)
        for _ in range(3000):s.tick(.02)
        self.assertEqual(s.phase,'LANDING')
        landed[6:]=[True]*3;s.tick(.02)
        self.assertEqual(s.phase,'DONE')
        self.assertAlmostEqual(s.descend(.09,.1),.085)
        self.assertAlmostEqual(s.descend(.11,.1),.0975)
    def test_abort_also_requires_ground_feedback(self):
        s=Show(Player(),load_spec(Path(__file__).resolve().parents[1]/'spec.json'))
        s.xyz=s.home[:];s.landing_height=.0345;s.landing_gate=lambda i:False;s.abort()
        for _ in range(5000):s.tick(.02)
        self.assertEqual(s.phase,'ABORT')

if __name__=='__main__':unittest.main()

class MotorDisableTests(unittest.TestCase):
    def test_grounded_drone_is_disabled_and_not_rearmed(self):
        # Execute the real send method with fake ROS publishers.
        import ast
        from types import SimpleNamespace as NS
        from gazebo.position_control import command
        import time
        root=Path(__file__).resolve().parents[1]
        tree=ast.parse((root/'gazebo_show.py').read_text())
        cls=next(x for x in tree.body if isinstance(x,ast.ClassDef))
        fn=next(x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=='send')
        def twist(): return NS(linear=NS(x=0.,y=0.,z=0.),angular=NS(z=0.))
        ns=dict(math=math,time=time,Bool=NS,Twist=twist,command=command)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'send-test','exec'),ns)
        enables=[[] for _ in range(9)];commands=[[] for _ in range(9)]
        target=[(0.,0.,.0345)]*9
        n=NS(get_clock=lambda:NS(now=lambda:NS(nanoseconds=2_000_000_000)),sent_at=None,
             snapshot=lambda now:[(0.,0.,.0365)]*9,started=True,show=NS(xyz=target,phase='LANDING',lights=(False,)*9,light_color=(0,0,0)),
             command_publishers=[NS(publish=x.append) for x in commands],enables=[NS(publish=x.append) for x in enables],
             touchdown=NS(grounded=[True]*9),armed=[True]*9,enable_sent=[True]*9,enable_at=0.,
             previous=target,force_zero=False,spec=load_spec(root/'spec.json'),halted=False,
             lights=NS(send=lambda *a:None))
        ns['send'](n);ns['send'](n)
        self.assertEqual(n.armed,[False]*9)
        self.assertTrue(all(events and events[0].data is False for events in enables))
        self.assertTrue(all(all(m.linear.z==0 for m in events) for events in commands))
