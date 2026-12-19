#!/usr/bin/env python3
"""Create a Gazebo lab preview or one-drone gravity test, NOT a flight controller."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trajectory import load_spec

def build_world(mesh_uri, spec, drop=False):
    root=ET.Element('sdf',version='1.10');world=ET.SubElement(root,'world',name='drone_lab')
    def element(parent,tag,text=None,**attrs):
        e=ET.SubElement(parent,tag,attrs)
        if text is not None:e.text=str(text)
        return e
    physics=element(world,'physics',name='1ms',type='ignored');element(physics,'max_step_size',.001);element(physics,'real_time_factor',1)
    element(world,'gravity','0 0 -9.81')
    for suffix,name in [('physics','Physics'),('user-commands','UserCommands'),('scene-broadcaster','SceneBroadcaster')]:
        element(world,'plugin',filename=f'gz-sim-{suffix}-system',name=f'gz::sim::systems::{name}')
    config_root=Path(__file__).resolve().parents[1]
    appearance=json.loads((config_root/'appearance.json').read_text())
    geometry_config=json.loads((config_root/'geometry.json').read_text())
    scene=element(world,'scene')
    element(scene,'background','.005 .008 .015 1' if appearance['dark'] else '.65 .72 .8 1')
    element(scene,'ambient','.05 .05 .07 1' if appearance['dark'] else '.4 .4 .4 1')
    element(scene,'shadows','false')
    if appearance['lab']:
        # Visual-only walls; flight bounds remain enforced by the controller.
        for name,pose,size in [('back','0 1.525 1.25 0 0 0','3 .05 2.5'),('left','-1.525 -.25 1.25 0 0 0','.05 3.5 2.5'),('right','1.525 -.25 1.25 0 0 0','.05 3.5 2.5')]:
            wall=element(world,'model',name='lab_'+name);element(wall,'static','true');element(wall,'pose',pose)
            vis=element(element(wall,'link',name='wall'),'visual',name='wall');element(element(element(vis,'geometry'),'box'),'size',size)
            mat=element(vis,'material');element(mat,'diffuse','.10 .12 .16 1');element(mat,'ambient','.10 .12 .16 1')
    floor=element(world,'model',name='lab_floor');element(floor,'static','true');element(floor,'pose','0 -0.25 -0.025 0 0 0');link=element(floor,'link',name='floor')
    for kind in ('visual','collision'):
        obj=element(link,kind,name=kind);geo=element(obj,'geometry');box=element(geo,'box');element(box,'size','3 3.5 .05')
    for i in (range(1) if drop else range(9)):
        x,y=(0.,0.) if drop else ((i%3-1)*spec['spacing'],(i//3-1)*spec['spacing'])
        model=element(world,'model',name=f'cf{i+1}');element(model,'static','false' if drop else 'true');element(model,'pose',f'{x} {y} {1.0 if drop else .0365} 0 0 0')
        link=element(model,'link',name='body')
        inertia=element(link,'inertial');element(inertia,'mass',.029);tensor=element(inertia,'inertia')
        # Uniform-box approximation for a teaching demo; not calibrated Crazyflie inertia.
        for name,value in [('ixx',.000025),('iyy',.000025),('izz',.000047),('ixy',0),('ixz',0),('iyz',0)]:element(tensor,name,value)
        visual=element(link,'visual',name='mesh');geo=element(visual,'geometry');mesh=element(geo,'mesh');element(mesh,'uri',mesh_uri);element(mesh,'scale','1 1 1')
        collision=element(link,'collision',name='approximate_body');geo=element(collision,'geometry');box=element(geo,'box');element(box,'size',' '.join(map(str,geometry_config['dimensions_m'])));element(collision,'pose',' '.join(map(str,geometry_config['collision_offset_body_m']))+' 0 0 0')
    ET.indent(root)
    return ET.tostring(root,encoding='unicode')

def main():
    p=argparse.ArgumentParser();p.add_argument('--drop-test',action='store_true');p.add_argument('--output',type=Path,default=Path('lab.sdf'));args=p.parse_args()
    from ament_index_python.packages import get_package_share_directory
    mesh=Path(get_package_share_directory('crazyflie_description'))/'urdf/cf2_assembly_with_props.dae'
    if not mesh.is_file():raise RuntimeError('Crazyflie mesh missing')
    c=load_spec(Path(__file__).resolve().parents[1]/'spec.json')
    args.output.write_text(build_world(mesh.as_uri(),c,args.drop_test))
    print(f'Generated {args.output}. Static preview.' if not args.drop_test else f'Generated {args.output}. Gravity/contact demo only; no motors or flight control.')
if __name__=='__main__':main()
