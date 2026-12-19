# Gazebo performance, recovery and landing update

Your log reached TAKEOFF, then MESSAGE START and SHOW. Tracking error on cf1 triggered the old short abort threshold. The clock-reset exception occurred later, after DONE. Neither log proves the cause of tracking error: dynamics and scheduler lag both need local measurement.

The previous launcher forced software rendering. This update removes that default, replaces repeated LED service subprocesses with a persistent Gazebo material-color publisher, limits RViz marker construction to 5 Hz with a subscriber, and reduces enable-message traffic. Host-unreachable errors are consistent with failed service replies, but their exact cause was not established.

## Install and launch in Ubuntu 24.04 Bash

Stop the old simulation. Extract this update into a fresh folder; preserve your custom messages/font/spec as needed. Install native Gazebo Harmonic Python bindings and the renderer diagnostic:

```bash
source /opt/ros/jazzy/setup.bash
sudo apt install python3-gz-transport13 python3-gz-msgs10 mesa-utils
cd ~/drone-show-crazyswarm2
bash run-gazebo-only.sh
```

If those Gazebo packages are unavailable, use the official Harmonic repository instructions at https://gazebosim.org/docs/harmonic/install_ubuntu/ . Do not substitute bindings from another Gazebo major version.

In another Ubuntu terminal, in the same project directory:

```bash
source scripts/gazebo_env.sh
python3 control.py start
```

This environment uses ROS domain 81 and a local Gazebo partition to isolate the show. Use it for every Gazebo control terminal. Stop old instances before launching. Default playback loops until a landing request; SHOW_DURATION optionally limits active show seconds.

## GPU behavior

The optional SHOW_RENDERER=gpu check stops before launching Gazebo if glxinfo reports llvmpipe/softpipe. It reports the actual renderer. The shared WSL environment now defaults MESA_LOADER_DRIVER_OVERRIDE to d3d12, the setting reported working on your machine. An explicit existing override is preserved and passed into tmux. Explicit software mode clears this override. Local rendering still needs verification on each machine. Successful nvidia-smi alone does not establish OpenGL acceleration. Physics and Python control still use CPU even when rendering is accelerated.

CPU rendering is now the default. To select it explicitly:

```bash
SHOW_RENDERER=software bash run-gazebo-only.sh
```

SHOW_RENDERER=auto permits software fallback with a warning. Gazebo uses Ogre 2 by default. The renderer preflight is an OpenGL check, not proof of actual Gazebo GPU utilization.

## Recovery and stopping

An ordinary tracking error over 0.25 m freezes choreography and text playback while position control continues toward the held targets. Error below 0.15 m resumes the show. Recovery may last eight simulation seconds; an error of 0.75 m or more, envelope overlap or out-of-bounds feedback still requests abort. These Gazebo settings are in gazebo_config.json. Missing poses request zero velocity while waiting for fresh feedback.

Rotation ramps over three seconds and uses 60 percent of the planner's allowed rate, leaving correction headroom. Character timing remains unchanged. TRACK output identifies the worst drone, error, recovery state and simulation/wall-time ratio. A ratio below 1 means the simulation is slower than real time.

First Ctrl+C in the launcher requests normal return and row-by-row descent. The simulator and bridge remain running. During takeoff, normal landing completes formation entry first. Shutdown waits for low-stop feedback to settle; it has no short wall-clock landing timeout. Second Ctrl+C forces exit. You can also run `python3 control.py land` and close the launcher after completion.

The configured 0.09 m stop is a low hover, not a physically verified touchdown/motor disarm. DONE refers to the reference trajectory; the Ctrl+C shutdown path additionally waits for measured positions within 0.08 m of targets for one simulation second.

A clock reset after DONE exits cleanly. An active-flight clock reset stops choreography and requests zero velocity; restart the world. Multiple clock publishers are rejected. Neither condition is silently treated as successful flight.

LED changes use the native material-color topic with a one-second refresh. Publication is best-effort and does not acknowledge rendered pixels. Confirm the LEDs visually during local testing. Static guide visibility is controlled by spec.json at startup.

## Verification and next run

33 offline tests pass, including actual supervisor signal delivery with mocked processes. Python compilation and shell syntax checks pass. ROS/Gazebo, native LED delivery, GPU rendering and closed-loop flight could not be tested in this environment.

Run locally and retain the printed gazebo/run-* directory. Check the renderer line, TRACK errors, recovery messages, LED appearance and normal Ctrl+C landing. Those logs are needed to tune dynamics if recovery still fails; disabling collision checks is not a substitute.

## Lab boundaries

Drone centers must remain within the lab bounds and below the configured 2.0 m display ceiling. Collision envelopes check drone-to-drone separation only; they may extend through the ground or ceiling without a warning or abort.

Switching: stop the simulation, then use `SHOW_RENDERER=software bash run-gazebo-only.sh` for CPU or `SHOW_RENDERER=gpu bash run-gazebo-only.sh` for GPU. GPU operation remains unverified on the current WSL machine.
