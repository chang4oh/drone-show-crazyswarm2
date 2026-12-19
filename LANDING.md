# Landing: what was wrong and what changed

The old choreography stopped its reference at `stop_height_m: 0.09`. The Gazebo adapter never reset its armed flags, so motors kept holding a low hover. Its DONE status meant only that the reference reached 9 cm, not that a drone touched the floor.

## Updated Gazebo behavior

1. Return to the initial display orientation/positions.
2. Descend front row to back row, keeping the existing minimum row interval.
3. Slow final descent below 0.10 m to at most 0.05 m/s. The velocity command is also limited near the floor.
4. Use the collision geometry to find the resting origin height: 0.0365 m for the supplied 36.5 mm body with origin at the top and center offset −0.01825 m. The origin should not reach z=0; the bottom of the body should.
5. Aim the final position reference 2 mm below the model's resting origin so the controller continues a gentle descent into floor support instead of asymptotically hovering above it. The floor collision prevents the body passing through the floor in a functioning physics simulation.
6. Require fresh changing odometry timestamps, bottom within 2 mm of the floor, translational speed ≤0.02 m/s, and upright within 5 degrees for one simulated second. Duplicate timestamps do not advance confirmation; feedback gaps reset the dwell.
7. Publish motor enable=false for each confirmed drone, log GROUNDED with its ID, and latch disarm so it cannot automatically rearm. Gazebo's MulticopterVelocityControl disables control and commands zero rotor velocity when enable=false.
8. Advance a row only after all three drones are confirmed. Report DONE only after all nine pass. First-Ctrl+C shutdown also waits for fresh near-ground feedback for another second after DONE.

This is a **simulation ground-pose heuristic**, not a contact sensor or a guarantee of real-world safety. It does not verify rotor-speed feedback. If feedback never meets the criteria, the controller does not declare DONE or blindly cut motors. Check the logs and simulated positions instead of repeatedly forcing shutdown.

`spec.json` stop_height_m remains 0.09 for the separate Crazyswarm ideal simulation adapter. Only Gazebo overrides its landing target using geometry. RViz attached to Gazebo shows Gazebo poses; the ideal backend still has the legacy low-stop behavior.

## Validate on your computer

Use this updated code (rebuild Docker if using it). Start a normal show, send a message, then `bash showctl land` (prefix `docker exec -it drone-show` for Docker). Verify:

- Rows descend front to back; final approach visibly slows.
- Bodies rest on the floor rather than hovering 9 cm above it.
- Console prints GROUNDED for cf1 through cf9, then DONE.
- They stay grounded after motor-disable commands. Check side view for mesh/collision mismatch: the collision box, not the visual mesh, defines contact.
- Repeat with first Ctrl+C during SHOW. Physics must remain running until landing is confirmed.
- Do not treat second Ctrl+C, closing the window, or stopping the container as a landing command.

Offline tests cover hover rejection, timestamp gaps, duplicate feedback, motion/tilt rejection, row gating, final-descent rate, and abort completion gating. No ROS/Gazebo runtime or physical drones were available in the editing environment, so the landing behavior is not yet runtime validated.

## Physical Crazyflies

This project still lacks a physical Crazyswarm2 transport adapter. Do not use Gazebo motor-enable messages on real aircraft. Real deployment needs calibrated world coordinates, correct deck/radio setup, firmware-supported landing and motor-stop commands, verified touchdown detection, and supervised single-drone testing before a nine-drone show. A modeled offset alone is not a reliable physical touchdown detector.

Reference: https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1MulticopterVelocityControl.html
