#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
source scripts/gazebo_env.sh
source scripts/check_renderer.sh
for command in tmux gz ros2 python3 glxinfo; do
  command -v "$command" >/dev/null || { echo "Missing $command. See GPU_AND_FULL_SHOW.md"; exit 1; }
done
if tmux has-session -t drone-show-gazebo 2>/dev/null; then
  echo 'Existing session: tmux attach -t drone-show-gazebo'; exit 1
fi
# Fail before opening windows if required ROS packages are missing.
ros2 pkg prefix ros_gz_bridge >/dev/null
ros2 pkg prefix crazyflie_description >/dev/null
glxinfo -B
python3 -c "from gz.transport13 import Node; from gz.msgs10.material_color_pb2 import MaterialColor"
python3 gazebo/flight_world.py
printf -v runner '%q' "$PWD/scripts/run_window.sh"
tmux new-session -d -s drone-show-gazebo -n controls -c "$PWD" "bash $runner controls"
tmux set-option -t drone-show-gazebo remain-on-exit on
# Transfer GUI variables from this shell, including when tmux was started earlier.
for name in DISPLAY WAYLAND_DISPLAY XDG_RUNTIME_DIR MESA_LOADER_DRIVER_OVERRIDE MESA_D3D12_DEFAULT_ADAPTER_NAME CRAZYSWARM_SETUP PYTHONPATH SHOW_DURATION SHOW_RENDERER LIBGL_ALWAYS_SOFTWARE DRONE_ROS_DOMAIN_ID ROS_DOMAIN_ID GZ_PARTITION GZ_IP; do
  if [[ -v "$name" ]]; then tmux set-environment -t drone-show-gazebo "$name" "${!name}"; fi
done
for window in gazebo bridge rviz show; do
  tmux new-window -t drone-show-gazebo -n "$window" -c "$PWD" "bash $runner $window"
done
tmux select-window -t drone-show-gazebo:show
tmux attach-session -t drone-show-gazebo
