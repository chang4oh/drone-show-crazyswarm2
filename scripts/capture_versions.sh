#!/usr/bin/env bash
set -e
out="${1:-versions}"
mkdir -p "$out"
cp /etc/os-release "$out/os-release.txt"
uname -a > "$out/kernel.txt"
python3 --version > "$out/python.txt" 2>&1
python3 -m pip freeze --all > "$out/pip-freeze.txt" 2> "$out/pip-errors.txt" || true
dpkg-query -W -f='${binary:Package}\t${Version}\n' > "$out/apt-packages.tsv"
if command -v ros2 >/dev/null; then ros2 pkg list > "$out/ros-packages.txt"; fi
if command -v gz >/dev/null; then gz sim --versions > "$out/gazebo.txt" 2>&1 || true; fi
for repo in "$HOME/crazyflie-firmware" "$HOME/crazyswarm2_ws/src/crazyswarm2"; do
 if [[ -d "$repo/.git" ]]; then
  name=$(basename "$repo")
  git -C "$repo" rev-parse HEAD > "$out/$name-commit.txt"
  git -C "$repo" diff > "$out/$name-local.patch"
 fi
done
python3 - "$out" <<'PY'
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent if '__file__' not in globals() else Path.cwd()
items={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('.').rglob('*') if p.is_file() and p.suffix in ('.py','.json','.yaml','.sh','.html') and not any(x in ('data','versions','__pycache__') or x.startswith('run-') for x in p.parts)}
(Path(sys.argv[1])/'source-sha256.json').write_text(json.dumps(items,indent=2))
PY
printf 'Version records saved in %s\n' "$out"
