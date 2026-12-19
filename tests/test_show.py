import math
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playback import Font,Playback,from_config
from trajectory import Show,load_spec,monitor,overlaps
ROOT=Path(__file__).resolve().parents[1]

class PlaybackTests(unittest.TestCase):
 def make(self,n=3,**kw):return Playback(Font.load(ROOT/'font.yaml'),recent_count=n,**kw)
 def test_explicit_font_and_skip(self):
  p=self.make();self.assertIn('j',p.font.patterns);self.assertIn('p',p.font.patterns)
  p.enqueue('A🙂B');p.start();self.assertEqual(p.current.text,'AB')
  p.advance(.5);self.assertEqual(p.index,1)
  p.advance(.5);self.assertEqual(p.index,0) # No time spent on unsupported symbol
  with self.assertRaises(ValueError):p.enqueue('🙂')
 def test_recent_chronological_loop(self):
  p=self.make(3)
  for ch in 'ABCD':p.enqueue(ch)
  p.start();p.advance(2.)
  self.assertEqual([e['text'] for e in p.drain_events()],list('BCDBC'))
 def test_new_next_not_interrupt(self):
  p=self.make();p.enqueue('AA');p.enqueue('B');p.start();p.advance(.25);p.enqueue('C')
  self.assertEqual(p.current.text,'AA');p.advance(.75)
  self.assertEqual(p.current.text,'C');p.advance(.5)
  self.assertEqual(p.current.text,'AA') # Newest message complete -> oldest retained
 def test_burst_order_and_eviction(self):
  p=self.make(2);p.enqueue('A');p.start()
  for ch in 'BCD':p.enqueue(ch)
  p.advance(2.)
  self.assertEqual([e['text'] for e in p.drain_events()],list('ABCDC'))
  self.assertEqual([m.text for m in p.history],list('CD'))
 def test_word_gap_and_pause(self):
  p=self.make(word_gap_ms=1000);p.enqueue('A B');p.start();p.advance(.5)
  self.assertFalse(any(p.pattern));p.paused=True;p.advance(10);p.paused=False
  p.advance(.99);self.assertFalse(any(p.pattern));p.advance(.01);self.assertEqual(p.index,2)
 def test_zero_gap_no_hang(self):
  p=self.make(word_gap_ms=0);p.enqueue(' A ');p.start();p.advance(1.)
  self.assertEqual(len(p.drain_events()),3)
 def test_empty_start_and_receive(self):
  p=self.make();p.start();self.assertFalse(any(p.pattern));p.enqueue('Z');self.assertEqual(p.current.text,'Z')
 def test_schema(self):
  p=from_config(Font.load(ROOT/'font.yaml'),ROOT/'messages.json');self.assertIsNone(p.current)
  with self.assertRaises(ValueError):self.make(0)
  with self.assertRaises(ValueError):self.make(cpm=121)

class FlightTests(unittest.TestCase):
 def make(self):return Show(from_config(Font.load(ROOT/'font.yaml'),ROOT/'messages.json'),load_spec(ROOT/'spec.json'))
 def test_ready_and_complete(self):
  for dt in (.02,.1):
   s=self.make();s.tick(10);self.assertEqual(s.phase,'READY');self.assertTrue(all(p[2]==0 for p in s.xyz));s.start()
   starts={};lands={};seen=[];show_time=0
   for step in range(10000):
    before=s.xyz[:];phase=s.phase
    if phase=='SHOW':
     show_time+=dt
     if show_time>8:s.land()
    s.tick(dt)
    if s.phase not in seen:seen.append(s.phase)
    self.assertIsNone(monitor(s.xyz,s.xyz,s.spec));self.assertEqual(overlaps(s.xyz,s.spec['envelope_radii_m']),[])
    for i,(a,b) in enumerate(zip(before,s.xyz)):
     self.assertLessEqual(math.hypot(b[0]-a[0],b[1]-a[1])/dt,1.000001)
     self.assertLessEqual((b[2]-a[2])/dt,.500001);self.assertLessEqual((a[2]-b[2])/dt,.200001)
     if b[2]>a[2]:starts.setdefault(i//3,step*dt)
     if phase=='LANDING' and b[2]<a[2]:lands.setdefault(i//3,step*dt)
    if s.phase=='DONE':break
   self.assertEqual(seen,['TAKEOFF','SHOW','RETURN','LANDING','DONE'])
   self.assertEqual(list(starts),[2,1,0]);self.assertEqual(list(lands),[0,1,2])
   self.assertTrue(all(abs(p[2]-.09)<1e-8 for p in s.xyz))
 def test_pause_and_abort(self):
  s=self.make();s.start()
  for _ in range(150):s.tick(.1)
  before=s.xyz[:];s.paused=True;s.tick(2);self.assertEqual(s.xyz,before)
  s.abort();self.assertFalse(s.paused)
  for _ in range(200):s.tick(.1)
  self.assertEqual(s.phase,'DONE');self.assertEqual([p[:2] for p in before],[p[:2] for p in s.xyz]);self.assertFalse(any(s.lights))
 def test_landing_during_takeoff(self):
  s=self.make();s.start();s.tick(.1);s.land()
  for _ in range(1000):s.tick(.1)
  self.assertEqual(s.phase,'DONE')
 def test_all_collision_pairs(self):
  s=self.make();p=s.xyz[:];p[1]=p[0];p[2]=p[0]
  self.assertEqual(overlaps(p,s.spec['envelope_radii_m']),[(1,2),(1,3),(2,3)])
 def test_bad_monitor(self):
  s=self.make();p=s.xyz[:];p[0]=(float('nan'),0,0)
  self.assertEqual(monitor(p,s.xyz,s.spec),'invalid position feedback')
if __name__=='__main__':unittest.main()
