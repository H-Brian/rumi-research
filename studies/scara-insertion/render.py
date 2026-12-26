"""Replay three recorded SCARA trials with the original dynamics and an illustrated rig.
Run here beside run.py/results.csv/recovery.csv. Output written into ./scara/.
Python 3.12, mujoco 3.3.7, NumPy 2.3.5, FFmpeg with libx264, EGL on Linux.
Use MUJOCO_GL=glfw on a system with a display. Only the visual model is decorated.
"""

import os, sys, json

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("LP_NUM_THREADS", "4")
from pathlib import Path
import csv
import subprocess as sp
import numpy as np
import mujoco as mj
from math import pi, sin, cos, acos

HERE = Path.cwd()
OUT = Path(os.environ.get("OUT", "scara"))
OUT.mkdir(exist_ok=True)
W, H, FPS = 960, 540, 24
HZ = 240
N = int(7.5 * FPS)
cases = {"lower": (1, 0), "high": (0, 0), "corrected": (1, 2)}


def replay(name):
    lower, correction = cases[name]
    p = (HZ, 44, 0, 0, 0.35, 3, lower)
    source = Path("run.py").read_text().split("if __name__")[0]
    if correction:
        # Same change of target as recovery.py
        source = source.replace(
            "offset*.001*r", "offset*.001*r - correction*.001*ramp(t,3.95,4.65)"
        )
    poses = []
    models = []
    source = source.replace("    log=[]", "    models.append(xml)\n    log=[]")
    source = source.replace(
        "        mj.mj_step(m,d)",
        "        mj.mj_step(m,d)\n        poses.append(d.qpos.copy())",
    )
    ctx = {"poses": poses, "models": models, "correction": correction}
    exec(source, ctx)
    out = ctx["trial"](*p)
    table = "recovery.csv" if correction else "results.csv"
    key = (*p[:6], correction or lower)
    with open(table) as f:
        rows = [r for r in list(csv.reader(f))[1:] if tuple(map(float, r[:7])) == key]
    assert len(rows) == 1 and tuple(map(float, rows[0][7:])) == tuple(out), (
        name,
        out,
        rows,
    )
    print(name, rows[0], flush=True)
    # Only a fresh MjData and renderer see the following visual changes.
    return models[0], poses


def rgba(hex):
    return np.array(
        [*(int(hex[i : i + 2], 16) / 255 for i in (0, 2, 4)), 1], np.float32
    )


def ramp(t, a, b):
    x = max(0, min(1, (t - a) / (b - a)))
    return 0.5 - 0.5 * cos(pi * x)


def decor(sc, d):
    def draw(shape, pos, size, color, mat=None):
        g = sc.geoms[sc.ngeom]
        mj.mjv_initGeom(
            g,
            shape,
            np.array(size, dtype=float),
            np.array(pos, dtype=float),
            np.eye(3).flatten() if mat is None else mat,
            rgba(color),
        )
        g.specular = 0.22
        g.shininess = 0.32
        sc.ngeom += 1

    def box(pos, size, c, mat=None):
        draw(mj.mjtGeom.mjGEOM_BOX, pos, size, c, mat)

    def cyl(pos, r, h, c):
        draw(mj.mjtGeom.mjGEOM_CYLINDER, pos, [r, h, 0], c)

    box((0, 1, 0.5), (1, 0.02, 0.52), "121b25")
    box((-1, 0, 0.5), (0.02, 1, 0.52), "121b25")
    # Dark tile lines on floor
    for i in range(-20, 21):
        box((i * 0.05, 0, 0.00001), (0.00025, 1, 0.00001), "2d3741")
        box((0, i * 0.05, 0.00001), (1, 0.00025, 0.00001), "2d3741")
    # Metallic trim and illustrated supports beyond the cube's path.
    for s in (-1, 1):
        for t in (-1, 1):
            cyl((s * 0.095, 0.16 + t * 0.095, 0.05), 0.007, 0.05, "70808b")
            cyl((s * 0.095, 0.16 + t * 0.095, 0.12025), 0.004, 0.00025, "33414c")
            cyl((s * 0.095, 0.16 + t * 0.095, 0.003), 0.013, 0.003, "36424b")
        box((s * 0.024, 0.16, 0.12004), (0.002, 0.026, 0.00004), "5edfcc")
        box((0, 0.16 + s * 0.024, 0.12004), (0.022, 0.002, 0.00004), "5edfcc")
        box((s * 0.11, 0.16, 0.113), (0.00008, 0.11, 0.0008), "748594")
        box((0, 0.16 + s * 0.11, 0.113), (0.11, 0.00008, 0.0008), "748594")
    # Rotating joints and the spindle connecting the carriage to its fingers.
    for i in (1, 2, 3):
        x, y, z = d.xpos[i]
        cyl((x, y, z), 0.027, 0.024, "2e3e4c")
        cyl((x, y, z + 0.024), 0.023, 0.002, "ccdbdf")
        cyl((x, y, z + 0.026), 0.014, 0.002, "344758")
    cyl((-0.36, 0, 0.16), 0.035, 0.16, "718794")
    cyl((-0.36, 0, 0.017), 0.062, 0.017, "445264")
    cyl((-0.36, 0, 0.315), 0.038, 0.015, "243040")
    x, y, z = d.xpos[4]
    cyl((x, y, (z + 0.402) / 2), 0.009, (0.294 - z) / 2, "bdd1d4")
    cyl((x, y, z + 0.058), 0.017, 0.004, "506674")
    cyl((x, y, z + 0.065), 0.015, 0.003, "33baa9")
    for i in (5, 6):
        x, y, z = d.xpos[i]
        box((x, y, z + 0.028), (0.004, 0.009, 0.014), "b7c9cf", d.xmat[i])
        box((x, y, z + 0.04), (0.008, 0.012, 0.005), "344454", d.xmat[i])
        box((x, y, z), (0.00505, 0.0151, 0.002), "36c5ac", d.xmat[i])
    # A fine stripe on the moving carriage.
    x, y, z = d.xpos[4]
    box((x, y - 0.0101, z + 0.048), (0.027, 0.0001, 0.0015), "4fd3bb")


def film(name, preview=False):
    xml, poses = replay(name)
    m = mj.MjModel.from_xml_string(
        xml.replace(
            "<worldbody>",
            """<worldbody><light pos="-.44 -.25 .93" dir=".44 .3 -.8" cutoff="38" exponent="4" diffuse=".65 .6 .5" specular=".24 .19 .14" attenuation="1 0 0" castshadow="true"/><light pos=".4 .42 .48" dir="-.4 -.32 -.32" cutoff="49" exponent="2" diffuse=".27 .42 .54" specular=".12 .18 .21" attenuation="1 0 0" castshadow="false"/>""",
        )
    )
    m.vis.global_.offwidth = W
    m.vis.global_.offheight = H
    m.vis.global_.fovy = 34
    m.vis.quality.offsamples = 2
    m.vis.quality.shadowsize = 1536
    m.vis.map.znear = 0.001
    m.vis.headlight.ambient[:] = 0.38
    m.vis.headlight.diffuse[:] = 0.42
    m.vis.headlight.specular[:] = 0.17
    for i, c in enumerate(
        ["1c2530"]
        + ["566779"] * 4
        + ["d3dee2", "d3dee2", "92a7ad", "3c5260", "182c3a", "182c3a", "ff670d"]
    ):
        m.geom_rgba[i] = rgba(c)
    d = mj.MjData(m)
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    if not preview:
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-threads",
            "2",
            "-preset",
            "fast",
            "-movflags",
            "+faststart",
            str(OUT / (name + ".mp4")),
        ]
        pipe = sp.Popen(cmd, stdin=sp.PIPE)
    with mj.Renderer(m, H, W, max_geom=220) as renderer:

        def snap(step):
            t = step / HZ
            d.qpos[:] = poses[step - 1]
            mj.mj_forward(m, d)
            if t < 3.6:
                y = ramp(t, 2, 3.8)
                cam.lookat[:] = [
                    -0.045,
                    -0.086 + 0.215 * y,
                    0.136 + 0.04 * ramp(t, 0.7, 1.8),
                ]
                cam.distance = 0.74 - 0.15 * ramp(t, 1.2, 3.6)
                cam.azimuth = 117 - 9 * y
                cam.elevation = -19 - 9 * ramp(t, 0.7, 3)
            else:
                a = ramp(t, 5.23, 5.94)
                cam.lookat[:] = [0, 0.16, 0.174 - 0.086 * a]
                cam.distance = 0.354 + 0.072 * a
                cam.azimuth = 98 - 6 * a
                cam.elevation = -14 + 13 * a
            renderer.update_scene(d, camera=cam)
            sc = renderer.scene
            decor(sc, d)
            return renderer.render().tobytes()

        def still(suffix, t):
            sp.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    f"{W}x{H}",
                    "-i",
                    "-",
                    "-q:v",
                    "2",
                    "-frames:v",
                    "1",
                    str(OUT / (name + suffix + ".jpg")),
                ],
                input=snap(round(t * HZ)),
                check=True,
            )

        if preview:
            for t in [0.2, 1.55, 2.9, 3.98, 5.2, 5.45, 5.9, 7.5]:
                still("-" + str(t), t)
            return
        still("", 4.3)
        still("-vote", 5.2)
        still("-end", 7.5)
        for i in range(1, N + 1):
            pipe.stdin.write(snap(i * (HZ // FPS)))
        pipe.stdin.close()
        assert pipe.wait() == 0
    if name == "lower":
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(OUT / "lower.mp4"),
                "-frames:v",
                "124",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "17",
                "-movflags",
                "+faststart",
                str(OUT / "prompt.mp4"),
            ],
            check=True,
        )


def heights():
    # d.qpos[8] is the z coordinate of the free cube's center.
    values = {}
    for name in cases:
        _, poses = replay(name)
        values[name] = [
            round(float(poses[i * (HZ // FPS) - 1][8]) * 1000, 3)
            for i in range(1, N + 1)
        ]
    (OUT / "height.json").write_text(json.dumps(values, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    heights()
    if "--heights" not in sys.argv:
        for n in sys.argv[1:] or cases:
            film(n, os.environ.get("PREVIEW"))
