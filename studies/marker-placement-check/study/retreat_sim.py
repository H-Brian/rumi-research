"""Adaptive second marker experiment; preserve original sim.py unchanged."""
import sim, mujoco, numpy as np
from vision import observe
TAG_G=.046
base_scene=sim.scene
def tagged_scene(config,seed):
    _,start,decoy,xml=base_scene(config,seed)
    # physically rendered plate on front of gripper bar, not projected from pose in detector.
    tag=sim.marker(7,(0,-.038,.066),TAG_G,'g7_')
    anchor='      <geom name="fingerL"'
    assert xml.count(anchor)==1
    xml=xml.replace(anchor,tag+'\n'+anchor)
    return mujoco.MjModel.from_xml_string(xml),start,decoy,xml
CONFIGS=[
 ('Gdev0',(.035,-.765,.475),3,.92,(1,1,.95),None),
 ('Gdev1',(-.075,-.82,.46),-6,.7,(.8,.9,1),None),
 ('G0',(.025,-.79,.485),2,.95,(1,1,1),None),
 ('G1',(.14,-.79,.48),8,.75,(1,1,.9),None),
 ('G2',(-.14,-.74,.53),-6,1.1,(1,.85,.7),None),
 ('G3',(.04,-.91,.54),3,.57,(1,.95,.85),None),
 ('G4',(-.06,-.69,.44),-3,.88,(1,.7,.53),None),
 ('G5',(.065,-.77,.57),11,.95,(.7,.88,1),None),
 ('G6',(-.025,-.77,.46),-2,.95,(1,1,1),'cam_shift'),
 ('G7',(.105,-.83,.48),-7,.95,(1,.9,.9),'red_step'),
 ('G8',(-.10,-.81,.54),8,1.15,(.98,.92,.82),'dim_step'),
 ('G9',(.155,-.8,.44),-11,.78,(.83,1,1),'cam_shift'),
]
def run(c,case,seed,**kw):
    sim.scene=tagged_scene
    try:return sim.run(c,case,seed,**kw)
    finally:sim.scene=base_scene
