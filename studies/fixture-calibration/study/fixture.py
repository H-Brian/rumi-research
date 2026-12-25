"""Frozen fixture and new camera configurations."""
import sim
from retreat_sim import CONFIGS
EXTRA={23:(-.24,.26,.30),24:(.24,.26,.30),25:(-.31,.10,.085),26:(.31,.10,.085)}
ORIGINAL=sim.ANCHORS.copy()
ALL={**ORIGINAL,**EXTRA}
FRESH=[
 ('F0',(-.12,-.82,.48),5,.93,(.93,1,.88),None),
 ('F1',(.18,-.75,.56),-9,.82,(.84,.94,1),'cam_shift'),
 ('F2',(.02,-.94,.48),-5,1.0,(1,.97,.82),'dim_step'),
 ('F3',(-.10,-.70,.43),9,.7,(1,.78,.6),'red_step'),
]
CAMERAS={c[0]:c for c in CONFIGS+FRESH}
