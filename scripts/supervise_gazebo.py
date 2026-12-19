#!/usr/bin/env python3
"""Own child sessions; first Ctrl+C reaches only the controller, not physics."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time

ROOT=Path(__file__).resolve().parents[1]

def main():
    logs=Path(tempfile.mkdtemp(prefix='run-',dir=ROOT/'gazebo'))
    print('Run logs: '+str(logs),flush=True)
    children={};handles=[];stopping=False;force=False
    def interrupt(*_):
        nonlocal stopping,force
        if stopping:
            force=True
            print('Second Ctrl+C: closing simulation immediately.',flush=True)
        else:
            stopping=True
            process=children.get('show')
            if process and process.poll() is None:
                process.send_signal(signal.SIGINT)
                print('Ctrl+C sent to controller: land normally; physics and bridge remain running.',flush=True)
            else:force=True
    signal.signal(signal.SIGINT,interrupt)
    def terminate(*_):
        nonlocal force
        force=True
    signal.signal(signal.SIGTERM,terminate)
    signal.signal(signal.SIGHUP,terminate)
    def start(label,args):
        handle=(logs/(label+'.log')).open('w');handles.append(handle)
        child=subprocess.Popen(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                               text=True,bufsize=1,start_new_session=True)
        children[label]=child
        def copy_output():
            for line in child.stdout:
                handle.write(line);handle.flush()
                if label=='show':print(line,end='',flush=True)
        worker=threading.Thread(target=copy_output,daemon=True);worker.start()
        return child,worker
    workers=[]
    try:
        if (ROOT/'web_server.py').is_file():
            child,worker=start('web',[sys.executable,'-u','web_server.py','--port',os.environ.get('SHOW_WEB_PORT','8080')]);workers.append(worker)
            print('Phone messages: http://<this-computer-LAN-IP>:'+os.environ.get('SHOW_WEB_PORT','8080'),flush=True)
        for label,args in (
            ('gazebo',['gz','sim','-r','--gui-config',str(ROOT/'gazebo/gui.config'),'--render-engine',os.environ.get('SHOW_RENDER_ENGINE','ogre2'),str(ROOT/'gazebo/generated/show.sdf')]),
            ('bridge',['ros2','run','ros_gz_bridge','parameter_bridge','--ros-args','-p','config_file:='+str(ROOT/'gazebo/generated/bridge.yaml')]),
            ('show',[sys.executable,'-u','gazebo_show.py','--duration',os.environ.get('SHOW_DURATION','0')])):
            child,worker=start(label,args);workers.append(worker)
        print('Wait for READY. In another terminal, source scripts/gazebo_env.sh, then python3 control.py start.',flush=True)
        print('First Ctrl+C = land; second = force close. Default playback loops until you land.',flush=True)
        while not force:
            for label,child in children.items():
                code=child.poll()
                if code is not None:
                    print(f'{label} exited ({code}). Logs: {logs}',flush=True)
                    return code if code else (0 if label=='show' else 1)
            time.sleep(.1)
        return 130
    finally:
        # End only the process groups started by this launcher.
        for child in children.values():
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        deadline=time.monotonic()+3
        for child in children.values():
            try:child.wait(timeout=max(.01,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait()
        for worker in workers:worker.join(timeout=1)
        for handle in handles:handle.close()

if __name__=='__main__':raise SystemExit(main())
