#!/usr/bin/env python3
"""Small command-line client for the running show node."""
import argparse
import time
import rclpy
from std_srvs.srv import Trigger, SetBool
from std_msgs.msg import String

def main():
    parser=argparse.ArgumentParser(description='Control the running simulated drone show')
    parser.add_argument('command',choices=['start','pause','resume','land','abort','status','envelopes','targets','rotation','message'])
    parser.add_argument('value',nargs='?')
    args=parser.parse_args()
    if args.command in ('envelopes','targets','rotation') and args.value not in ('on','off'):parser.error('Use on or off')
    if args.command=='message' and not args.value:parser.error('Provide quoted text, for example: message "HELLO"')
    rclpy.init();node=rclpy.create_node('drone_show_control')
    try:
        if args.command=='message':
            pub=node.create_publisher(String,'/drone_show/enqueue',10)
            deadline=time.monotonic()+5
            while pub.get_subscription_count()==0 and time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.1)
            if pub.get_subscription_count()==0:raise RuntimeError('Show node not found; start show.py first')
            msg=String();msg.data=args.value;pub.publish(msg)
            # Keep publisher alive briefly; the controller console confirms acceptance.
            deadline=time.monotonic()+.5
            while time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.05)
            print('Sent. Check show.py console for MESSAGE RECEIVED or rejection.');return
        toggle=args.command in ('pause','resume','envelopes','targets','rotation')
        kind=SetBool if toggle else Trigger
        command='pause' if args.command=='resume' else args.command
        client=node.create_client(kind,'/drone_show/'+command)
        if not client.wait_for_service(timeout_sec=5):raise RuntimeError('Show control service not found')
        request=kind.Request()
        if toggle:request.data=args.command=='pause' or args.value=='on'
        future=client.call_async(request);rclpy.spin_until_future_complete(node,future,timeout_sec=5)
        if not future.done():raise RuntimeError('No response from show node')
        response=future.result();print(('OK: ' if response.success else 'REJECTED: ')+response.message)
    finally:node.destroy_node();rclpy.shutdown()
if __name__=='__main__':main()
