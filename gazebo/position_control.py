"""Pure position-loop math, independent of ROS and Gazebo."""
import math

def command(target, previous, actual, quaternion, dt, spec):
    # Feed-forward plus position correction; saturate in world frame.
    v=[(target[k]-previous[k])/dt+3*(target[k]-actual[k]) for k in range(3)]
    speed=math.hypot(v[0],v[1]);limit=spec['horizontal_m_s']
    if speed>limit:v[0]*=limit/speed;v[1]*=limit/speed
    v[2]=max(-spec['descent_m_s'],min(spec['upward_m_s'],v[2]))
    x,y,z,w=quaternion
    norm=math.sqrt(x*x+y*y+z*z+w*w)
    if not math.isfinite(norm) or norm<1e-6:raise ValueError('Invalid orientation')
    x,y,z,w=(q/norm for q in (x,y,z,w))
    # Full inverse rotation, not just yaw: Gazebo expects body-frame velocity.
    rotation=((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),
              (2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)),
              (2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)))
    body=[sum(rotation[r][c]*v[r] for r in range(3)) for c in range(3)]
    yaw=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
    return body,max(-1.,min(1.,-2*yaw))
