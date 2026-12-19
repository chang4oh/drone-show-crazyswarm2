"""Exercise real node callback bodies with fake transport; this is not a ROS integration test."""
import ast
import math
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playback import Font,from_config
from trajectory import Show,load_spec,monitor,overlaps
ROOT=Path(__file__).resolve().parents[1]
source=ast.parse((ROOT/'show.py').read_text())
cls=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=='ShowNode')
cls.bases=[];cls.body=[m for m in cls.body if isinstance(m,ast.FunctionDef) and m.name!='__init__']
module=ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[]))
namespace={'math':math,'monitor':monitor,'overlaps':overlaps,'json':__import__('json')}
exec(compile(module,'show.py','exec'),namespace)

class CallbackTests(unittest.TestCase):
 def make(self):
  n=namespace['ShowNode']();n.spec=load_spec(ROOT/'spec.json');n.show=Show(from_config(Font.load(ROOT/'font.yaml'),ROOT/'messages.json'),n.spec)
  n.names=[f'cf{i+1}' for i in range(9)];n.verified=True;n.started=False;n.last=0.;n.last_phase=None;n.fault=None;n.bad_since=None;n.active_pairs=set()
  n.show_envelopes=False;n.show_targets=True;n.sent=0;n.logs=[];n.clock=1.
  n.actual=n.show.xyz[:];n.snapshot=lambda now:n.actual;n.get_clock=lambda:NS(now=lambda:NS(nanoseconds=int(n.clock*1e9)))
  n.command_publishers=[NS(get_subscription_count=lambda:1) for _ in range(9)]
  n.get_logger=lambda:NS(info=n.logs.append,error=n.logs.append,warning=n.logs.append)
  n.send=lambda:setattr(n,'sent',n.sent+1);n.draw=lambda *a:None
  return n
 def test_zero_initialization_then_ready(self):
  n=self.make();n.actual=[(0.,0.,0.)]*9;n.step();self.assertEqual(n.sent,1);self.assertFalse(n.started)
  n.actual=n.show.xyz[:];n.clock+=.1;n.step();self.assertTrue(n.started);self.assertEqual(n.show.phase,'READY')
 def test_wire_hidden_still_reports_all_pairs(self):
  n=self.make();n.step();n.show.start();n.clock+=.1;n.actual[1]=n.actual[0];n.actual[2]=n.actual[0];n.step()
  self.assertEqual(len([s for s in n.logs if s.startswith('ENVELOPE OVERLAP')]),3)
  self.assertIn(n.show.phase,('ABORT','DONE'))
 def test_start_and_message_console(self):
  n=self.make();n.show.player.enqueue('TEST');n.step();r=NS();n.control(None,r,'start');self.assertTrue(r.success)
  for _ in range(120):n.actual=n.show.xyz[:];n.clock+=.1;n.step()
  self.assertTrue(any(s.startswith('MESSAGE START') for s in n.logs))
 def test_stale_feedback_holds(self):
  n=self.make();n.step();n.show.start();n.actual=None;n.clock+=.1;before=n.show.xyz[:];n.step()
  self.assertEqual(n.show.xyz,before);self.assertEqual(n.show.phase,'ABORT')
if __name__=='__main__':unittest.main()
