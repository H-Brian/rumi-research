"""SAPIEN PhysX CPU: dynamic six-joint SCARA replication. No rendering."""
import argparse
import csv
import sys
from math import acos, atan2, cos, degrees, isfinite, pi, sin, sqrt
from pathlib import Path

import numpy as np
import sapien
import sapien.physx as px
from sapien import Pose

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import protocol

UP = (sqrt(.5), 0., -sqrt(.5), 0.)  # PhysX joint X axis maps to world Z
RIGHT = (1., 0., 0., 0.)
LEFT = (0., 0., 0., 1.)


def ramp(t, start, end):
    v = min(1., max(0., (t - start) / (end - start)))
    return .5 - .5 * cos(pi * v)


def target(t, offset, lower, opened, applied):
    r = ramp(t, 2, 3.8)
    x = .36 + offset * .001 * r - applied * .001 * ramp(t, 3.95, 4.65)
    y = -.16 + .32 * r
    b = acos((x * x + y * y) / (.28 ** 2 * 2) - 1)
    q = atan2(y, x) - b / 2
    z = .0205 + .19 * ramp(t, .7, 1.8) - lower * .074 * (ramp(t, 4, 4.9) - ramp(t, 5.6, 6.4))
    grip = 0 if opened else .015 * (ramp(t, .1, .55) - ramp(t, 5.2, 5.5))
    return q, b, -q - b, z - .35, grip, grip


def build(hz, width, yaw, shift, mu, initial):
    system = px.PhysxCpuSystem()
    system.timestep = 1. / hz
    scene = sapien.Scene([system])
    mat = px.PhysxMaterial(mu, mu, 0.)

    def box(body, half, center=(0., 0., 0.), mass=None, robot=False):
        shape = px.PhysxCollisionShapeBox(half, mat)
        shape.contact_offset = .0004
        shape.local_pose = Pose(center)
        if robot:
            shape.set_collision_groups([1, 1, 1, 0])  # disable intra-arm collisions
        if mass is not None:
            shape.density = mass / (8 * np.prod(half))
        body.attach(shape)

    def entity(body, pose=None):
        e = sapien.Entity()
        e.add_component(body)
        if pose is not None:
            e.pose = pose
        return e

    world = px.PhysxRigidStaticComponent()
    box(world, (1, 1, .01), (0, 0, -.01))
    a = width / 2000
    for s in (-1, 1):
        box(world, ((.11 - a) / 2, .11, .01), (s * (a + .11) / 2, .16, .11))
        box(world, (a, (.11 - a) / 2, .01), (0, .16 + s * (a + .11) / 2, .11))
    scene.add_entity(entity(world))

    root = px.PhysxArticulationLinkComponent()
    root.joint.type = 'fixed'
    parts = [entity(root, Pose([-.36, 0, .35]))]
    joints = []

    def link(parent, dx, kind, axis, dims, cx, cz, mass, stiffness, damping, cap, rotor=0):
        body = px.PhysxArticulationLinkComponent(parent)
        box(body, dims, (cx, 0, cz), mass, True)
        body.linear_damping = body.angular_damping = 0.
        j = body.joint
        j.name = str(len(joints))
        j.type = kind
        j.limit = [-pi, pi] if kind == "revolute" else [-1., 1.]
        j.pose_in_parent = Pose([dx, 0, 0], axis)
        j.pose_in_child = Pose([0, 0, 0], axis)
        j.set_drive_properties(stiffness, damping, cap, 'force')
        if rotor:
            j.armature = [rotor]
        joints.append(j)
        parts.append(entity(body))
        return body

    base = link(root, 0, 'revolute', UP, (.14, .018, .015), .14, 0, .5, 800, 18, 35, .05)
    elbow = link(base, .28, 'revolute', UP, (.14, .018, .015), .14, 0, .4, 500, 9, 25, .03)
    wrist = link(elbow, .28, 'revolute', UP, (.01, .01, .01), 0, 0, .1, 60, 1, 5, .005)
    slide = link(wrist, 0, 'prismatic', UP, (.05, .01, .006), 0, .048, .3, 3000, 60, 40)
    slide.disable_gravity = True  # compensate only this body as in baseline
    fingers = [link(slide, dx, 'prismatic', axis, (.005, .015, .014), 0, 0, .08, 900, 15, 8)
               for dx, axis in ((-.034, RIGHT), (.034, LEFT))]
    for part in parts:
        scene.add_entity(part)
    arm = root.articulation
    assert [j.name for j in arm.active_joints] == list('012345')
    assert arm.dof == 6
    arm.qpos = initial
    arm.solver_position_iterations = 16
    arm.solver_velocity_iterations = 4
    arm.sleep_threshold = 0.
    cube = px.PhysxRigidDynamicComponent()
    cube.linear_damping = cube.angular_damping = 0.
    cube.solver_position_iterations = 16
    cube.solver_velocity_iterations = 4
    cube.sleep_threshold = 0.
    box(cube, (.02,) * 3, mass=.05)
    scene.add_entity(entity(cube, Pose([shift / 1000, -.16, .0201],
                                       [cos(yaw * pi / 360), 0, 0, sin(yaw * pi / 360)])))
    assert abs(cube.mass - .05) < 1e-5
    return scene, system, joints, fingers, cube


def trial(row, debug=False):
    hz = int(row['hz'])
    offset, lower, opened = [float(row[k]) for k in ('offset','lower','opened')]
    sample = round(float(row['sample']) * hz)
    initial = target(0, offset, lower, opened, 0)
    scene, system, joints, fingers, cube = build(
        hz, *[float(row[k]) for k in ('width','yaw','shift','mu')], initial)
    log = []
    applied = 0.
    for i in range(int(7.5 * hz)):
        for joint, value in zip(joints, target(i / hz, offset, lower, opened, applied)):
            joint.drive_target = [value]
        system.step()
        if i + 1 == sample:
            sensed, proposed = protocol.feedback(1000 * float(cube.entity_pose.p[0]),
                                                 *[float(row[k]) for k in ('bias','noise','loss')])
            applied = proposed if int(row['feedback']) else float(row['fixed'])
        if (i + 1) % (hz // 20) == 0:
            pose = cube.entity_pose
            x, y, z = map(float, pose.p)
            w, u, v, _ = map(float, pose.q)
            tilt = degrees(acos(min(1., max(-1., 1 - 2 * (u*u + v*v)))))
            touch = any(cube in c.bodies and any(f in c.bodies for f in fingers) and len(c.points)
                        for c in system.get_contacts())
            log.append((1000*x, 1000*(y-.16), 1000*z, tilt, float(np.linalg.norm(cube.linear_velocity)), bool(touch)))
            if debug and len(log) % 5 == 0:
                print(len(log)/20, np.round(log[-1],3), np.round(fingers[0].entity_pose.p,4), np.round(fingers[1].entity_pose.p,4))
    assert len(log) == 150 and np.isfinite(log).all() and isfinite(sensed)
    lift = all(r[2] > 170 for r in log[36:40])
    carry = lift and all(z > 170 and x*x+y*y < 900 for x,y,z,*_ in log[77:80])
    near = carry and all(z < 140 and x*x+y*y < 900 and tilt < 10 for x,y,z,tilt,*_ in log[101:104])
    done = carry and all(z < 65 and x*x+y*y < 900 and speed < .02 and not touch
                         for x,y,z,_,speed,touch in log[-6:])
    return [int(row['id']), round(sensed,6), round(applied,6),
            *map(int,(lift,carry,near,done)), *[round(v,3) for r in (log[103],log[-1]) for v in r[:4]]]


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--debug', action='store_true')
    args.add_argument('--output', type=Path)
    options = args.parse_args()
    with (ROOT/'cases.csv').open() as f:
        rows = list(csv.DictReader(f))
    outputs = []
    for i, row in enumerate(rows):
        if i == 8 and not options.output:
            break
        result = trial(row, options.debug)
        if i < 8:
            print(result, flush=True)
            assert result[3:5]+result[6:7] == [[1,1,1],[0,0,0],[1,1,0],[0,0,0]][i%4]
        outputs.append(result)
    if options.output:
        assert len(outputs) == 352
        with options.output.open('w') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(protocol.OUTPUT)
            writer.writerows(outputs)
