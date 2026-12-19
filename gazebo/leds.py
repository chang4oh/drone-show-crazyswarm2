"""Persistent Gazebo material-color publisher; no CLI processes or services."""
from gazebo.runtime import LedSchedule

class Lights:
    def __init__(self):
        try:
            from gz.transport13 import Node
            from gz.msgs10.material_color_pb2 import MaterialColor
        except ImportError as error:
            raise RuntimeError(
                'Gazebo Python bindings missing. With ROS sourced, install '
                'python3-gz-transport13 and python3-gz-msgs10 from the Gazebo Harmonic '
                'repository, then retry. LED subprocess fallback has been removed.'
            ) from error
        self.node=Node();self.kind=MaterialColor
        self.publisher=self.node.advertise('/world/drone_lab/material_color',MaterialColor)
        self.schedule=LedSchedule()
    def send(self, pattern, now, color=(0.,.95,1.)):
        pattern=tuple(color if on else None for on in pattern)
        for i,on in self.schedule.changes(pattern,now):
            msg=self.kind();msg.entity.name=f'cf{i+1}::cf{i+1}_body::led'
            msg.entity.type=4 # gz.msgs.Entity.VISUAL
            for field in ('ambient','diffuse','emissive'):
                c=getattr(msg,field);c.r,c.g,c.b=(on if on else (.03,.03,.03));c.a=1.
            if not self.publisher.publish(msg):
                self.schedule.last=None
                return False
        return True
