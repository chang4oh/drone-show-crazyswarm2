"""Deterministic simulation choreography and monitoring, in metres and seconds."""
import json
import math
from pathlib import Path


def load_spec(path):
    c = json.loads(Path(path).read_text())
    ranges = {'spacing': (.6, 1), 'baseline': (.5, 2), 'tilt_deg': (0, 40), 'rotation_deg_s': (0, 60), 'horizontal_m_s': (.001, 1), 'upward_m_s': (.001, .5), 'descent_m_s': (.001, .2), 'row_interval_s': (5, 60), 'stop_height_m': (0, .099), 'pose_timeout_s': (.1, 5), 'tracking_tolerance_m': (.01, 1), 'tracking_grace_s': (0, 5), 'display_ceiling_m': (.5, 2)}
    for key, (lo, hi) in ranges.items():
        v = c[key]
        if type(v) not in (float, int) or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError('Invalid specification: ' + key)
    if len(c['bounds']) != 3 or any(len(b) != 2 or not all(math.isfinite(v) for v in b) or b[0] >= b[1] for b in c['bounds']):
        raise ValueError('Invalid lab bounds')
    if len(c['envelope_radii_m']) != 3 or any(not math.isfinite(r) or r <= 0 for r in c['envelope_radii_m']):
        raise ValueError('Invalid envelope radii')
    if any(type(c[k]) is not bool for k in ('show_envelopes', 'show_targets')):
        raise ValueError('Display toggles must be true or false')
    return c

class Show:
    def __init__(self, player, spec):
        self.player, self.spec = player, spec
        s = spec['spacing']
        self.home = [((i % 3 - 1) * s, (i // 3 - 1) * s, spec['baseline'] + (i // 3) * s * math.tan(math.radians(spec['tilt_deg']))) for i in range(9)]
        self.xyz = [(x, y, 0.) for x, y, z in self.home]
        self.omega = min(math.radians(spec['rotation_deg_s']), spec['horizontal_m_s'] / math.hypot(s, s))
        # A rotation sweeps the corners through this radius, even between sampled points.
        radius = math.hypot(s, s)
        for low, high in spec['bounds'][:2]:
            if low > -radius or high < radius:
                raise ValueError('Rotating formation exceeds lab bounds')
        if any(p[2] > spec['display_ceiling_m'] for p in self.home):
            raise ValueError('Formation centers exceed display ceiling')
        if overlaps(self.home, spec['envelope_radii_m']):
            raise ValueError('Initial display has overlapping envelopes')
        self.angle = self.elapsed = self.row_time = 0.
        self.row = 0
        self.phase = 'READY'
        self.reason = ''
        self.paused = False
        self.land_requested = False
        self.rotation_enabled = True
        # Gazebo overrides these with a floor target and feedback gate.
        self.landing_height = spec['stop_height_m']
        self.landing_gate = None
        self.final_descent_m_s = spec['descent_m_s']

    @property
    def lights(self):
        return self.player.pattern if self.phase == 'SHOW' else (False,) * 9

    @property
    def light_color(self):
        from inbox import COLORS, DEFAULT_COLOR
        return COLORS.get(self.player.current.color,DEFAULT_COLOR) if self.player.current else DEFAULT_COLOR

    def start(self):
        if self.phase != 'READY':
            raise ValueError('Start requires READY; restart server and controller for a new show')
        self.phase = 'TAKEOFF'

    def land(self):
        if self.phase not in ('TAKEOFF', 'SHOW'):
            raise ValueError('Land requires TAKEOFF or SHOW')
        self.paused = False
        self.land_requested = True
        self.player.stop()
        if self.phase == 'SHOW':
            self.phase = 'RETURN'
        # During takeoff, finish vertical entry before returning and landing in row order.

    def abort(self, reason='operator abort'):
        if self.phase in ('DONE', 'ABORT'):
            return
        self.player.stop()
        self.phase, self.reason, self.paused = 'ABORT', reason, False

    def tick(self, dt):
        if not math.isfinite(dt) or dt < 0:
            raise ValueError('Invalid dt')
        if self.paused:
            return self.xyz
        c = self.spec
        if self.phase == 'TAKEOFF':
            old = self.elapsed
            self.elapsed += dt
            self.xyz = [(x, y, min(self.home[i][2], z + c['upward_m_s'] * max(0, self.elapsed - max(old, (2 - i // 3) * c['row_interval_s'])))) for i, (x, y, z) in enumerate(self.xyz)]
            if all(abs(p[2] - h[2]) < 1e-9 for p, h in zip(self.xyz, self.home)):
                self.phase = 'RETURN' if self.land_requested else 'SHOW'
                if self.phase == 'SHOW':
                    self.player.start()
        elif self.phase in ('SHOW', 'RETURN'):
            if self.phase == 'SHOW':
                if self.rotation_enabled:
                    self.angle = (self.angle + self.omega * dt) % (2 * math.pi)
                self.player.advance(dt)
            else:
                target = 0 if self.angle < 1e-9 else 2 * math.pi
                speed = min(math.pi / 3, c['horizontal_m_s'] / math.hypot(c['spacing'], c['spacing']))
                self.angle = min(target, self.angle + speed * dt)
                if abs(self.angle - target) < 1e-9:
                    self.angle, self.phase = 0., 'LANDING'
            a = self.angle
            self.xyz = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z) for x, y, z in self.home]
        elif self.phase == 'LANDING':
            self.row_time += dt
            self.xyz = [(x, y, self.descend(z, dt) if i // 3 == self.row else z) for i, (x, y, z) in enumerate(self.xyz)]
            if all(self.xyz[i][2] <= self.landing_height + 1e-7 for i in range(self.row * 3, self.row * 3 + 3)) and (self.row_time >= c['row_interval_s'] or self.row == 2) and (self.landing_gate is None or all(self.landing_gate(i) for i in range(self.row * 3, self.row * 3 + 3))):
                self.row += 1
                self.row_time = 0
                if self.row == 3:
                    self.phase = 'DONE'
        elif self.phase == 'ABORT':
            self.xyz = [(x, y, self.descend(z, dt)) if z > self.landing_height else (x, y, z) for x, y, z in self.xyz]
            if all(z <= self.landing_height + 1e-7 for x, y, z in self.xyz) and (self.landing_gate is None or all(self.landing_gate(i) for i in range(9))):
                self.phase = 'DONE'
        return self.xyz

    def descend(self, z, dt):
        # Split at 0.10 m so a long step cannot bypass the slow final approach.
        fast = min(dt, max(0., z - .10) / self.spec['descent_m_s'])
        return max(self.landing_height, z - fast * self.spec['descent_m_s'] - (dt - fast) * self.final_descent_m_s)

def overlaps(xyz, radii):
    return [(j + 1, i + 1) for i, p in enumerate(xyz) for j in range(i) if sum(((p[k] - xyz[j][k]) / (2 * radii[k])) ** 2 for k in range(3)) <= 1]

def monitor(actual, target, spec):
    if len(actual) != 9 or any(len(p) != 3 or not all(math.isfinite(v) for v in p) for p in actual):
        return 'invalid position feedback'
    for i, (p, q) in enumerate(zip(actual, target)):
        if any(p[k] < lo - .02 or p[k] > (spec['display_ceiling_m'] if k == 2 else hi) for k, (lo, hi) in enumerate(spec['bounds'])):
            return f'position bounds cf{i+1}'
        if math.dist(p, q) > spec['tracking_tolerance_m']:
            return f'tracking error cf{i+1}'
    return None
