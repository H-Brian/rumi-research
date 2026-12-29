"""Rerun the upstream one-target control using the same headless setup as the pilot."""
from pathlib import Path
from unittest.mock import patch
import json
from rebot_policyik import sdk_shadow_plant as shadow
from rebot_policyik.sim_pose import simulate,quiet_planner
if __name__ == "__main__":
    quiet_planner()
    original=shadow._calibrated_model
    with patch.object(shadow,'_calibrated_model',lambda xml,cfg,kg: original(Path('plant/reach.xml'),cfg,kg)):
        for g in [0,50,100,150]:
            for b in [False,True]:
                r=simulate("rebotarm_rs.yaml",[.3,.3,.3],g/1000,blend=b)
                r.pop('calibrated_urdf')
                print(json.dumps(r),flush=True)
