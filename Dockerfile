# Build once, then transfer the saved image to retain exact installed versions.
ARG ROS_IMAGE=ros:jazzy-ros-base-noble
FROM ${ROS_IMAGE}
SHELL ["/bin/bash", "-c"]
ENV DEBIAN_FRONTEND=noninteractive SHOW_RENDERER=software DRONE_INBOX=/data/inbox.sqlite3
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates gnupg lsb-release \
 && curl -fsSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] https://packages.osrfoundation.org/gazebo/ubuntu-stable noble main" > /etc/apt/sources.list.d/gazebo-stable.list \
 && apt-get update && apt-get install -y --no-install-recommends gz-harmonic python3-gz-transport13 python3-gz-msgs10 \
 ros-jazzy-ros-gz ros-jazzy-crazyflie ros-jazzy-crazyflie-interfaces ros-jazzy-crazyflie-description ros-jazzy-rviz2 \
 python3-yaml python3-pip mesa-utils libgl1-mesa-dri util-linux \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
RUN mkdir -p /data /app/versions && source /opt/ros/jazzy/setup.bash \
 && python3 -c 'import rclpy; from gz.transport13 import Node; from gz.msgs10.material_color_pb2 import MaterialColor; from crazyflie_interfaces.msg import FullState' \
 && python3 -m unittest discover -s tests -q \
 && bash scripts/capture_versions.sh /app/versions
EXPOSE 8080
ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash", "run-gazebo-only.sh"]
