#!/usr/bin/env python3
"""Phone messaging HTTP API. Run on a trusted local network, not the public internet."""
import argparse
import os
import secrets
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit
from inbox import Inbox
from playback import Font
ROOT=Path(__file__).parent

def handler(inbox,font):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(5)
        def reply(self,code,data):
            body=json.dumps(data).encode();self.send_response(code)
            self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def token(self):return self.headers.get('Authorization','').removeprefix('Bearer ')
        def authorized(self):
            secret=os.environ.get('LAB_API_TOKEN','')
            return not secret or secrets.compare_digest(self.headers.get('X-Lab-Token',''),secret)
        def do_GET(self):
            if self.path.startswith('/api/') and not self.authorized():return self.reply(401,{'error':'Unauthorized'})
            if self.path=='/api/status':return self.reply(200,inbox.status(self.token()))
            if self.path!='/':return self.reply(404,{'error':'Not found'})
            body=(ROOT/'web/index.html').read_bytes();self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def do_POST(self):
            if not self.authorized():return self.reply(401,{'error':'Unauthorized'})
            try:
                origin=self.headers.get('Origin')
                if origin and urlsplit(origin).netloc!=self.headers.get('Host'):return self.reply(403,{'error':'Cross-origin requests rejected'})
                if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'error':'Use application/json'})
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=4096:return self.reply(413,{'error':'Invalid request size'})
                data=json.loads(self.rfile.read(size))
                if not isinstance(data,dict):raise ValueError('Expected an object')
                if self.path=='/api/join':return self.reply(200,inbox.join(self.token(),data.get('name'),data.get('color')))
                if self.path=='/api/messages':return self.reply(202,inbox.submit(self.token(),data.get('text'),font))
                if self.path=='/api/leave':inbox.leave(self.token());return self.reply(200,{'left':True})
                self.reply(404,{'error':'Not found'})
            except (ValueError,UnicodeError) as e:self.reply(400,{'error':str(e)})
            except sqlite3.OperationalError:self.reply(503,{'error':'Inbox busy. Retry shortly.'})
        def log_message(self,*args):pass # Do not log session tokens or personal messages.
    return Handler

def main():
    p=argparse.ArgumentParser();p.add_argument('--host',default='0.0.0.0');p.add_argument('--port',type=int,default=8080);p.add_argument('--db',type=Path);args=p.parse_args()
    server=ThreadingHTTPServer((args.host,args.port),handler(Inbox(args.db),Font.load(ROOT/'font.yaml')))
    print(f'Phone page: http://<ground-computer-LAN-IP>:{args.port} (same Wi-Fi). Ctrl+C stops web server.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
