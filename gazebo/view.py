#!/usr/bin/env python3
"""Camera presets: 1 audience, 2 overhead, 3 angled. Requires CameraTracking GUI plugin."""
import argparse,math,subprocess

def request(view):
    x,y,z,pitch,yaw={1:(0,-4.5,1.7,.10,math.pi/2),2:(0,-.25,5,math.pi/2,0),3:(3,-4,3,.37,2.2)}[view]
    # Quaternion from roll=0, pitch, yaw. Gazebo camera forward axis is +X.
    q=(-math.sin(pitch/2)*math.sin(yaw/2),math.sin(pitch/2)*math.cos(yaw/2),math.cos(pitch/2)*math.sin(yaw/2),math.cos(pitch/2)*math.cos(yaw/2))
    return 'pose: {position: {x:%s,y:%s,z:%s}, orientation: {x:%s,y:%s,z:%s,w:%s}}' % (x,y,z,*q)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('view',type=int,choices=(1,2,3));a=p.parse_args()
    r=subprocess.run(['gz','service','-s','/gui/move_to/pose','--reqtype','gz.msgs.GUICamera','--reptype','gz.msgs.Boolean','--timeout','3000','--req',request(a.view)],capture_output=True,text=True)
    print(r.stdout + r.stderr)
    if r.returncode or 'true' not in r.stdout.lower():raise SystemExit('Camera service did not acknowledge. Restart with ./showctl sim cpu to load the bundled GUI. For Docker use: docker exec -it drone-show ./showctl view '+str(a.view))
