# Drone show · compact command card

**Moving computers:** follow [TRANSFER.md](TRANSFER.md) in order. **Landing behavior and validation:** [LANDING.md](LANDING.md).

Run from `~/drone-show-crazyswarm2` in Ubuntu Bash. `showctl` loads the environment for you.

| Group | Command | Meaning |
|---|---|---|
| 🟢 Launch | `bash showctl sim cpu` | CPU rendering; starts simulation and web server |
| 🟢 Launch | `bash showctl sim gpu` | GPU attempt; refuses software fallback |
| 🟢 Flight | `bash showctl start` | Begin takeoff after READY |
| 🟢 Flight | `bash showctl status` | Show controller state |
| 🟢 Flight | `bash showctl pause` / `resume` | Pause/resume choreography |
| 🟢 Rotation | `bash showctl rotation off` / `on` | Hold/resume rotation, keep messages playing |
| 🔵 Camera | `bash showctl view 1` | Audience |
| 🔵 Camera | `bash showctl view 2` | Overhead |
| 🔵 Camera | `bash showctl view 3` | Angled |
| 🔵 Guides | `bash showctl envelopes off` / `on` | Next-launch envelopes; restart required |
| 🔵 Guides | `bash showctl targets off` / `on` | Next-launch targets; restart required |
| 🟠 Next launch | `bash showctl dark on` / `off` | Dark/bright room |
| 🟠 Next launch | `bash showctl lab on` / `off` | Show/hide visual lab walls |
| 🟠 Next launch | `bash showctl leds bright` / `normal` | Larger/normal simulated LED |
| 💬 Chat | `bash showctl message "HELLO"` | Submit local text |
| 💬 Web only | `bash showctl web 8080` | Standalone backend; do not duplicate launcher's server |
| 🔴 Stop | `bash showctl land` | Normal return and row landing |
| 🔴 Stop | First Ctrl+C in launcher | Normal landing |
| 🔴 Stop | Second Ctrl+C | Force-close simulation |
| 🔴 Fault | `bash showctl abort` | Simulation abort descent |
| ⚙ Test | `bash showctl test` | Offline Python tests |
| ⚙ Help | `bash showctl help` | Command list |

For Docker, prefix live commands with `docker exec -it drone-show`, for example:

```bash
docker exec -it drone-show bash showctl start
docker exec -it drone-show bash showctl view 2
docker exec -it drone-show bash showctl land
```

Set next-launch appearance on the host before building the image. Rebuild after code/configuration updates:

```bash
docker build -t drone-show:lab .
bash scripts/docker_start.sh
```

**Online chat:** use LAB_SETUP.md, section 5. A localhost URL is only local. The supplied message list is empty; submitted messages play after the current message and loop through the most recent three. Character transitions include 100 ms lights-off within the 500 ms character slot at 120 characters/minute.

**Additional tools:** `node --test vercel/api/proxy.test.mjs`; `bash scripts/capture_versions.sh`; `bash scripts/docker_verify.sh`; `bash scripts/start_gazebo.sh` (optional tmux layout); `tmux attach -t drone-show-gazebo`. Do not run multiple simulation launchers.

**RViz-only guides:** `source scripts/gazebo_env.sh`, then `python3 control.py envelopes off` or `python3 control.py targets off`; use `on` to restore. Camera presets are terminal commands, not Gazebo keyboard shortcuts.

**Limits:** Guide commands save settings while Gazebo is open or closed; restart to apply. Appearance changes require restart. No physical-flight launcher is included. See RELEASE_STATUS.md for validation scope.

### Guide visibility and sunlight correction

`bash showctl envelopes off` and `bash showctl targets off` save startup settings, even while Gazebo is closed. They do not modify an already running world. Land, close the simulation, then launch again. No directional sunlight is generated; ambient scene light and emissive LEDs remain. For Docker, change host settings, rebuild the image, and launch a new container. The camera request no longer includes the unsupported `duration` field.

## Daily startup with Vercel (native Ubuntu dependencies already installed)

Use the SAME terminal for the secret and launch. First run this line alone, paste the existing Vercel LAB_API_TOKEN, then press Enter. Input is hidden.

```bash
read -rsp "Paste existing LAB_API_TOKEN: " LAB_API_TOKEN
```

Then run:

```bash
echo
export LAB_API_TOKEN
cd ~/drone-show-crazyswarm2
bash showctl sim cpu
```

This launches its own web server. Do not also run `bash showctl web 8080`.
Keep this terminal open. After READY, in terminal 2:

```bash
cd ~/drone-show-crazyswarm2
bash showctl status
bash showctl start
bash showctl rotation off
```

Open https://crazyswarm2demo.vercel.app and send a message. The existing Cloudflare service must be running on this ground computer and forwarding to `http://127.0.0.1:8080`.

To land:

```bash
bash showctl land
```

Wait for all nine GROUNDED messages and DONE. First Ctrl+C in the launcher requests landing if still flying; second Ctrl+C force-closes without completing landing.
CPU is default. To try a verified graphics processing unit (GPU), replace `sim cpu` with `sim gpu` on the next launch; the launcher refuses software fallback. The Windows Subsystem for Linux (WSL) graphics issue on the original computer remains unresolved.
