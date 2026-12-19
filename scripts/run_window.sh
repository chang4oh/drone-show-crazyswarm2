#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
source scripts/gazebo_env.sh
case "$1" in
  gazebo) exec gz sim -r --gui-config "$PWD/gazebo/gui.config" gazebo/generated/show.sdf ;;
  bridge) exec ros2 run ros_gz_bridge parameter_bridge --ros-args -p "config_file:=$PWD/gazebo/generated/bridge.yaml" ;;
  rviz) exec rviz2 -d "$PWD/show.rviz" --ros-args -p use_sim_time:=true ;;
  show) exec python3 gazebo_show.py --auto-start --duration "${SHOW_DURATION:-0}" ;;
  controls) printf '\nControls: python3 control.py status | land | abort | pause | resume\nNew text: python3 control.py message "HELLO"\n'; exec bash --norc ;;
  *) exit 2 ;;
esac
