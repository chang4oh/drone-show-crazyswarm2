# Move the show to another computer — commands in order

This guide transfers the **Gazebo simulation and online chat**, not physical flight. The public website stays at https://crazyswarm2demo.vercel.app. The permanent backend stays at https://lab-api.autonomycodelabs.com. You do not need a new Vercel project or domain.

Use one ground computer at a time. The machines have separate local SQLite databases; simultaneous tunnel connectors can send visitors to different chat histories. The Cloudflare tunnel token and LAB_API_TOKEN are different secrets. Never put either into the project ZIP, GitHub, or the browser.

## 1. Old computer: install this update and build a transferable image

Land and close the simulation first. Stop any standalone web server with Ctrl+C. Put the downloaded updated ZIP in `~/Downloads/drone-show-crazyswarm2.zip`. Back up the existing project before extracting:

```bash
cd ~
cp -a drone-show-crazyswarm2 "drone-show-backup-$(date +%Y%m%d-%H%M%S)"
unzip -o ~/Downloads/drone-show-crazyswarm2.zip -d ~
cd ~/drone-show-crazyswarm2
docker build -t drone-show:lab .
bash scripts/docker_verify.sh
bash scripts/capture_versions.sh
docker image save drone-show:lab -o drone-show-lab.tar
sha256sum drone-show-lab.tar > drone-show-lab.tar.sha256
```

If Windows downloaded the ZIP, copy it from the actual Windows Downloads folder to `~/Downloads` first. Do not use an old image tar: it does not contain this update. Build and verify must succeed before proceeding. An image preserves its installed versions; rebuilding later can pick up newer packages.

Copy the entire `drone-show-crazyswarm2` folder, including the image tar and checksum, onto the new computer's home directory using a USB drive or your normal file-transfer tool. This may be several gigabytes. Copy `data/` only if you want to migrate chat history; stop its web server before copying the database. Keep backups private.

## 2. New computer: prerequisites and image load

Use a 64-bit x86 Ubuntu desktop (24.04 recommended) or Ubuntu under WSL with working graphical apps. Docker must already be installed and `docker info` must succeed. For Docker Desktop, enable integration with this Ubuntu distribution. For native Ubuntu, have the lab administrator install Docker Engine and grant your user Docker access. Do not mix competing Docker installations.

```bash
cd ~/drone-show-crazyswarm2
docker info
sha256sum -c drone-show-lab.tar.sha256
docker image load -i drone-show-lab.tar
bash scripts/docker_verify.sh
```

The checksum must say OK and verification must succeed. The image supplies Robot Operating System 2 (ROS 2) Jazzy, Gazebo Harmonic and Python dependencies. The host supplies the display and graphics drivers. Native Linux desktop authentication may require XAUTHORITY; do not disable display security with `xhost +`. Headless computers need a separately configured display.

## 3. New computer, terminal 1: secret and simulation

Run this line alone. Paste the **existing LAB_API_TOKEN from your Vercel project**, then press Enter. The terminal intentionally hides the input.

```bash
read -rsp "Paste existing LAB_API_TOKEN: " LAB_API_TOKEN
```

Now run these in that SAME terminal:

```bash
echo
export LAB_API_TOKEN
cd ~/drone-show-crazyswarm2
bash scripts/docker_start.sh
```

Central processing unit (CPU) rendering is the default. Keep the terminal open and wait for READY. The launcher starts the web server itself. Do not also start `showctl web` or another simulation. If you get `web exited (1)`, check the current run's web.log; another server on 8080 is a likely cause.

For a later GPU launch, after the host driver and NVIDIA Container Toolkit have been configured and checked by the administrator:

```bash
SHOW_RENDERER=gpu bash scripts/docker_start.sh
```

Return to CPU rendering:

```bash
SHOW_RENDERER=software bash scripts/docker_start.sh
```

Stop the existing simulation before switching. Docker does not repair a broken host graphics driver.

## 4. New computer, terminal 2: local check

```bash
curl -i http://127.0.0.1:8080/api/status
```

Expected: `401 Unauthorized` because this test has no secret. A 200 here means the server is not enforcing the expected token: stop it and repeat step 3 with a nonempty exported token. Connection refused means the server is not running or its port was not published.

## 5. Move the permanent Cloudflare connector

First stop the old computer's connector so it cannot route requests to the old database. On your current Windows computer, run this in **PowerShell as Administrator**:

```powershell
Stop-Service Cloudflared
```

If leaving that computer powered on after migration, prevent an automatic restart until you want to move back:

```powershell
Set-Service Cloudflared -StartupType Manual
```

These commands affect the installed Cloudflared service. Stop any separate quick-tunnel terminal too. Do not alter the main website's DNS records.

In the Cloudflare dashboard, open the **existing tunnel** for lab-api, then its setup/install connector section. Copy its tunnel token privately. Do not create a new tunnel or change its route. The route must remain:

| Field | Value |
|---|---|
| Hostname | lab-api.autonomycodelabs.com |
| Service URL | http://127.0.0.1:8080 |
| Path | Empty |

The following method runs the connector in Docker on the new Ubuntu Docker Engine host. On Docker Desktop, host networking must be enabled first (Settings → Resources → Network); otherwise use Cloudflare's operating-system-specific connector install instructions and confirm that its host can reach port 8080. Do not use an ordinary bridge-network connector with localhost:8080: that points inside the connector container.

In new-computer terminal 2, run this line alone, paste the **Cloudflare tunnel token**, then Enter:

```bash
read -rsp "Paste Cloudflare TUNNEL token (not LAB_API_TOKEN): " TUNNEL_TOKEN
```

Then:

```bash
echo
export TUNNEL_TOKEN
docker run -d --name drone-show-tunnel --restart unless-stopped --network host -e TUNNEL_TOKEN cloudflare/cloudflared:latest tunnel --no-autoupdate run
unset TUNNEL_TOKEN
docker logs --tail 30 drone-show-tunnel
```

Wait for `Registered tunnel connection` / Healthy in Cloudflare. Docker administrators can inspect container environment secrets; use a trusted lab host. Subsequent restarts need only `docker start drone-show-tunnel`; do not repeat `docker run` with the same name. To move away from this computer, run `docker stop drone-show-tunnel` before starting the other connector. The restart policy does not override a manual stop until the container is restarted.

## 6. Verify the public route and website

```bash
curl -i https://lab-api.autonomycodelabs.com/api/status
```

Expected: 401 Unauthorized. A 502 means Cloudflare cannot reach the local HTTP server. A Porkbun redirect means a stale Domain Name System (DNS) lookup or wrong record; do not hard-code a Cloudflare IP into normal startup.

Vercel Production settings remain:

```text
LAB_API_URL=https://lab-api.autonomycodelabs.com
LAB_API_TOKEN=<same secret used in step 3>
```

No redeploy is required merely for changing computers if those values stay the same. If you change them, redeploy through Vercel Deployments → Redeploy, or from the linked project using `npx vercel --prod`.

Open https://crazyswarm2demo.vercel.app. Join with a name/color and submit text. Confirm shared history and show status, then confirm MESSAGE START in the simulation console. “Show offline” means telemetry is missing; “Connection lost” means the website cannot fetch the backend.

## 7. Start, inspect and land (terminal 2)

```bash
docker exec -it drone-show bash showctl status
docker exec -it drone-show bash showctl start
docker exec -it drone-show bash showctl view 1
docker exec -it drone-show bash showctl rotation off
```

To land:

```bash
docker exec -it drone-show bash showctl land
```

Wait for GROUNDED cf1 through cf9 and DONE, then press Ctrl+C in terminal 1 to close. First Ctrl+C while flying requests landing; second force-closes. See LANDING.md for the simulation-only landing gate and acceptance checks. Do not stop Docker or Gazebo while validating descent.

Optional ROS Visualization (RViz) alongside Gazebo:

```bash
docker exec -it drone-show bash scripts/run_window.sh rviz
```

For native Ubuntu with all project dependencies already installed, use `bash showctl sim cpu` in step 3 and omit `docker exec -it drone-show` from controls. The same secret, permanent route and one-server rule apply. Do not run native and container simulations together.

## Sources and validation limits

- Cloudflare setup: https://developers.cloudflare.com/tunnel/get-started/
- Cloudflare tunnel tokens: https://developers.cloudflare.com/tunnel/reference/tunnel-tokens/
- Cloudflare replicas: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/tunnel-availability/deploy-replicas/
- Docker host networking: https://docs.docker.com/engine/network/drivers/host/

The image build, graphical display, target-computer networking and full Gazebo landing must be validated on that computer. Offline tests do not establish physical flight readiness.
