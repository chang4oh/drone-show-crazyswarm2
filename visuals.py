"""RViz markers: installed Crazyflie mesh at native scale, targets and wire envelopes."""
import math
from geometry_msgs.msg import Point
from visualization_msgs.msg import Marker, MarkerArray

MESH = 'package://crazyflie_description/urdf/cf2_assembly_with_props.dae'

def scene(node, actual):
    array = MarkerArray()
    stamp = node.get_clock().now().to_msg()
    c = node.show.spec
    def marker(ns, mid, kind, xyz=(0., 0., 0.)):
        m = Marker()
        m.header.frame_id, m.header.stamp = 'world', stamp
        m.ns, m.id, m.type, m.action = ns, mid, kind, Marker.ADD
        m.pose.orientation.w = 1.
        m.pose.position.x, m.pose.position.y, m.pose.position.z = map(float, xyz)
        m.color.r = m.color.g = m.color.b = m.color.a = 1.
        array.markers.append(m)
        return m
    for i, xyz in enumerate(actual or node.show.xyz):
        m = marker('drones', i, Marker.MESH_RESOURCE, xyz)
        m.mesh_resource = MESH
        m.mesh_use_embedded_materials = True
        m.scale.x = m.scale.y = m.scale.z = 1.
        q = node.orientations.get(node.names[i], (0., 0., 0., 1.))
        m.pose.orientation.x, m.pose.orientation.y, m.pose.orientation.z, m.pose.orientation.w = q
        # Small light marker, distinct from the drone's geometry.
        led = marker('lights', i, Marker.SPHERE, (xyz[0], xyz[1], xyz[2] + .02))
        led.scale.x = led.scale.y = led.scale.z = .018
        led.color.r, led.color.g, led.color.b = node.show.light_color if node.show.lights[i] else (.03, .03, .03)
        label = marker('names', i, Marker.TEXT_VIEW_FACING, (xyz[0], xyz[1], xyz[2] + .10))
        label.scale.z, label.text = .055, node.names[i]
        target = marker('display_targets', i, Marker.SPHERE, node.show.home[i])
        target.scale.x = target.scale.y = target.scale.z = .025
        target.color.r, target.color.g, target.color.b, target.color.a = .9, .7, .1, .5
        if not node.show_targets:
            target.action = Marker.DELETE
        wire = marker('envelopes', i, Marker.LINE_LIST)
        wire.scale.x = .004
        wire.color.r, wire.color.g, wire.color.b = (1., .05, .05) if any(i+1 in pair for pair in node.active_pairs) else (.2, .6, .9)
        if not node.show_envelopes:
            wire.action = Marker.DELETE
        else:
            rx, ry, rz = c['envelope_radii_m']
            for plane in range(3):
                for j in range(64):
                    for a in (j * math.tau / 64, (j+1) * math.tau / 64):
                        v = (rx*math.cos(a), ry*math.sin(a), 0.) if plane == 0 else ((rx*math.cos(a), 0., rz*math.sin(a)) if plane == 1 else (0., ry*math.cos(a), rz*math.sin(a)))
                        wire.points.append(Point(x=xyz[0]+v[0], y=xyz[1]+v[1], z=max(0., xyz[2]+v[2])))
    lab = marker('lab', 0, Marker.LINE_LIST)
    lab.scale.x = .008
    lab.color.r, lab.color.g, lab.color.b = .3, .4, .5
    (xl, xh), (yl, yh), (_, zh) = c['bounds']
    for z in (0., .5, c['display_ceiling_m'], zh):
        corners = [(xl, yl), (xh, yl), (xh, yh), (xl, yh)]
        for j in range(4):
            for x, y in (corners[j], corners[(j+1)%4]):
                lab.points.append(Point(x=float(x), y=float(y), z=float(z)))
    for x, y in ((xl, yl), (xh, yl), (xh, yh), (xl, yh)):
        lab.points.extend([Point(x=float(x), y=float(y), z=0.), Point(x=float(x), y=float(y), z=float(zh))])
    grid = marker('lab', 1, Marker.LINE_LIST)
    grid.scale.x = .003
    grid.color.r = grid.color.g = grid.color.b = .25
    for i in range(math.floor((xh-xl)/.5)+1):
        x = xl+i*.5
        grid.points.extend([Point(x=x, y=float(yl), z=0.), Point(x=x, y=float(yh), z=0.)])
    for i in range(math.floor((yh-yl)/.5)+1):
        y = yl+i*.5
        grid.points.extend([Point(x=float(xl), y=y, z=0.), Point(x=float(xh), y=y, z=0.)])
    p = node.show.player
    ch = p.current.text[p.index] if p.current and p.stage == 'character' and node.show.phase == 'SHOW' else '(blank)'
    text = marker('status', 0, Marker.TEXT_VIEW_FACING, (0., yl, zh+.15))
    text.scale.z = .09
    text.text = f'{node.show.phase}{" PAUSED" if node.show.paused else ""} | {ch}\n{node.show.reason}'
    return array
