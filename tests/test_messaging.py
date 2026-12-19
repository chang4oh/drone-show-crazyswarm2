import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inbox import Inbox,COLORS
from playback import Font,Playback
from trajectory import Show
from web_server import handler
ROOT=Path(__file__).resolve().parents[1]
class MessagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.box=Inbox(Path(self.tmp.name)/'inbox.sqlite3');self.font=Font.load(ROOT/'font.yaml')
    def test_slots_release_expiry_and_identity(self):
        users=[self.box.join() for _ in range(6)]
        self.assertEqual(len({u['color'] for u in users}),6)
        with self.assertRaises(ValueError):self.box.join()
        self.assertEqual(self.box.join(users[0]['token'])['color'],users[0]['color'])
        self.box.leave(users[0]['token']);self.assertEqual(self.box.join()['color'],'red')
        with self.box.connect() as db:db.execute('UPDATE sessions SET expires=0 WHERE token=?',(users[1]['token'],))
        self.assertEqual(self.box.join()['color'],'orange')
    def test_validation_rate_limit_and_queue_limit(self):
        u=self.box.join()
        for text in ('',' '*4,'🚀', 'A'*281):
            with self.assertRaises(ValueError):self.box.submit(u['token'],text,self.font)
        m=self.box.submit(u['token'],'A🚀',self.font);self.assertEqual(m['text'],'A');self.assertTrue(m['filtered'])
        with self.assertRaises(ValueError):self.box.submit(u['token'],'B',self.font)
        with self.assertRaises(ValueError):self.box.submit('invalid','B',self.font)
    def test_http_to_playback_color_and_boundary(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.box,self.font))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        base=f'http://127.0.0.1:{server.server_port}'
        def post(path,data,token=''):
            request=Request(base+'/api/'+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
            with urlopen(request) as response:return json.load(response)
        users=[post('join',{}) for _ in range(6)]
        player=Playback(self.font);player.enqueue('OLD');player.start()
        show=Show(player,json.loads((ROOT/'spec.json').read_text()));show.phase='SHOW'
        for u in users:post('messages',{'text':'A'},u['token'])
        self.box.pump(show)
        self.assertEqual(player.current.text,'OLD')
        player.advance(1.5)
        self.assertEqual(player.current.color,'red');self.assertEqual(show.light_color,COLORS['red'])
        for color in list(COLORS)[1:]:
            player.advance(.5);self.assertEqual(player.current.color,color)
        self.box.started(player.current.source_id)
        self.assertEqual(self.box.status(users[-1]['token'])['messages'][0]['status'],'displaying')
        # Incoming text is rendered as textContent, never interpreted as HTML.
        self.assertIn('li.textContent', (ROOT/'web/index.html').read_text())
    def test_durable_queued_message(self):
        u=self.box.join();self.box.submit(u['token'],'PERSIST',self.font)
        reopened=Inbox(self.box.path)
        self.assertEqual(reopened.status(u['token'])['messages'][0]['status'],'queued')

class LightColorTests(unittest.TestCase):
    def test_same_glyph_new_color_publishes(self):
        from types import SimpleNamespace as NS
        from gazebo.leds import Lights
        from gazebo.runtime import LedSchedule
        sent=[]
        light=Lights.__new__(Lights);light.schedule=LedSchedule()
        light.kind=lambda:NS(entity=NS(),ambient=NS(),diffuse=NS(),emissive=NS())
        def publish(msg):sent.append(msg);return True
        light.publisher=NS(publish=publish)
        pattern=(True,)+(False,)*8
        light.send(pattern,0,COLORS['red'])
        sent.clear();light.send(pattern,.1,COLORS['violet'])
        self.assertEqual(len(sent),1)
        self.assertEqual(sent[0].entity.name,'cf1::cf1_body::led')
        self.assertEqual((sent[0].emissive.r,sent[0].emissive.g,sent[0].emissive.b),COLORS['violet'])
