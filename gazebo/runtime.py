"""ROS-independent recovery, shutdown and LED scheduling policies."""
import math

DEFAULTS = dict(rotation_speed_scale=.6, rotation_ramp_s=3., recovery_timeout_s=8.,
                recovery_resume_m=.15, hard_tracking_error_m=.75, marker_hz=5.)

class Recovery:
    def __init__(self, config):
        self.config=config;self.since=None
    def update(self, error, now, tolerance):
        if error >= self.config['hard_tracking_error_m']:
            return 'abort'
        if self.since is None:
            if error <= tolerance:return 'run'
            self.since=now
        if error <= self.config['recovery_resume_m']:
            self.since=None
            return 'run'
        if now-self.since >= self.config['recovery_timeout_s']:return 'abort'
        return 'hold'

class StopRequest:
    def __init__(self):
        self.count=0;self.handled=False
    def signal(self, *_):
        self.count+=1
    def action(self, phase):
        if self.count>=2:return 'exit'
        if not self.count:return 'none'
        if phase in ('READY','DONE'):return 'exit'
        if not self.handled:
            self.handled=True
            if phase in ('TAKEOFF','SHOW'):return 'land'
        return 'wait'

def load_config(path):
    import json
    config=DEFAULTS.copy()
    if path.is_file():config.update(json.loads(path.read_text()))
    for key,value in config.items():
        if key not in DEFAULTS or type(value) not in (int,float) or not math.isfinite(value) or value<=0:
            raise ValueError('Invalid Gazebo setting: '+key)
    if config['rotation_speed_scale']>1:raise ValueError('rotation_speed_scale must be <= 1')
    if config['recovery_resume_m']>=.25:raise ValueError('recovery_resume_m must be < .25')
    return config

class LedSchedule:
    """Publish changes once, plus a 1 Hz refresh for late subscribers."""
    def __init__(self):
        self.last=None;self.sent=-math.inf
    def changes(self, pattern, now):
        refresh=now-self.sent>=1
        items=[(i,on) for i,on in enumerate(pattern) if refresh or self.last is None or on!=self.last[i]]
        if items:self.last=tuple(pattern);self.sent=now
        return items
