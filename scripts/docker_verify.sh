#!/usr/bin/env bash
set -e
image="${DRONE_IMAGE:-drone-show:lab}"
docker run --rm "$image" bash -lc 'set -e; source /opt/ros/jazzy/setup.bash; python3 -m unittest discover -s tests -v; python3 -c "import rclpy; from gz.transport13 import Node; from crazyflie_interfaces.msg import FullState"; ros2 pkg prefix ros_gz_bridge; gz sim --versions'
