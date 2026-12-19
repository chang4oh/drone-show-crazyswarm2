#!/usr/bin/env bash
# For WSLg or a Linux desktop with an accessible X11 socket. No host-wide xhost change.
set -e
cd "$(dirname "$0")/.."
image="${DRONE_IMAGE:-drone-show:lab}"
mode="${SHOW_RENDERER:-software}"
mkdir -p data
args=(--rm -it --name drone-show -p 8080:8080 -e "DISPLAY=${DISPLAY:-:0}" -e "SHOW_RENDERER=$mode" -e DRONE_INBOX=/data/inbox.sqlite3 -v "$PWD/data:/data" -v /tmp/.X11-unix:/tmp/.X11-unix:rw)
if [[ -n "${LAB_API_TOKEN:-}" ]]; then args+=(-e LAB_API_TOKEN); fi
if [[ -n "${XAUTHORITY:-}" && -f "$XAUTHORITY" ]]; then args+=(-v "$XAUTHORITY:/tmp/show.xauth:ro" -e XAUTHORITY=/tmp/show.xauth); fi
if [[ -d /mnt/wslg ]]; then
 args+=(-v /mnt/wslg:/mnt/wslg -e "XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/mnt/wslg/runtime-dir}" -e "WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-0}")
 if [[ "$mode" != software ]]; then args+=(--device /dev/dxg -v /usr/lib/wsl:/usr/lib/wsl:ro -e LD_LIBRARY_PATH=/usr/lib/wsl/lib); fi
elif [[ "$mode" != software ]]; then
 # Native NVIDIA host needs NVIDIA Container Toolkit configured by the administrator.
 args+=(--gpus all -e NVIDIA_DRIVER_CAPABILITIES=graphics,utility,display)
fi
exec docker run "${args[@]}" "$image"
