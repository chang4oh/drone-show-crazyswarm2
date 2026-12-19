import importlib.util
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from gazebo.runtime import DEFAULTS, Recovery, StopRequest, LedSchedule

class PolicyTests(unittest.TestCase):
    def test_recovery_holds_and_resumes(self):
        r=Recovery(DEFAULTS)
        self.assertEqual(r.update(.26,10,.25),'hold')
        self.assertEqual(r.update(.20,12,.25),'hold')
        self.assertEqual(r.update(.14,13,.25),'run')
        self.assertIsNone(r.since)
    def test_recovery_timeout_and_hard_limit(self):
        r=Recovery(DEFAULTS)
        self.assertEqual(r.update(.3,1,.25),'hold')
        self.assertEqual(r.update(.3,8.9,.25),'hold')
        self.assertEqual(r.update(.3,9,.25),'abort')
        self.assertEqual(Recovery(DEFAULTS).update(.8,1,.25),'abort')
    def test_first_interrupt_is_land_second_exit(self):
        for phase in ('TAKEOFF','SHOW'):
            stop=StopRequest();stop.signal()
            self.assertEqual(stop.action(phase),'land')
            self.assertEqual(stop.action('RETURN'),'wait')
            self.assertEqual(stop.action('LANDING'),'wait')
            self.assertEqual(stop.action('DONE'),'exit')
            stop.signal();self.assertEqual(stop.action('LANDING'),'exit')
    def test_interrupt_during_abort_does_not_restart_show(self):
        stop=StopRequest();stop.signal()
        self.assertEqual(stop.action('ABORT'),'wait')
    def test_led_updates_are_bounded(self):
        p=LedSchedule();off=(False,)*9
        self.assertEqual(len(p.changes(off,0)),9)
        for i in range(1,50):self.assertEqual(p.changes(off,i*.02),[])
        self.assertEqual(p.changes((True,)+off[1:],.99),[(0,True)])
        self.assertEqual(len(p.changes(off,2)),9)

class SupervisorIntegration(unittest.TestCase):
    def test_first_sigint_keeps_world_alive_until_landing_exit(self):
        # Real subprocess groups and signals, fake ROS/Gazebo executables.
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);(t/'gazebo').mkdir();(t/'bin').mkdir()
            sleeper="#!/bin/sh\ntrap 'exit 0' TERM\nwhile :; do sleep 1; done\n"
            for name in ('gz','ros2'):
                f=t/'bin'/name;f.write_text(sleeper);f.chmod(0o755)
            (t/'gazebo_show.py').write_text(
                "import signal,time,pathlib\n"
                "def land(*_):\n"
                " pathlib.Path('landing').write_text('requested')\n"
                " time.sleep(.7)\n"
                " pathlib.Path('landed').write_text('done')\n"
                " raise SystemExit(0)\n"
                "signal.signal(signal.SIGINT,land)\n"
                "print('READY',flush=True)\n"
                "while True: time.sleep(.05)\n")
            code=("import importlib.util,pathlib; "
                  f"s=importlib.util.spec_from_file_location('sup',{str(ROOT/'scripts/supervise_gazebo.py')!r});"
                  "m=importlib.util.module_from_spec(s);s.loader.exec_module(m);"
                  f"m.ROOT=pathlib.Path({str(t)!r});raise SystemExit(m.main())")
            env=os.environ.copy();env['PATH']=str(t/'bin')+':'+env['PATH']
            p=subprocess.Popen([sys.executable,'-u','-c',code],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
            try:
                deadline=time.monotonic()+6
                while time.monotonic()<deadline:
                    files=list((t/'gazebo').glob('run-*/show.log'))
                    if files and 'READY' in files[0].read_text():break
                    time.sleep(.03)
                else:self.fail('mock controller did not become ready')
                p.send_signal(signal.SIGINT)
                deadline=time.monotonic()+3
                while not (t/'landing').exists() and time.monotonic()<deadline:time.sleep(.02)
                self.assertTrue((t/'landing').exists())
                self.assertIsNone(p.poll(),'supervisor exited before normal landing')
                output=p.communicate(timeout=6)[0]
                self.assertTrue((t/'landed').exists(),output)
                self.assertEqual(p.returncode,0,output)
            finally:
                if p.poll() is None:p.terminate();p.wait(timeout=6)

if __name__=='__main__':unittest.main()

class GazeboCallbackTests(unittest.TestCase):
    def make_node(self):
        import ast
        from test_adapter_logic import CallbackTests, namespace
        tree=ast.parse((ROOT/'gazebo_show.py').read_text())
        cls=next(x for x in tree.body if isinstance(x,ast.ClassDef))
        cls.body=[m for m in cls.body if isinstance(m,ast.FunctionDef) and m.name not in ('__init__','setup_transport')]
        module=ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[]))
        from trajectory import overlaps,monitor
        ns=dict(ShowNode=namespace['ShowNode'],math=math,time=time,overlaps=overlaps,monitor=monitor)
        exec(compile(module,'gazebo_show.py','exec'),ns)
        n=CallbackTests().make();n.__class__=ns['GazeboShow']
        n.config=DEFAULTS.copy();n.recovery=Recovery(n.config)
        n.recovering=n.halted=n.force_zero=n.stop_at_done=False
        n.rotation_elapsed=0.;n.clock_check_at=float('inf');n.diagnostic_at=0.;n.diag_wall=None
        n.started=True;n.last=n.clock;n.poses={}
        return n
    def test_done_clock_reset_exits_without_traceback(self):
        n=self.make_node();n.show.phase='DONE';n.clock_reset(0)
        self.assertTrue(n.stop_at_done);self.assertFalse(n.halted)
    def test_active_clock_reset_halts_without_advancing(self):
        n=self.make_node();n.show.phase='SHOW';before=n.show.xyz[:];n.clock_reset(0)
        self.assertTrue(n.halted);self.assertTrue(n.force_zero);self.assertEqual(n.show.xyz,before)
    def test_tracking_lag_holds_reference_then_recovers(self):
        n=self.make_node();n.show.xyz=n.show.home[:];n.show.phase='SHOW';n.show.player.start()
        n.actual=[(x,y,z-.27) for x,y,z in n.show.home];n.clock+=.02
        before=n.show.xyz[:];n.step()
        self.assertTrue(n.recovering);self.assertEqual(n.show.xyz,before);self.assertEqual(n.show.phase,'SHOW')
        n.actual=n.show.xyz[:];n.clock+=.02;n.step()
        self.assertFalse(n.recovering);self.assertEqual(n.show.phase,'SHOW')
    def test_missing_feedback_recovers_before_timeout(self):
        n=self.make_node();n.show.phase='SHOW';n.show.xyz=n.show.home[:]
        n.actual=None;n.clock+=.02;n.step()
        self.assertEqual(n.show.phase,'SHOW');self.assertTrue(n.force_zero)
        n.actual=n.show.xyz[:];n.clock+=.02;n.step()
        self.assertFalse(n.force_zero);self.assertEqual(n.show.phase,'SHOW')
