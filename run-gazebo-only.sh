#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
source scripts/gazebo_env.sh
source scripts/check_renderer.sh
for cmd in ros2 gz python3; do command -v "$cmd" >/dev/null || { echo "Missing: $cmd"; exit 1; }; done
ros2 pkg prefix ros_gz_bridge >/dev/null
# Keep LED discovery alive; do not start nine CLI processes per character.
python3 -c "from gz.transport13 import Node; from gz.msgs10.material_color_pb2 import MaterialColor" || {
  echo 'Install Gazebo Harmonic bindings: sudo apt install python3-gz-transport13 python3-gz-msgs10'
  exit 1
}
# Prevent two launchers from publishing clocks/commands on the same domain.
exec 9>"/tmp/drone-show-${UID}-${ROS_DOMAIN_ID}.lock"
flock -n 9 || { echo 'Another drone-show launcher is running on this domain.'; exit 1; }
python3 gazebo/flight_world.py
exec python3 -u scripts/supervise_gazebo.py
