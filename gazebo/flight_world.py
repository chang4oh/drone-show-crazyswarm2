#!/usr/bin/env python3
"""Generate a Gazebo Harmonic powered 9-drone world and ROS bridge config.
Dynamics are an illustrative CF-sized model, not identified firmware dynamics.
"""
import math
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from trajectory import load_spec
from gazebo.make_world import build_world

def add(parent, tag, text=None, **attrs):
    e=ET.SubElement(parent,tag,attrs)
    if text is not None:e.text=str(text)
    return e

def plugin(model, suffix, name, values):
    p=add(model,'plugin',filename='gz-sim-'+suffix+'-system',name='gz::sim::systems::'+name)
    for k,v in values.items():add(p,k,v)
    return p

def flight_world(mesh,spec,wire_uri=None):
    root=ET.fromstring(build_world(mesh,spec));world=root.find('world')
    appearance=json.loads((Path(__file__).resolve().parents[1]/'appearance.json').read_text())
    for i in range(1,10):
        name=f'cf{i}';model=world.find(f"model[@name='{name}']")
        model.find('static').text='false'
        body=model.find('link');body.set('name',name+'_body')
        if wire_uri and spec['show_envelopes']:
            wire=add(body,'visual',name='envelope');add(wire,'cast_shadows','false')
            add(add(add(wire,'geometry'),'mesh'),'uri',wire_uri)
            mat=add(wire,'material');add(mat,'diffuse','.12 .45 .62 1');add(mat,'ambient','.10 .28 .38 1')
        if spec['show_targets']:
            # Gold targets mark home positions; independent visuals exert no forces.
            row,col=divmod(i-1,3);spacing=spec['spacing']
            target=add(world,'model',name=name+'_target');add(target,'static','true')
            height=spec['baseline']+row*spacing*math.tan(math.radians(spec['tilt_deg']))
            add(target,'pose',f'{(col-1)*spacing} {(row-1)*spacing} {height} 0 0 0')
            visual=add(add(target,'link',name=name+'_target_link'),'visual',name='dot');add(visual,'cast_shadows','false')
            add(add(add(visual,'geometry'),'sphere'),'radius',.0125)
            mat=add(visual,'material');add(mat,'diffuse','.9 .7 .1 1');add(mat,'emissive','.4 .25 .03 1')
        body.find('inertial/mass').text='.0282'
        # Total mass including four rotors: 29 g; approximate inertia.
        for k,v in [('ixx',1.4e-5),('iyy',1.4e-5),('izz',2.2e-5)]:body.find('inertial/inertia/'+k).text=str(v)
        led=add(body,'visual',name='led');add(led,'pose','0 0 .025 0 0 0')
        add(add(add(led,'geometry'),'sphere'),'radius',appearance['led_radius_m'])
        material=add(led,'material')
        for k in ('ambient','diffuse','emissive'):add(material,k,'.03 .03 .03 1')
        controller=plugin(model,'multicopter-control','MulticopterVelocityControl',{
            'robotNamespace':name,'commandSubTopic':'cmd_vel','enableSubTopic':'enable','comLinkName':name+'_body',
            'velocityGain':'.116 .116 .174','attitudeGain':'.006 .006 .003','angularRateGain':'.0005 .0005 .0004',
            'maximumLinearAcceleration':'3 3 3','maximumLinearVelocity':'1 1 .5','maximumAngularVelocity':'0 0 1.0472'})
        config=add(controller,'rotorConfiguration')
        for j,(x,y,direction) in enumerate(((.0325,.0325,1),(-.0325,-.0325,1),(.0325,-.0325,-1),(-.0325,.0325,-1))):
            rn=f'{name}_rotor_{j}';jn=rn+'_joint'
            rotor=add(model,'link',name=rn);add(rotor,'pose',f'{x} {y} 0 0 0 0')
            inertia=add(rotor,'inertial');add(inertia,'mass',.0002);tensor=add(inertia,'inertia')
            for k,v in [('ixx',1e-8),('iyy',1e-8),('izz',2e-8),('ixy',0),('ixz',0),('iyz',0)]:add(tensor,k,v)
            joint=add(model,'joint',name=jn,type='revolute');add(joint,'parent',name+'_body');add(joint,'child',rn)
            axis=add(joint,'axis');add(axis,'xyz','0 0 1');limit=add(axis,'limit');add(limit,'lower',-1e16);add(limit,'upper',1e16)
            plugin(model,'multicopter-motor-model','MulticopterMotorModel',{
                'robotNamespace':name,'jointName':jn,'linkName':rn,'turningDirection':'ccw' if direction==1 else 'cw',
                'timeConstantUp':.0125,'timeConstantDown':.025,'maxRotVelocity':3000,'motorConstant':2e-8,
                'momentConstant':.006,'commandSubTopic':'command/motor_speed','actuator_number':j,
                'rotorDragCoefficient':0,'rollingMomentCoefficient':0,'rotorVelocitySlowdownSim':10,'motorType':'velocity'})
            r=add(config,'rotor')
            for k,v in [('jointName',jn),('forceConstant',2e-8),('momentConstant',.006),('direction',direction)]:add(r,k,v)
        plugin(model,'odometry-publisher','OdometryPublisher',{'dimensions':3,'odom_frame':'world','robot_base_frame':name,'odom_publish_frequency':50,'odom_topic':f'/{name}/odom'})
    ET.indent(root)
    return ET.tostring(root,encoding='unicode')

def bridges():
    result=[dict(ros_topic_name='/clock',gz_topic_name='/world/drone_lab/clock',ros_type_name='rosgraph_msgs/msg/Clock',gz_type_name='gz.msgs.Clock',direction='GZ_TO_ROS')]
    for i in range(1,10):
        for topic,ros,gz,direction in [('odom','nav_msgs/msg/Odometry','gz.msgs.Odometry','GZ_TO_ROS'),('cmd_vel','geometry_msgs/msg/Twist','gz.msgs.Twist','ROS_TO_GZ'),('enable','std_msgs/msg/Bool','gz.msgs.Boolean','ROS_TO_GZ')]:
            result.append(dict(ros_topic_name=f'/gazebo_show/cf{i}/{topic}',gz_topic_name=f'/cf{i}/{topic}',ros_type_name=ros,gz_type_name=gz,direction=direction))
    return result

if __name__=='__main__':
    from ament_index_python.packages import get_package_share_directory
    import yaml
    root=Path(__file__).resolve().parents[1];out=root/'gazebo/generated';out.mkdir(exist_ok=True)
    mesh=Path(get_package_share_directory('crazyflie_description'))/'urdf/cf2_assembly_with_props.dae'
    if not mesh.is_file():raise RuntimeError('Crazyflie mesh missing: '+str(mesh))
    from gazebo.guides import wire_mesh
    spec=load_spec(root/'spec.json');wire=out/'envelope.stl'
    wire_mesh(wire,spec['envelope_radii_m'])
    (out/'show.sdf').write_text(flight_world(mesh.as_uri(),spec,wire.as_uri()))
    (out/'bridge.yaml').write_text(yaml.safe_dump(bridges()))
    print('Generated powered world and bridge in '+str(out))
