# Quick start — online chat show

Read [LAB_SETUP.md](LAB_SETUP.md) for installation, Docker updates, and online chat access. Use [COMMANDS.md](COMMANDS.md) for the compact command card. Start with `./showctl sim cpu`; in another terminal run `./showctl start`. No starter messages are included. Character transitions blink off for 100 ms.

# Latest update

Start with [COMMANDS.md](COMMANDS.md), [RELEASE_STATUS.md](RELEASE_STATUS.md), and [Vercel setup](vercel/README.md). This release adds shared chat and configurable appearance; it does **not** contain a verified physical-flight adapter.

# Nine-drone speed reader — Python / ROS 2 Jazzy / Crazyswarm2
  
## Watch the powered show in Gazebo

Read GAZEBO_FIXES.md for the updated launcher, dependencies, GPU check, recovery policy and Ctrl+C landing behavior. Run `bash run-gazebo-only.sh`; in another terminal source `scripts/gazebo_env.sh` before `python3 control.py start`. CPU rendering is the default. Use `SHOW_RENDERER=software bash run-gazebo-only.sh` for CPU or `SHOW_RENDERER=gpu bash run-gazebo-only.sh` for a GPU attempt. Stop the current simulation before switching. GPU mode checks the renderer and refuses software fallback. The launcher also starts the phone messaging server on port 8080. See LAB_SETUP.md for phone access and Docker transfer, and PROJECT_CHECKLIST.md for verified versus pending work.

The Gazebo backend uses powered model dynamics and requires local flight validation. The instructions below are for the separate Crazyswarm2 ideal/RViz backend.

## Install/update
Stop your old simulation and show. Extract this ZIP into a new folder or back up your old project before replacing it. The messages.json format changed: preserve your text by copying it into the new string list. Remove per-message repeats and the unsupported-character replacement option.

Use `~/drone-show-crazyswarm2` in Ubuntu/WSL. In EACH terminal:
```bash
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$HOME/crazyflie-venv/lib/python3.12/site-packages:$HOME/crazyflie-firmware/build:$PYTHONPATH"
cd ~/drone-show-crazyswarm2
```
Terminal 1:
```bash
ros2 launch ./simulation.launch.py
```
Terminal 2:
```bash
rviz2 -d "$PWD/show.rviz" --ros-args -p use_sim_time:=true
```
Terminal 3 (keep running):
```bash
python3 show.py
```
Wait for READY. Terminal 4 controls the show:
```bash
python3 control.py start
python3 control.py message "NEW MESSAGE"
python3 control.py pause
python3 control.py resume
python3 control.py envelopes off
python3 control.py envelopes on
python3 control.py targets off
python3 control.py status
python3 control.py land
```
Run individual commands when needed; don't paste this entire control list as one sequence. `python3 control.py abort` blanks the lights and requests descent at current commanded x/y. Normal `land` completes a circular return home, then descends front/middle/back. During takeoff, normal landing finishes formation entry first; abort requests immediate descent. Ctrl+C in the show terminal requests normal landing during active flight. A second Ctrl+C exits immediately.

Restart server and show.py for a new flight; RViz may remain open. Do not run hello_world alongside this controller.

## Messages and font
```json
{
  "recent_count": 3,
  "timing": {"cpm": 120, "word_gap_ms": 500, "message_gap_ms": 0},
  "messages": ["HELLO WORLD", "Chang"]
}
```
- File order is arrival order, oldest first. Keep only the newest N for looping.
- After startup, a newly received message plays immediately after the CURRENT message finishes, without cutting it off. Multiple arrivals play in arrival order. After this pending group completes, looping resumes from the oldest retained message.
- Example: B/C/D retained, B playing, E arrives -> finish B, play E, then C/D/E repeatedly.
- Pending arrivals are played once even if later arrivals evict them from retained history. Pending queue limit is 100; overflow is rejected visibly. Messages have a 4096-character limit.
- `message_gap_ms` defaults to zero for immediate handoff; any configured gap also applies before a new message.
- Looping continues until you request landing or abort. An empty history remains airborne with dark lights, waiting for input.
- messages.json is read on startup, not watched. Use control.py message for live arrival. Live additions stay in memory; they do not rewrite the file.
- `font.yaml` explicitly defines each character. No aliases, automatic uppercasing, fallback or time for unsupported characters. Whitespace is a timed word gap. A file entry containing no supported visible characters is skipped; live input of that kind is rejected visibly.
- Existing j and p shapes were copied into independent glyph entries. Removed advance and outdated font placement metadata; geometry belongs in spec.json.

## Display, specifications and controls
`spec.json` is the shared configuration for geometry, speeds, row interval, stop height, envelope radii, feedback thresholds and display toggles. Restart the server and controller after editing it. The launcher derives nine ground positions from its spacing; enabled robot definitions remain in crazyflies.yaml. Keep cf1..cf9 enabled.

RViz displays the installed `crazyflie_description/urdf/cf2_assembly_with_props.dae` mesh at native scale 1, following reported orientation. This is the upstream Crazyflie 2-family visual model, not a newly calibrated Crazyflie 2.1+ with all accessory decks. The old oversized spheres are gone. Small cyan markers show character lights. Gold target dots show initial display positions. Ellipsoid wires are clipped visually at the floor; hiding them does not disable monitoring.

The default 40-degree tilt gives heights 0.600/1.271/1.943 m. The upper 0.6 m envelope reaches 2.543 m, beyond the 2.5 m lab ceiling. Startup prints this warning. Drone center bounds and pairwise envelope overlap are monitored, but full envelope containment against the ceiling is not enforced. Set tilt_deg to 39 for a barely fitting envelope; this is not a hardware clearance guarantee.

Horizontal speed <=1 m/s, ascent <=0.5 m/s, descent <=0.2 m/s. Requested rotation is capped to respect corner-drone speed. Takeoff rows start back/middle/front at 0/5/10 s by default. Stop height is 0.09 m: low stop, not physical ground contact.

## Console events
- SPEC: settings at startup.
- READY: ground-grid initialization confirmed and controls available.
- CONTROL: acknowledged operator commands.
- MESSAGE RECEIVED / MESSAGE REJECTED: live input acceptance.
- MESSAGE START: message ID and text when actual display begins.
- ENVELOPE OVERLAP cfX <-> cfY: each newly overlapping pair, logged once on entry; wires turn red. ENVELOPE CLEAR logs separation.
- MONITOR: tracking/bounds faults and abort request.

Envelope overlap is not confirmed physical contact. A stale transform blanks lights and holds last commanded positions until fresh feedback returns. A frozen simulator cannot execute descent. Stop/restart the server if it becomes unresponsive.

## Files and verification
- show.py: ROS node, feedback, commands and event logs.
- control.py: command-line controls and new-message sender.
- trajectory.py: choreography, configuration checks and overlap calculations.
- playback.py: explicit font mapping, recent-history loop and new-message priority.
- visuals.py / show.rviz: models, light markers, wires, targets and camera.
- spec.json / messages.json / font.yaml: specifications, messages and glyph definitions.
- simulation.launch.py / crazyflies.yaml: ideal simulator and robot setup.
- gazebo_show.py / gazebo/flight_world.py / gazebo/position_control.py: experimental powered Gazebo backend.
- scripts/: GPU environment and full-show tmux launcher.
- GPU_AND_FULL_SHOW.md: setup, launch, limits and local acceptance checks.
- gazebo/make_world.py: original static preview and gravity example.
- tests/: offline behavior and mocked callback regression tests.

Run `python3 -m unittest discover -s tests -v`. See TEST_REPORT.md for verification scope. No live ROS graph, RViz rendering, Gazebo execution, or physical flight was tested here. The ideal-only backend check deliberately remains in place.

## Live rotation control

Run `python3 control.py rotation off` to hold the current formation angle while character playback continues. Run `python3 control.py rotation on` to resume at the configured rate (Gazebo ramps up). Available in both backends; use scripts/gazebo_env.sh in Gazebo control terminals. Landing still returns the formation to its home angle even when show rotation is off. Keep rotation_deg_s above zero to resume motion. Restart the controller once after installing this update; subsequent toggles are live.

## Phone messaging and Docker

The web page at http://localhost:8080 assigns six user colors and submits messages through a local HTTP API. Phone access uses the ground computer's LAN address; see LAB_SETUP.md for Windows forwarding instructions. The show consumes a durable SQLite inbox; accepted messages retain user/color metadata through playback, RViz and Gazebo. No extra web framework is required.

Build the container with `docker build -t drone-show:lab .`, verify with `bash scripts/docker_verify.sh`, and launch with `bash scripts/docker_start.sh`. The image includes the powered Gazebo backend. Docker build and second-computer graphical tests were not possible in the development environment; complete SECOND_COMPUTER_RESULTS.md before lab use.
