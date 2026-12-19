> Updated Gazebo workflow: see GAZEBO_FIXES.md. It supersedes the renderer, control-terminal environment, duration, LED transport and shutdown instructions below.

# Full show in Gazebo and RViz, with GPU rendering

This update adds an **experimental powered Gazebo Harmonic backend**, using the same choreography, messages, controls and RViz markers as the ideal Crazyswarm2 version. It generates nine dynamic models with four motor systems each, Gazebo's multicopter velocity controller, odometry, a ROS bridge and a Python position loop. It does not run Crazyflie firmware inside Gazebo. Mass/inertia/motor constants and gains are illustrative, not calibrated hardware parameters.

**Validation status:** offline tests pass; ROS, Gazebo, GUI rendering and physical tracking have not been run in the development environment. This is an implementation ready for local integration testing, not a claim of verified stable flight. The original ideal simulator remains available.

## 1. Windows / WSL graphics setup

For Windows Subsystem for Linux (WSL) 2 with WSLg, install/update the Windows NVIDIA graphics driver. In Windows PowerShell:

```powershell
wsl --update
wsl --list --verbose
```

Your Ubuntu distribution should use version 2. After saving work and stopping running WSL applications, `wsl --shutdown` restarts WSL on the next Ubuntu launch. Do not install a Linux NVIDIA display driver inside WSL. Do not replace WSLg's DISPLAY value with a manually guessed address.

In Ubuntu 24.04 with ROS 2 Jazzy's apt repository already configured:

```bash
sudo apt update
sudo apt install ros-jazzy-ros-gz ros-jazzy-rviz2 mesa-utils tmux python3-yaml unzip
```

These packages provide the Jazzy/Gazebo integration. Check `gz sim --versions`: this project targets Gazebo Harmonic / Gazebo Sim 8. If `gz` is missing, check installation output before proceeding.

Extract the updated ZIP into a new directory to preserve your previous project and edits. For example, replacing WINDOWS_USER and the ZIP filename with your actual download path:

```bash
mkdir -p ~/drone-show-update
unzip /mnt/c/Users/WINDOWS_USER/Downloads/drone-show-crazyswarm2.zip -d ~/drone-show-update
cd ~/drone-show-update/drone-show-crazyswarm2
source scripts/session_env.sh
source scripts/gpu_env.sh
glxinfo -B
```

Look for `OpenGL renderer string: D3D12 (NVIDIA ...)` and `Accelerated: yes`. `llvmpipe` or `softpipe` means software rendering. `nvidia-smi` alone does not prove that the GUI uses the GPU. The script selects NVIDIA through `MESA_D3D12_DEFAULT_ADAPTER_NAME`. To choose another adapter, set `DRONE_GPU_ADAPTER` to a substring of its Windows name before starting. On native Linux, the script leaves GPU selection to your installed graphics stack.

GPU acceleration is for drawing the scenes. Standard Gazebo rigid-body dynamics and the Python controller run on the CPU. Installing CUDA does not move this physics simulation onto the GPU.

## 2. Run the complete demo

Stop any previous Crazyswarm2 simulation server, show controller and Gazebo instance first. Only one simulation should publish `/clock`. Do not run `hello_world` alongside the show.

If Crazyswarm2 is built in a workspace instead of installed under `/opt/ros/jazzy`, set its actual overlay setup path first, for example:

```bash
export CRAZYSWARM_SETUP="$HOME/ros2_ws/install/setup.bash"
```

Omit that line for an apt installation. Then, from this project's directory:

```bash
bash scripts/start_gazebo.sh
```

The launcher prints GPU information, generates the world, and creates tmux windows:

| Window | Purpose |
|---|---|
| gazebo | Powered world and Gazebo GUI, playing immediately |
| bridge | ROS/Gazebo clock, odometry, velocity and enable conversion |
| rviz | Same actual drone poses, LEDs, names, target positions and envelope wires |
| show | Initialization, automatic takeoff, message logs and monitoring |
| controls | Shell for manual controls |

Wait for `READY`, then takeoff starts automatically. Back, middle and front rows lift at five-second intervals. The drones enter the tilted display, rotate and display messages for **60 simulation seconds**, return home and descend front-to-back. They hold at the configured 0.09 m low stop; this is not motor shutdown or a touchdown sequence. DONE reports the reference sequence completion, not proof of physical touchdown.

To loop until you manually land:

```bash
SHOW_DURATION=0 bash scripts/start_gazebo.sh
```

Select a tmux window with **Ctrl+B, then W**. Detach with **Ctrl+B, then D**. Return with `tmux attach -t drone-show-gazebo`.

In the controls window:

```bash
python3 control.py status
python3 control.py message "NEW MESSAGE"
python3 control.py land
```

Run commands separately as needed. `pause`, `resume`, `abort`, `envelopes on/off` and `targets on/off` also work. New messages play after the current message finishes. The file is read at startup; editing messages.json during flight does not enqueue text.

After landing, stop all demo processes with `tmux kill-session -t drone-show-gazebo`. Restart the launcher for a fresh flight. Killing the session during flight ends the simulation; it is not a controlled landing.

## 3. What the viewers show

Both viewers use the native-scale Crazyflie mesh. Gazebo integrates gravity, motor thrust, rigid-body motion and approximate body/floor contact. Propeller mesh blades are part of the static visual asset; their visual animation is not implemented. RViz displays the resulting Gazebo poses rather than commanded positions. Target dots and envelope wires are available in RViz. Gazebo LEDs update through its visual service on a separate worker; updates are best-effort and can lag under heavy load.

The console reports each message start and every new envelope-overlap pair by drone ID. These warnings are proximity-envelope checks, **not Gazebo contact-sensor reports**. Tracking errors or stale odometry request abort. Stale feedback in Gazebo sends zero body velocity until feedback resumes; the motor controller still relies on Gazebo's ground-truth state. It cannot guarantee a hold if physics or the controller fails.

The defaults put the top centers at 1.943 m and the top envelope at 2.543 m. The existing 40-degree configuration therefore warns about envelope ceiling clearance. Small physical overshoot can trigger a center-bound abort; inspect the cause instead of disabling monitoring.

## 4. Troubleshooting and local acceptance test

- First verify NVIDIA rendering with `glxinfo -B` in the same environment used for both viewers. Inspect viewer logs if a renderer falls back. Gazebo black window: check its rendering log and try `gz sim --render-engine ogre -r gazebo/generated/show.sdf` after stopping the existing world. This changes the render engine, not the physics.
- Gazebo opens but drones do not move: check the bridge and show tmux windows. The world must be playing. `ros2 topic echo /gazebo_show/cf1/odom --once` should contain `header.frame_id: world` and the actual initial grid position. `ros2 topic echo /clock --once` must advance.
- Initial-grid failure: stop and regenerate/restart the world. This backend never teleports a drone to correct a mismatched starting position.
- Immediate tracking abort or tumbling: save the show and Gazebo logs. The model/gains need local dynamics validation; do not treat offline tests as confirmation of flight stability.
- Low frame rate: close one viewer, hide RViz envelopes, or reduce RViz frame rate before increasing physics step size. Simulation-time playback becomes slower in wall time if physics cannot keep up.
- Start one default demo. Verify all nine drones, row order, actual/reference tracking, readable lights in both viewers, message arrival after the current message, and normal landing. Repeat with pause/resume and an operator abort. Confirm each phase and fault in the console.

To capture tmux logs, for example:

```bash
tmux capture-pane -pt drone-show-gazebo:show -S -2000 > show-log.txt
tmux capture-pane -pt drone-show-gazebo:gazebo -S -2000 > gazebo-log.txt
```

## 5. Original ideal Crazyswarm2 simulation

The original README terminal commands still apply. Source `scripts/gpu_env.sh` before launching RViz to select the GPU. Do not run the ideal server simultaneously with the Gazebo demo. `show.py` retains its ideal-backend guard; `gazebo_show.py` uses isolated `/gazebo_show/` command topics.

References: [Microsoft WSLg GPU selection](https://github.com/microsoft/wslg/wiki/GPU-selection-in-WSLg), [Gazebo multicopter controller](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1MulticopterVelocityControl.html), [ROS/Gazebo bridge](https://github.com/gazebosim/ros_gz/tree/ros2/ros_gz_bridge).
