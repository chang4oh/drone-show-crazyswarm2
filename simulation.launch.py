"""Dedicated simulation launch: does not modify /opt/ros or start radio hardware."""
from pathlib import Path
import yaml
import json
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    here=Path(__file__).resolve().parent
    share=Path(get_package_share_directory('crazyflie'))
    params=yaml.safe_load((share/'config/server.yaml').read_text())['/crazyflie_server']['ros__parameters']
    # First milestone: Crazyswarm2's ideal tracking backend (no rigid-body physics).
    params['sim']['backend']='none';params['sim']['controller']='none';params['sim']['max_dt']=.1
    for name,entry in params['sim']['visualizations'].items():entry['enabled']=name=='rviz'
    params['robot_description']=(Path(get_package_share_directory('crazyflie_description'))/'urdf/crazyflie_description.urdf').read_text()
    robots=yaml.safe_load((here/'crazyflies.yaml').read_text())
    spacing=json.loads((here/'spec.json').read_text())['spacing']
    for i in range(9):
        robots['robots'][f'cf{i+1}']['initial_position']=[(i%3-1)*spacing,(i//3-1)*spacing,0.]
    return LaunchDescription([Node(package='crazyflie_sim',executable='crazyflie_server',name='crazyflie_server',output='screen',parameters=[robots,params])])
