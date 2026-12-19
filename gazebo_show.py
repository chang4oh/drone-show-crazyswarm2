#!/usr/bin/env python3
"""Gazebo-only transport for the shared choreography. No radio commands."""
import argparse
import json
from gazebo.touchdown import Touchdown
from functools import partial
from pathlib import Path
import signal
import time
import math
import rclpy
from rclpy.signals import SignalHandlerOptions
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from std_msgs.msg import Bool
from show import ShowNode
from gazebo.position_control import command
from gazebo.runtime import Recovery, StopRequest, load_config
from gazebo.leds import Lights
from trajectory import overlaps, monitor

class GazeboShow(ShowNode):
    def setup_transport(self):
        self.command_publishers=[self.create_publisher(Twist,'/gazebo_show/'+n+'/cmd_vel',1) for n in self.names]
        self.enables=[self.create_publisher(Bool,'/gazebo_show/'+n+'/enable',1) for n in self.names]
        self.odometry=[self.create_subscription(Odometry,'/gazebo_show/'+n+'/odom',partial(self.on_odom,name=n),10) for n in self.names]
        self.previous=self.show.xyz[:];self.sent_at=None;self.armed=[False]*9
        geometry=json.loads((Path(__file__).resolve().parent/'geometry.json').read_text())
        self.touchdown=Touchdown(geometry['dimensions_m'],geometry['collision_offset_body_m'])
        self.show.landing_height=self.touchdown.height-.002
        self.show.final_descent_m_s=min(.05,self.spec['descent_m_s'])
        self.show.landing_gate=lambda i:self.touchdown.grounded[i]
        self.lights=Lights()
        self.enable_sent=[None]*9;self.enable_at=-1.
    def __init__(self,args):
        self.config=load_config(args.gazebo_config)
        self.recovery=Recovery(self.config)
        self.recovering=False;self.halted=False;self.force_zero=False
        self.rotation_elapsed=0.;self.draw_at=-1.;self.diagnostic_at=-1.
        self.clock_check_at=0.;self.stop_at_done=False;self.diag_wall=None
        super().__init__(args)
        self.destroy_subscription(self.tfsub) # Only Gazebo odometry is trusted in this mode.
        self.destroy_client(self.check);self.verified=True
        self.get_logger().info('Gazebo settings: '+str(self.config))
        self.get_logger().info('GAZEBO MODE: waiting for nine odometry streams; no Crazyswarm ideal server is used. Model dynamics require local validation.')
    def on_odom(self,msg,name):
        if msg.header.frame_id.lstrip('/')!='world':return
        p=msg.pose.pose.position;q=msg.pose.pose.orientation
        stamp=msg.header.stamp.sec+msg.header.stamp.nanosec*1e-9
        if name in self.poses and stamp<=self.poses[name][1]:return
        self.poses[name]=((p.x,p.y,p.z),stamp)
        self.orientations[name]=(q.x,q.y,q.z,q.w)
    def send(self):
        now=self.get_clock().now().nanoseconds*1e-9
        dt=.02 if self.sent_at is None else max(.001,min(.1,now-self.sent_at))
        self.sent_at=now
        fresh=self.snapshot(now)
        if not self.started and fresh and any(math.dist(p,q)>.08 for p,q in zip(fresh,self.show.xyz)):
            raise RuntimeError('Gazebo starting grid differs: restart the generated world; positions will not be teleported')
        for i,(pub,enable,target) in enumerate(zip(self.command_publishers,self.enables,self.show.xyz)):
            if self.started and target[2]>.03 and not self.touchdown.grounded[i]:self.armed[i]=True
            if self.touchdown.grounded[i]:self.armed[i]=False
            if self.enable_sent[i]!=self.armed[i] or now-self.enable_at>=1:
                enable.publish(Bool(data=self.armed[i]));self.enable_sent[i]=self.armed[i]
            msg=Twist()
            # With stale odometry, request zero velocity; do not use stale pose error.
            if self.armed[i] and fresh is not None and not self.force_zero:
                limits=self.spec
                if self.show.phase in ('LANDING','ABORT') and fresh[i][2]<=.10:
                    limits=dict(self.spec,descent_m_s=min(.05,self.spec['descent_m_s']))
                velocity,yaw=command(target,self.previous[i],fresh[i],self.orientations[self.names[i]],dt,limits)
                msg.linear.x,msg.linear.y,msg.linear.z=map(float,velocity);msg.angular.z=float(yaw)
            pub.publish(msg)
        self.previous=self.show.xyz[:]
        if now-self.enable_at>=1:self.enable_at=now
        pattern=(False,)*9 if self.halted else self.show.lights
        self.lights.send(pattern,time.monotonic(),self.show.light_color)

    def draw(self, now, actual):
        # RViz mesh/wire construction costs CPU even with no RViz window open.
        lights=(self.show.lights,self.show.light_color)
        changed=lights != getattr(self,'last_marker_lights',None)
        if self.markers.get_subscription_count() and (changed or now-self.draw_at>=1/self.config['marker_hz']):
            self.last_marker_lights=lights
            self.draw_at=now
            super().draw(now,actual)

    def clock_reset(self, now):
        self.poses.clear();self.previous=self.show.xyz[:];self.sent_at=None
        self.last=now;self.recovery.since=None
        if self.show.phase in ('READY','DONE'):
            self.stop_at_done=True
            self.get_logger().warning('Clock reset while idle/finished; controller exits cleanly. Relaunch for a new world.')
        else:
            self.halted=True;self.force_zero=True
            self.get_logger().error('Clock moved backwards during flight. Choreography stopped; zero velocity requested. Restart the world. Ctrl+C exits.')
            self.send()

    def step(self):
        self.poll_inbox()
        now=self.get_clock().now().nanoseconds*1e-9
        if self.halted:return
        wall=time.monotonic()
        if wall-self.clock_check_at>=5:
            self.clock_check_at=wall
            if len(self.get_publishers_info_by_topic('/clock'))>1:
                self.halted=True;self.force_zero=True;self.send()
                self.get_logger().error('Multiple /clock publishers: motion stopped. Close the other simulator and relaunch.')
                return
        if self.last is not None and now < self.last-1e-6:
            self.clock_reset(now);return
        actual=self.snapshot(now)
        if not self.started:
            if actual is None or any(p.get_subscription_count()==0 for p in self.command_publishers):return
            if any(not math.isfinite(v) for p in actual for v in p):return
            self.send() # Validates grid without teleportation.
            self.started=True;self.last=now
            self.get_logger().info('READY: ground grid verified. Run python3 control.py start')
            return
        dt=now-self.last;self.last=now
        if dt<=0:return
        if actual is None:
            self.force_zero=True;self.send()
            if self.fault!='stale':
                self.get_logger().warning('Feedback stale: holding choreography; waiting for fresh poses.')
                self.fault='stale';self.stale_since=now
            if now-self.stale_since>=self.config['recovery_timeout_s']:
                self.show.abort('feedback missing beyond recovery timeout')
            return
        self.force_zero=False;self.fault=None
        finite=all(math.isfinite(v) for p in actual for v in p)
        if not finite:
            self.halted=True;self.force_zero=True;self.send()
            self.get_logger().error('Nonfinite feedback: zero velocity requested; restart required.');return
        pairs=set(overlaps(actual,self.spec['envelope_radii_m']))
        for a,b in sorted(pairs-self.active_pairs):
            self.get_logger().error(f'ENVELOPE OVERLAP cf{a} <-> cf{b}; abort requested')
        self.active_pairs=pairs
        if pairs:self.show.abort('envelope overlap')
        # Center bounds remain enforced; tracking gets a separate recovery policy.
        bound_problem=monitor(actual,actual,self.spec)
        if bound_problem:self.show.abort(bound_problem)
        for i,name in enumerate(self.names) if self.show.phase in ('LANDING','ABORT') else []:
            eligible=self.show.phase in ('LANDING','ABORT') and self.show.xyz[i][2]<=self.touchdown.height+.002
            before=self.touchdown.grounded[i]
            grounded=self.touchdown.update(i,actual[i],self.orientations[name],self.poses[name][1],eligible)
            if grounded and not before:self.get_logger().info(f'GROUNDED {name}: floor pose stable for 1 s; disabling motors')
        errors=[math.dist(a,b) for a,b in zip(actual,self.show.xyz)]
        worst=max(errors);drone=errors.index(worst)+1
        active=self.show.phase in ('TAKEOFF','SHOW','RETURN','LANDING')
        action=self.recovery.update(worst,now,self.spec['tracking_tolerance_m']) if active else 'run'
        if action=='abort':
            self.show.abort(f'cf{drone} tracking error {worst:.3f} m persisted or exceeded hard limit')
        hold=action=='hold'
        if hold and not self.recovering:
            self.get_logger().warning(f'RECOVERY HOLD cf{drone}: {worst:.3f} m; up to {self.config["recovery_timeout_s"]:.1f} simulation seconds to catch up')
        if self.recovering and not hold:self.get_logger().info('RECOVERY '+('RESUMED' if action=='run' else 'FAILED'))
        self.recovering=hold
        # Freeze references after scheduler stalls rather than jumping ahead.
        tick_dt=min(dt,.1) if dt<=.5 else 0.
        if not hold:
            if self.show.phase in ('SHOW','RETURN'):
                self.rotation_elapsed+=tick_dt
                tick_dt*=self.config['rotation_speed_scale']*min(1.,self.rotation_elapsed/self.config['rotation_ramp_s'])
                # Scale motion only. Restore real simulation-time character playback below.
                old_player_pause=self.show.player.paused
                self.show.player.paused=True
                self.show.tick(tick_dt)
                self.show.player.paused=old_player_pause
                if self.show.phase=='SHOW' and not self.show.paused:self.show.player.advance(min(dt,.1))
            else:self.show.tick(tick_dt)
        else:self.rotation_elapsed=0.
        self.send();self.draw(now,actual)
        for event in self.show.player.drain_events():
            self.record_message_start(event)
            self.get_logger().info(f'MESSAGE START id={event["id"]} text={event["text"]!r} color={event.get('color','cyan')}')
        if self.show.phase!=self.last_phase:
            self.last_phase=self.show.phase
            self.get_logger().info(self.show.phase+(' | '+self.show.reason if self.show.reason else ''))
            if self.show.phase=='DONE':
                self.get_logger().info('All nine ground poses confirmed and motor-disable commands sent. Ctrl+C exits.')
        if now-self.diagnostic_at>=2 and active:
            ratio=(now-self.diagnostic_at)/(wall-self.diag_wall) if self.diag_wall is not None and wall>self.diag_wall else 0.
            self.diagnostic_at=now;self.diag_wall=wall
            self.get_logger().info(f'TRACK cf{drone} max_error={worst:.3f} m phase={self.show.phase} recovering={hold} sim/wall={ratio:.2f}')


def main():
    here=Path(__file__).resolve().parent
    p=argparse.ArgumentParser()
    for key in ('messages','font','spec'):
        p.add_argument('--'+key,type=Path,default=here/(key+('.yaml' if key=='font' else '.json')))
    p.add_argument('--gazebo-config',type=Path,default=here/'gazebo_config.json')
    p.add_argument('--auto-start',action='store_true')
    p.add_argument('--duration',type=float,default=0,help='Seconds of active SHOW; 0 loops until Ctrl+C or land')
    args=p.parse_args();rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    stop=StopRequest();signal.signal(signal.SIGINT,stop.signal)
    node=None;display_time=0.;last=None;settled_since=None
    try:
        node=GazeboShow(args)
        while rclpy.ok():
            rclpy.spin_once(node,timeout_sec=.1)
            if node.stop_at_done:break
            if not node.started and time.monotonic()-node.start_wait>120:
                raise RuntimeError('Startup timed out: check world, bridge and nine odometry topics')
            action=stop.action(node.show.phase)
            if action=='exit':
                if stop.count==1 and node.show.phase=='DONE':
                    now=node.get_clock().now().nanoseconds*1e-9
                    actual=node.snapshot(now)
                    settled=actual is not None and all(node.touchdown.grounded) and all(abs(p[2]-node.touchdown.height)<=.005 for p in actual)
                    if not settled:settled_since=None
                    elif settled_since is None:settled_since=now
                    if settled_since is None or now-settled_since<1.:continue
                    node.get_logger().info('Ground feedback confirmed after motor disable; closing simulation.')
                break
            if stop.count and node.halted:break
            if action=='land':
                node.show.land()
                node.get_logger().info('Ctrl+C: normal landing requested. Gazebo stays running until DONE. Second Ctrl+C forces exit.')
            if args.auto_start and node.started and node.show.phase=='READY':node.show.start()
            now=node.get_clock().now().nanoseconds*1e-9
            if last is not None and node.show.phase=='SHOW' and not node.recovering and not node.show.paused:
                display_time+=max(0.,min(.1,now-last))
            last=now
            if args.duration>0 and display_time>=args.duration and node.show.phase=='SHOW':node.show.land()
    except RuntimeError as error:
        if node:node.get_logger().error(str(error))
        else:print(str(error),flush=True)
        return 1
    finally:
        if node:node.destroy_node()
        rclpy.try_shutdown()
    return 0
if __name__=='__main__':raise SystemExit(main())
