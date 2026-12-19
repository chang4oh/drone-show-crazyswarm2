# Lab setup — online chat → drone show

## What runs where

| Component | Location | Purpose |
|---|---|---|
| Gazebo + show controller | Ubuntu ground computer | Simulated flight and character playback |
| Python web server + SQLite | Same computer/container | Shared chat, names/colors, durable submissions |
| Website | Local server or optional Vercel | Phone-accessible chat and read-only show status |
| HTTPS tunnel/reverse proxy | Ground computer/network | Secure public access to the web server |

The website uses HTTPS polling. You do not need to implement WebSocket, Transmission Control Protocol (TCP), or User Datagram Protocol (UDP). Public messaging never exposes flight-control commands.

## 1. Update the project

Land and stop the running simulation. Back up your project and `data/` folder, then extract the new ZIP. Keep existing `data/` if you want chat history preserved. The supplied `messages.json` has no starter messages; old queued chat in an existing database is retained intentionally.

```bash
cd ~/drone-show-crazyswarm2
chmod +x showctl
bash showctl test
```

## 2. Choose ONE runtime

**Installed Ubuntu dependencies:** use your existing ROS 2 Jazzy and Gazebo Harmonic installation.

```bash
bash showctl sim cpu
```

**Docker:** rebuild after extracting this update. Loading an older image tar will restore older code, so it will not include the blink or camera fixes.

```bash
docker build -t drone-show:lab .
bash scripts/docker_verify.sh
bash scripts/docker_start.sh
```

The launcher starts Gazebo, the bridge, the controller, and the web server together. Wait for READY. Do not start another web server on port 8080.

## 3. Control the show

In a second Ubuntu terminal, from the project folder:

```bash
bash showctl status
bash showctl start
bash showctl view 1
bash showctl rotation off
```

For Docker, run the same command inside the running container:

```bash
docker exec -it drone-show bash showctl status
docker exec -it drone-show bash showctl start
docker exec -it drone-show bash showctl view 1
```

`bash showctl land` requests normal landing. First Ctrl+C in the main launcher also lands; second Ctrl+C force-closes. For the updated Gazebo adapter, wait for GROUNDED cf1 through cf9 and DONE before shutting down normally. See LANDING.md for the verification limits. Starting the show with no messages is allowed: drones fly the formation with lights off until a chat message arrives.

## 4. Test chat locally first

On the ground computer open `http://localhost:8080`. On another device on the same reachable network use `http://GROUND-PC-IP:8080`. Join with a name and an available color. Submit a message and check the console for MESSAGE START. Open a second browser to verify shared history. Windows Subsystem for Linux (WSL) phone access may need Windows port forwarding/firewall configuration; localhost alone is not an online address.

No starter messages are supplied. At 120 characters/minute, each character is visible for 400 ms then dark for 100 ms. Thus `LL` visibly blinks between the letters. `character_gap_ms` in `messages.json` configures the dark interval (0 disables it; maximum 250 ms). Restart the controller after changing this configuration.

## 5. Put chat online

Choose one route:

**A — Website served by the ground computer:** expose port 8080 through an HTTPS reverse proxy/tunnel with access control. Both the page and `/api/*` must use the same public origin. In this mode leave `LAB_API_TOKEN` unset; protect access at the reverse proxy. No Vercel deployment is required. Do not forward the raw unauthenticated HTTP port directly to the internet.

**B — Website hosted on Vercel:** follow `vercel/README.md`. Set a shared server-only `LAB_API_TOKEN` on the ground computer and Vercel, and `LAB_API_URL` on Vercel to your HTTPS tunnel address. Restart the launcher after setting the secret. The Vercel proxy attaches the secret; the browser never receives it. Direct local-page API requests are denied in this mode, so use the Vercel URL.

For either route, the ground computer must remain awake, connected, and running. Online submission stops working when it is offline. Six color slots are shared globally; display names are not verified accounts. Shared chat is visible to everyone with access.

## 6. Camera troubleshooting

This version explicitly loads `gazebo/gui.config`, including Camera Tracking. Restart with `bash showctl sim cpu` after updating. `bash showctl view 1` automatically selects the same Gazebo partition as the launcher. For Docker, issue the command through `docker exec` as shown above. Do not run a host camera command against a container's isolated Gazebo process.

If it still fails, the command prints the underlying service output. Confirm the GUI is open and inspect the current run's `gazebo.log`. Service acknowledgement does not prove the camera visually moved; verify the window. These fixes are source-checked, not locally Gazebo-runtime-tested.

## 7. Transfer to the lab

Use [TRANSFER.md](TRANSFER.md) for the complete ordered procedure, including moving the permanent tunnel and secrets. The image must be rebuilt from this update to include the landing change.


```bash
bash scripts/capture_versions.sh
docker image save drone-show:lab -o drone-show-lab.tar
sha256sum drone-show-lab.tar > drone-show-lab.tar.sha256
```

Transfer the project, tar, and checksum. On the lab computer:

```bash
cd ~/drone-show-crazyswarm2
sha256sum -c drone-show-lab.tar.sha256
docker image load -i drone-show-lab.tar
bash scripts/docker_verify.sh
bash scripts/docker_start.sh
```

CPU rendering is default. GPU rendering requires a working host graphics stack and container support; use `SHOW_RENDERER=gpu bash scripts/docker_start.sh` only after those work.

## Physical-flight status

This package still has simulation transports only. Do not connect its simulation commands directly to physical aircraft. A physical Crazyswarm2 adapter, nine radio addresses, calibrated shared positioning, actual LED deck configuration, and supervised flight validation remain outstanding. The supplied collision dimensions are not evidence of hardware flight readiness.

### Guide visibility and sunlight correction

`bash showctl envelopes off` and `bash showctl targets off` save startup settings, even while Gazebo is closed. They do not modify an already running world. Land, close the simulation, then launch again. No directional sunlight is generated; ambient scene light and emissive LEDs remain. For Docker, change host settings, rebuild the image, and launch a new container. The camera request no longer includes the unsupported `duration` field.
