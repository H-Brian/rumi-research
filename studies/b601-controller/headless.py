"""Build a headless plant in a separate directory, leaving upstream untouched."""
from pathlib import Path
from xml.etree import ElementTree as ET

def build(root="upstream", output="plant"):
    src = Path(root)/"models/rs"
    out = Path(output)
    out.mkdir(exist_ok=True)
    arm = ET.parse(src/"rs_arm.xml")
    assets = arm.find("asset")
    assets.clear()
    assets.extend(ET.parse(src/"rs_collision.xml").findall("asset/mesh"))
    for body in arm.iter("body"):
        for geom in body.findall("geom"):
            if geom.get("contype") == "0":
                assert geom.get("conaffinity")=="0"
                body.remove(geom)
    assert {geom.get("mesh") for geom in arm.iter("geom")} == {mesh.get("name") for mesh in assets}
    arm.write(out/"rs_arm.xml")
    (out/"reach.xml").write_bytes((src/"reach.xml").read_bytes())

if __name__=="__main__":
    build()
