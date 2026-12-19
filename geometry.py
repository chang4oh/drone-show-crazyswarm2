"""Body-frame collision center from Lighthouse-frame origin, quaternion xyzw."""
import math

def collision_center(position,quaternion,offset=(0,0,-.01825)):
    if len(position)!=3 or len(quaternion)!=4 or len(offset)!=3:raise ValueError('Invalid pose dimensions')
    if not all(math.isfinite(v) for v in (*position,*quaternion,*offset)):raise ValueError('Non-finite pose')
    norm=math.sqrt(sum(v*v for v in quaternion))
    if norm<1e-12:raise ValueError('Zero quaternion')
    x,y,z,w=(v/norm for v in quaternion);a,b,c=offset
    rotated=((1-2*(y*y+z*z))*a+2*(x*y-z*w)*b+2*(x*z+y*w)*c,
             2*(x*y+z*w)*a+(1-2*(x*x+z*z))*b+2*(y*z-x*w)*c,
             2*(x*z-y*w)*a+2*(y*z+x*w)*b+(1-2*(x*x+y*y))*c)
    return tuple(p+r for p,r in zip(position,rotated))
