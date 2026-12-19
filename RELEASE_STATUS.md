# Release status · 2026-11-10

## Implemented and offline-tested
- Shared, newest-first API history displayed chronologically in a scrollable chat; any new submission scrolls to the bottom.
- Name and unique ROYGIV color selection, six expiring sessions, durable SQLite history, historical name/color snapshots, per-session submission interval.
- Live controller/current-message/pending-submission/settings telemetry. The next list shows pending submissions; it is not a complete prediction of the retained-message repeat loop.
- Vercel server-side HTTPS proxy limited to messaging and read-only status, backend secret, bounded timeout, offline error, no exposed flight command endpoints.
- Generated dark scene, visual lab walls, larger simulated LED, configurable dimensions and collision offset. Body-frame offset rotation utility is tested.
- Compact command card: COMMANDS.md.

## Implemented but runtime validation pending
- Gazebo guide transparency service and three camera preset service requests. Requires the corresponding world/GUI services.
- Appearance/collision changes in an actual Gazebo run. The DAE rendering mesh and illustrative inertia are not certified as matching the physical deck stack.
- Auto-scroll is implemented in the UI; no browser automation or two-phone test was run in this environment.
- Vercel deployment, authenticated HTTPS tunnel, actual GPU/CPU performance, Docker build and separate-computer test.

## Not complete
- Physical Crazyflie transport and safety integration. The existing show is simulation-only. Geometry information alone does not establish a hardware controller.
- Gazebo window keyboard bindings 1/2/3 (terminal camera commands are included).
- Live dark-room switching (appearance changes apply at the next launch).

48 Python tests and 4 Node tests pass locally. ROS, Gazebo, Docker, hardware and a connected Vercel deployment are unavailable in this execution environment. No successful full-show or physical flight test is claimed.

## Latest patch
- 100 ms character blanking within the existing character period, including repeated letters and message repeats.
- No preloaded messages; existing durable user submissions are preserved.
- Bundled GUI configuration explicitly loads Camera Tracking; showctl sets the matching partition, with Docker-specific instructions.
- RViz marker publication responds immediately to LED transitions rather than waiting for the normal 5 Hz position update.
- New showctl wrapper and rewritten online-chat lab setup.
- Camera runtime and browser/network validation still require the user environment.

## Guide correction
Gazebo Harmonic VisualCmd does not apply the transparency field used previously. That live visibility implementation is withdrawn. Envelope and target commands now persist next-launch settings and explicitly require restart. Directional sunlight removed. Camera duration field removed for gz.msgs.GUICamera compatibility. No live visibility claim is made.

## Landing and transfer update

Gazebo now uses a geometry-based slow final descent and ground-pose dwell before motor-disable and DONE. See LANDING.md. TRANSFER.md gives the ordered Docker/permanent-tunnel migration procedure. No live Gazebo, Docker build, second-computer, or physical-aircraft validation was possible here.

Current offline validation: 55 Python tests and 4 Node proxy tests pass. The Docker verification shell now stops on the first failed command.
