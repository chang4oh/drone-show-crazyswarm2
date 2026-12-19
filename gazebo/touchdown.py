"""Simulation-only ground-pose confirmation; not a hardware contact detector."""
import math
from geometry import collision_center

class Touchdown:
    def __init__(self, dimensions, offset, count=9):
        self.dimensions, self.offset = dimensions, offset
        self.height = dimensions[2] / 2 - offset[2]
        self.previous = [None] * count
        self.since = [None] * count
        self.grounded = [False] * count

    def update(self, i, position, quaternion, stamp, eligible):
        if self.grounded[i]:
            return True  # Latched: never automatically rearm a landed drone.
        previous = self.previous[i]
        if previous is not None and stamp == previous[1]:
            return False  # No new feedback: do not count this callback as a sample.
        self.previous[i] = (position, stamp)
        if not eligible or previous is None or stamp <= previous[1] or stamp - previous[1] > .5:
            self.since[i] = None
            return False
        norm = math.sqrt(sum(q*q for q in quaternion))
        if not math.isfinite(norm) or norm < 1e-9:
            self.since[i] = None
            return False
        x, y, z, w = (q / norm for q in quaternion)
        rz = (2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y))
        bottom = collision_center(position, quaternion, self.offset)[2] - sum(abs(a)*b/2 for a,b in zip(rz,self.dimensions))
        speed = math.dist(position, previous[0]) / (stamp - previous[1])
        stable = all(math.isfinite(v) for v in (*position,*quaternion)) and abs(bottom) <= .002 and speed <= .02 and rz[2] >= math.cos(math.radians(5))
        if not stable:
            self.since[i] = None
        elif self.since[i] is None:
            self.since[i] = stamp
        elif stamp - self.since[i] >= 1.:
            self.grounded[i] = True
        return self.grounded[i]
