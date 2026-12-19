# Project completion checklist

Target: Friday, November 13, 2026. Implementation and local test status are recorded below. Hardware-dependent acceptance remains open.

## Server-user messaging
- [x] Create a phone-accessible text submission page.
- [x] Connect phones to the ground computer through an application programming interface (API); use WebSocket if live status is needed.
- [x] Validate text length, supported glyphs and empty messages; reject invalid submissions with a clear response.
- [x] Forward accepted messages to the existing display queue, starting after the current message completes.
- [x] Assign up to six concurrent users distinct colors: red, orange, yellow, green, indigo, violet (ROYGIV).
- [x] Carry user/color identity through queue storage, playback and Gazebo/RViz light updates.
- [x] Define color-slot release/reconnection behavior and reject a seventh simultaneous user clearly.
- [x] Test six-user HTTP submission, queue ordering, color metadata, session expiry/reconnect and Gazebo color publication offline.
- [ ] Verify actual phones and visible colors in live Gazebo/RViz.

## Docker transfer to lab
- [x] Provide capture_versions.sh to record Ubuntu, ROS 2 (Robot Operating System 2), Gazebo, Crazyswarm2, firmware, Python and package versions, including source commit IDs where available.
- [x] Create a Dockerfile and reproducible dependency records for the simulator and web server.
- [x] Document build, image save/load, project/configuration mounts and startup commands in Windows Subsystem for Linux (WSL).
- [x] Document phone network access, ROS discovery and GUI display setup.
- [x] Document CPU default and optional GPU launch settings; GPU drivers remain host-dependent.
- [ ] Build and test the Docker image on a second computer: launch, READY, phone submission, colored playback, rotation toggle and Ctrl+C landing.
- [ ] Run version capture on the ground computer and record second-computer results before lab testing.

Physical Crazyflie integration is a separate validation task: simulator success does not establish radio, positioning or physical-flight readiness.
