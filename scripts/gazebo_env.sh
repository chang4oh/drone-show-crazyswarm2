# Use one local-only simulation domain; source this in control/RViz terminals too.
source "$(dirname "${BASH_SOURCE[0]}")/session_env.sh"
export ROS_DOMAIN_ID="${DRONE_ROS_DOMAIN_ID:-81}"
export GZ_PARTITION="drone_show_${UID}_${ROS_DOMAIN_ID}"
export GZ_IP=127.0.0.1
