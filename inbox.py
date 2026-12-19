"""Durable local inbox shared by HTTP server and controller. No flight commands."""
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time

COLORS={'red':(1.,0.,0.),'orange':(1.,.35,0.),'yellow':(1.,1.,0.),'green':(0.,1.,0.),'indigo':(.29,0.,.51),'violet':(.65,.2,1.)}
DEFAULT_COLOR=(0.,.95,1.)

def default_path():
    return Path(os.environ.get('DRONE_INBOX',str(Path(__file__).parent/'data/inbox.sqlite3')))

class Inbox:
    def __init__(self,path=None):
        self.path=Path(path or default_path());self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,color TEXT UNIQUE,expires REAL,last_send REAL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,token TEXT,text TEXT,color TEXT,status TEXT DEFAULT 'queued',detail TEXT DEFAULT '',created REAL);
            CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT,updated REAL);''')
            for table in ('sessions','messages'):
                columns={r[1] for r in db.execute('PRAGMA table_info('+table+')')}
                if 'name' not in columns:db.execute("ALTER TABLE "+table+" ADD COLUMN name TEXT DEFAULT 'Guest'")
    def connect(self):
        db=sqlite3.connect(self.path,timeout=.1);db.row_factory=sqlite3.Row;return db
    def join(self,token='',name=None,color=None):
        if name is not None and (not isinstance(name,str) or not 1<=len(name.strip())<=32):
            raise ValueError('Name must be 1–32 characters.')
        if color is not None and color not in COLORS:raise ValueError('Choose one of the six colors.')
        now=time.time()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE');db.execute('DELETE FROM sessions WHERE expires<?',(now,))
            row=db.execute('SELECT * FROM sessions WHERE token=?',(token,)).fetchone()
            used={r[0] for r in db.execute('SELECT color FROM sessions WHERE token<>?',(token,))}
            chosen=color or (row['color'] if row else next((c for c in COLORS if c not in used),None))
            if not chosen:raise ValueError('All six color slots are occupied. Try again later.')
            if chosen in used:raise ValueError('That color is occupied. Choose another.')
            name=name.strip() if name is not None else (row['name'] if row else 'Guest')
            if row:
                db.execute('UPDATE sessions SET expires=?,name=?,color=? WHERE token=?',(now+120,name,chosen,token))
            else:
                token=secrets.token_urlsafe(24)
                db.execute('INSERT INTO sessions(token,color,expires,name) VALUES(?,?,?,?)',(token,chosen,now+120,name))
            return {'token':token,'name':name,'color':chosen,'expires':now+120}
    def submit(self,token,text,font):
        if not isinstance(text,str) or not 1<=len(text)<=280:raise ValueError('Use 1–280 characters.')
        normalized=font.normalize(text).strip()
        if not normalized:raise ValueError('No supported visible characters.')
        now=time.time()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            user=db.execute('SELECT * FROM sessions WHERE token=? AND expires>?',(token,now)).fetchone()
            if not user:raise ValueError('Session expired. Join again.')
            if now-user['last_send']<2:raise ValueError('Wait two seconds between messages.')
            if db.execute("SELECT count(*) FROM messages WHERE status='queued'").fetchone()[0]>=100:raise ValueError('Queue full; try later.')
            mid=db.execute('INSERT INTO messages(token,text,color,created,name) VALUES(?,?,?,?,?)',(token,normalized,user['color'],now,user['name'])).lastrowid
            db.execute('UPDATE sessions SET last_send=?,expires=? WHERE token=?',(now,now+120,token))
            return {'id':mid,'text':normalized,'color':user['color'],'status':'queued','filtered':normalized!=text.strip()}
    def status(self,token=''):
        with self.connect() as db:
            rows=db.execute('SELECT id,text,color,name,status,detail,created FROM messages ORDER BY id DESC LIMIT 100').fetchall()
            state=db.execute("SELECT value,updated FROM state WHERE key='controller'").fetchone()
            telemetry=db.execute("SELECT value FROM state WHERE key='telemetry'").fetchone()
            online=bool(state and time.time()-state['updated']<5)
            return {'messages':[dict(r) for r in rows], 'controller':state['value'] if online else 'offline',
                    'telemetry':json.loads(telemetry['value']) if telemetry and online else {},
                    'colors':list(COLORS),'occupied':[r[0] for r in db.execute('SELECT color FROM sessions WHERE expires>? AND token<>?',(time.time(),token))]}
    def leave(self,token):
        with self.connect() as db:db.execute('DELETE FROM sessions WHERE token=?',(token,))
    def pump(self,show):
        # One controller owns this inbox. Accepted messages stay in its playback memory.
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO state VALUES(?,?,?)',('controller',show.phase,time.time()))
            current=show.player.current
            telemetry={'current':{'text':current.text,'name':current.user,'color':current.color} if current and show.phase=='SHOW' else None,
                       'settings':show.spec, 'rotation':show.rotation_enabled,
                       'next':[{'text':m.text,'name':m.user,'color':m.color} for m in list(show.player.pending)[:10]]}
            db.execute('INSERT OR REPLACE INTO state VALUES(?,?,?)',('telemetry',json.dumps(telemetry),time.time()))
            if show.phase not in ('READY','TAKEOFF','SHOW'):return
            for row in db.execute("SELECT * FROM messages WHERE status='queued' ORDER BY id LIMIT 10").fetchall():
                try:
                    mid=show.player.enqueue(row['text'],row['color'],row['name'],row['id'])
                    db.execute("UPDATE messages SET status='accepted',detail=? WHERE id=?",(f'Playback id {mid}',row['id']))
                except ValueError as e:
                    db.execute("UPDATE messages SET status='rejected',detail=? WHERE id=?",(str(e),row['id']))
    def started(self,source_id):
        if source_id:
            with self.connect() as db:
                db.execute("UPDATE messages SET status='played' WHERE status='displaying'")
                db.execute("UPDATE messages SET status='displaying',detail='Message started; retained messages may repeat' WHERE id=?",(source_id,))
