#!/usr/bin/env python3
"""Crazyswarm2 ideal-simulation show. No radio/hardware mode."""
import argparse
import json
from pathlib import Path
import time
import math
import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, DurabilityPolicy
from rcl_interfaces.srv import GetParameters
from crazyflie_interfaces.msg import FullState
from visualization_msgs.msg import MarkerArray
from tf2_msgs.msg import TFMessage
from std_msgs.msg import String
from std_srvs.srv import Trigger, SetBool
from playback import Font, from_config
from inbox import Inbox
from trajectory import Show, monitor, overlaps, load_spec
from visuals import scene
from functools import partial
from ament_index_python.packages import get_package_share_directory

class ShowNode(Node):
    def __init__(self, args):
        super().__init__('drone_show',parameter_overrides=[Parameter('use_sim_time',value=True)])
        player=from_config(Font.load(args.font),args.messages)
        self.spec=load_spec(args.spec)
        self.show=Show(player,self.spec)
        self.inbox=Inbox();self.inbox_at=0.
        mesh=Path(get_package_share_directory('crazyflie_description'))/'urdf/cf2_assembly_with_props.dae'
        if not mesh.is_file():raise RuntimeError('Installed Crazyflie mesh missing: '+str(mesh))
        self.orientations={};self.active_pairs=set()
        self.show_envelopes=self.spec['show_envelopes'];self.show_targets=self.spec['show_targets']
        self.names=[f'cf{i}' for i in range(1,10)]
        self.poses={};self.started=False;self.last=None;self.start_wait=time.monotonic();self.last_phase=None;self.fault=None;self.bad_since=None
        self.setup_transport()
        self.tfsub=self.create_subscription(TFMessage,'/tf',self.on_tf,50)
        self.markers=self.create_publisher(MarkerArray,'/drone_show/markers',QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.enqueue_sub=self.create_subscription(String,'/drone_show/enqueue',self.enqueue,10)
        self.control_services=[self.create_service(Trigger,'/drone_show/'+cmd,partial(self.control,command=cmd)) for cmd in ('start','land','abort','status')]
        self.toggle_services=[self.create_service(SetBool,'/drone_show/'+cmd,partial(self.toggle,command=cmd)) for cmd in ('pause','envelopes','targets','rotation')]
        self.check=self.create_client(GetParameters,'/crazyflie_server/get_parameters');self.check_future=None;self.verified=False
        self.timer=self.create_timer(.02,self.step)
        self.get_logger().info('SPEC '+json.dumps(self.spec,sort_keys=True))
        self.get_logger().info('Controls: python3 control.py start | pause | resume | land | abort | status | envelopes on/off | targets on/off | rotation on/off')
        self.get_logger().info('Waiting for simulation backend, /clock and nine drone poses...')
    def record_message_start(self,event):
        if not hasattr(self,'inbox'):return
        try:self.inbox.started(event.get('source_id'))
        except Exception as error:self.get_logger().warning('Message receipt unavailable: '+str(error))

    def poll_inbox(self):
        if not hasattr(self,'inbox'):return
        now=time.monotonic()
        if now-self.inbox_at<.25:return
        self.inbox_at=now
        try:self.inbox.pump(self.show)
        except Exception as error:self.get_logger().warning('Inbox unavailable: '+str(error))
    def setup_transport(self):
        self.command_publishers=[self.create_publisher(FullState,n+'/cmd_full_state',1) for n in self.names]
    def on_tf(self,msg):
        for t in msg.transforms:
            if t.child_frame_id not in self.names or t.header.frame_id.lstrip('/')!='world':continue
            stamp=t.header.stamp.sec+t.header.stamp.nanosec*1e-9
            old=self.poses.get(t.child_frame_id)
            if old and stamp<=old[1]:continue
            p=t.transform.translation
            self.poses[t.child_frame_id]=((p.x,p.y,p.z),stamp)
            q=t.transform.rotation
            self.orientations[t.child_frame_id]=(q.x,q.y,q.z,q.w)
    def enqueue(self,msg):
        if self.show.phase not in ('READY','TAKEOFF','SHOW'):
            self.get_logger().warning('MESSAGE REJECTED: show is landing or stopped');return
        try:
            mid=self.show.player.enqueue(msg.data)
            self.get_logger().info(f'MESSAGE RECEIVED id={mid}; plays after current message (or on show start)')
        except Exception as e:self.get_logger().error('MESSAGE REJECTED: '+str(e))
    def control(self,request,response,command):
        try:
            if command=='status':
                response.message=json.dumps({'phase':self.show.phase,'initialized':self.started,'paused':self.show.paused,'rotation_enabled':self.show.rotation_enabled,'reason':self.show.reason,'recent_messages':[m.text for m in self.show.player.history]})
            else:
                if not self.started:raise ValueError('Wait for initialized READY')
                if command=='start':self.show.start()
                elif command=='land':self.show.land()
                elif command=='abort':self.show.abort()
                response.message=command+' accepted'
                self.get_logger().info('CONTROL '+response.message)
            response.success=True
        except ValueError as e:response.success=False;response.message=str(e)
        return response
    def toggle(self,request,response,command):
        if command=='pause':
            if self.show.phase not in ('TAKEOFF','SHOW','RETURN','LANDING'):
                response.success=False;response.message='Pause requires active normal flight';return response
            self.show.paused=request.data
        elif command=='rotation':
            self.show.rotation_enabled=request.data
            # Restart the Gazebo acceleration ramp when rotation resumes.
            if hasattr(self,'rotation_elapsed'):self.rotation_elapsed=0.
        elif command=='envelopes':self.show_envelopes=request.data
        else:self.show_targets=request.data
        response.success=True;response.message=f'{command}={request.data}'
        self.get_logger().info('CONTROL '+response.message)
        return response
    def snapshot(self,now):
        if any(n not in self.poses or not 0<=now-self.poses[n][1]<=self.spec['pose_timeout_s'] for n in self.names):return None
        return [self.poses[n][0] for n in self.names]
    def send(self):
        stamp=self.get_clock().now().to_msg()
        for pub,(x,y,z) in zip(self.command_publishers,self.show.xyz):
            m=FullState();m.header.frame_id='world';m.header.stamp=stamp
            m.pose.position.x=float(x);m.pose.position.y=float(y);m.pose.position.z=float(z);m.pose.orientation.w=1.
            # Ideal backend follows position exactly; zero derivatives deliberately restrict this script to that backend.
            pub.publish(m)
    def step(self):
        self.poll_inbox()
        now=self.get_clock().now().nanoseconds*1e-9
        if not self.verified:
            if self.check_future is None and self.check.service_is_ready():
                req=GetParameters.Request();req.names=['sim.backend'];self.check_future=self.check.call_async(req)
            if self.check_future and self.check_future.done():
                result=self.check_future.result()
                if not result or not result.values or result.values[0].string_value!='none':
                    raise RuntimeError('Use the supplied simulation.launch.py: this script requires sim.backend=none')
                self.verified=True
            return
        actual=self.snapshot(now)
        if not self.started:
            if actual is None or any(p.get_subscription_count()==0 for p in self.command_publishers):return
            if not all(math.isfinite(v) for p in actual for v in p):raise RuntimeError('Nonfinite initial feedback')
            if any(math.dist(p,q)>.08 for p,q in zip(actual,self.show.xyz)):
                self.send();return  # Ideal simulation only: initialize ground setpoints, then verify TF.
            self.started=True;self.last=now;self.send();self.draw(now,actual)
            self.get_logger().info('READY: ground grid verified. Gold dots mark initial display. Run python3 control.py start');return
        dt=now-self.last
        if dt==0:return
        self.last=now
        if dt<0:
            if self.show.phase in ('READY','DONE'):
                self.get_logger().warning('Simulation clock reset while idle; restart controller for a new run')
                self.timer.cancel();return
            raise RuntimeError('Simulation clock reset during flight; restart controller')
        if dt>.5:self.show.abort('simulation time jumped')
        if actual is None:
            self.show.abort('stale position feedback');self.send();self.draw(now,actual)
            if self.fault!='stale':self.get_logger().error('Feedback missing: motion progression paused; waiting for fresh feedback');self.fault='stale'
            return
        self.fault=None
        pairs=set(overlaps(actual,self.spec['envelope_radii_m'])) if all(math.isfinite(v) for p in actual for v in p) else set()
        for a,b in sorted(pairs-self.active_pairs):
            self.get_logger().error(f'ENVELOPE OVERLAP cf{a} <-> cf{b}; abort requested (not a physical contact measurement)')
        for a,b in sorted(self.active_pairs-pairs):self.get_logger().info(f'ENVELOPE CLEAR cf{a} <-> cf{b}')
        self.active_pairs=pairs
        if pairs:self.show.abort('envelope overlap '+', '.join(f'cf{a}/cf{b}' for a,b in sorted(pairs)))
        problem=monitor(actual,self.show.xyz,self.spec)
        if problem:
            if self.bad_since is None:self.bad_since=now
            if now-self.bad_since>=self.spec['tracking_grace_s']:
                if self.show.phase not in ('ABORT','DONE'):self.get_logger().error('MONITOR '+problem+'; abort requested')
                self.show.abort(problem)
        else:self.bad_since=None
        self.show.tick(min(dt,.1));self.send();self.draw(now,actual)
        for event in self.show.player.drain_events():
            self.record_message_start(event)
            self.get_logger().info(f'MESSAGE START id={event["id"]} text={event["text"]!r} color={event.get('color','cyan')}')
        if self.show.phase!=self.last_phase:
            self.last_phase=self.show.phase;self.get_logger().info(self.show.phase+(' | '+self.show.reason if self.show.reason else ''))
            if self.show.phase=='DONE':self.get_logger().info(f'Stopped at {self.spec["stop_height_m"]:.3f} m. Ctrl+C exits. Restart server before another show.')
    def draw(self,now,actual):
        if not self.markers.get_subscription_count():return
        valid=actual if actual and all(math.isfinite(v) for p in actual for v in p) else None
        self.markers.publish(scene(self,valid))

def main():
    here=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser();parser.add_argument('--messages',type=Path,default=here/'messages.json');parser.add_argument('--font',type=Path,default=here/'font.yaml');parser.add_argument('--spec',type=Path,default=here/'spec.json')
    args=parser.parse_args();rclpy.init(signal_handler_options=SignalHandlerOptions.NO);node=None
    try:
        node=ShowNode(args)
        while rclpy.ok():
            rclpy.spin_once(node,timeout_sec=.1)
            if not node.started and time.monotonic()-node.start_wait>20:raise RuntimeError('Startup timed out: check server, /clock, nine transforms and command subscribers')
    except KeyboardInterrupt:
        if node and node.started and node.show.phase not in ('READY','DONE'):
            if node.show.phase in ('TAKEOFF','SHOW'):node.show.land()
            node.get_logger().info('Ctrl+C: normal landing; press Ctrl+C again to exit immediately')
            try:
                while rclpy.ok() and node.show.phase!='DONE':rclpy.spin_once(node,timeout_sec=.1)
                if node.show.phase!='DONE':node.get_logger().error('Descent could not be confirmed; restart the simulation server')
            except KeyboardInterrupt:pass
    finally:
        if node:node.destroy_node()
        rclpy.try_shutdown()
if __name__=='__main__':main()
