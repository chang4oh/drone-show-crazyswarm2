For the new powered nine-drone show, see ../GPU_AND_FULL_SHOW.md. The older examples below remain static/gravity learning demos.

# Gazebo: lab preview and gravity/contact introduction

This folder is a separate learning example, not a Gazebo port of the flight show. The ROS show still targets Crazyswarm2's ideal backend. No motor model, attitude controller or Gazebo-to-show adapter is implemented here.

For your Ubuntu 24.04 / ROS 2 Jazzy setup, use Gazebo Harmonic. Install in that Ubuntu distribution:
```bash
sudo apt update
sudo apt install ros-jazzy-ros-gz
source /opt/ros/jazzy/setup.bash
cd ~/drone-show-crazyswarm2
python3 gazebo/make_world.py --output gazebo/lab.sdf
gz sim gazebo/lab.sdf
```
The preview displays nine native-scale Crazyflie meshes in the ground grid. They are static, so they do not fall or fly. Use the Gazebo mouse camera controls to inspect the scene. The generated world uses the installed mesh's absolute path; regenerate after moving to another machine.

To see physical gravity and ground contact with ONE drone:
```bash
python3 gazebo/make_world.py --drop-test --output gazebo/drop.sdf
gz sim -r gazebo/drop.sdf
```
The drone starts at 1 m and falls. This demonstrates the distinction between a visual mesh, a collision shape, and an inertial model. The 29 g body uses an approximate box collision shape and approximate inertia: it is not a calibrated flight model. The conservative show envelope is not a physical collision shape.

Do not launch show.py for this demo. Keep Crazyswarm2 stopped while learning this separate setup to avoid confusing the simulations.

Powered-flight integration is a next stage: choose a validated Crazyflie motor/airframe model, add thrust/torque and attitude control, connect ROS command and position feedback, verify one drone's takeoff/hover/landing, then scale to nine. A ROS bridge alone does not turn position setpoints into motor forces.

Reference documentation:
- https://gazebosim.org/docs/harmonic/ros_installation/
- https://gazebosim.org/docs/harmonic/building_robot/

The generated XML was checked locally; Gazebo was not installed or run in the development environment.
