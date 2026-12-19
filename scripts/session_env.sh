#!/usr/bin/env bash
# Sourced in each tmux window so an older tmux server cannot lose ROS/GPU setup.
source /opt/ros/jazzy/setup.bash
if [[ -n "${CRAZYSWARM_SETUP:-}" ]]; then source "$CRAZYSWARM_SETUP"; fi
export PYTHONPATH="$HOME/crazyflie-venv/lib/python3.12/site-packages:$HOME/crazyflie-firmware/build:${PYTHONPATH:-}"
source "$(dirname "${BASH_SOURCE[0]}")/gpu_env.sh"
