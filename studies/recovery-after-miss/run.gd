# Free cube and two servo pads adapted from Rumi Robotics' contact-grasp-insertion.
extends SceneTree
const DT = 1.0 / 240.
const MASS = .15
const PAD = Vector3(.008, .020, .040)
const CYCLE = 600
var policy: String
var cells: Array = []
var tick = 0
var ready_to_run = false
var file: FileAccess

func _initialize():
    Engine.physics_ticks_per_second = 240
    var a = OS.get_cmdline_user_args()
    policy = a[0]
    file = FileAccess.open(a[1], FileAccess.WRITE)
    file.store_line("id,first,second,x_mm,z_mm,y_mm,speed_mm_s,aim_x_mm,aim_z_mm,first_peak_mm,second_peak_mm,second_speed_mm_s,last_x_mm,last_z_mm,first_min_mm,second_min_mm,state_digest")
    print(ProjectSettings.get_setting("physics/3d/physics_engine"), " ", policy)
    call_deferred("make_world")

func box(pos: Vector3, size: Vector3, mass: float, friction: float, pad = false):
    var b = RigidBody3D.new() if mass > 0 else StaticBody3D.new()
    var mat = PhysicsMaterial.new()
    mat.friction = friction
    mat.bounce = 0.
    b.physics_material_override = mat
    if mass > 0:
        b.mass = mass
        b.can_sleep = false
        b.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
        b.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
        b.linear_damp = 0.
        b.angular_damp = 0.
        b.freeze = true
        if pad:
            b.axis_lock_angular_x = true
            b.axis_lock_angular_y = true
            b.axis_lock_angular_z = true
    var col = CollisionShape3D.new()
    col.shape = BoxShape3D.new()
    col.shape.size = size
    b.add_child(col)
    b.position = pos
    root.add_child(b)
    return b

func make_world():
    var cases = JSON.parse_string(FileAccess.get_file_as_string("res://../cases.json"))
    for c in cases:
        var i = int(c.id)
        var org = Vector3((i % 10 - 4.5) * .75, 0., (int(i / 10) - 4.5) * .75)
        box(org + Vector3(0,-.01,0), Vector3(.62,.02,.62), 0.,.5)
        var cube = box(org + Vector3(c.x/1000.,.02,c.z/1000.), Vector3.ONE*.04,.05,c.mu)
        cube.rotation.y = deg_to_rad(c.yaw)
        var pads = []
        for side in [-1, 1]:
            pads.append(box(org + command(0,side,Vector3.ZERO), PAD,MASS,c.mu,true))
        cells.append({"cube":cube,"pads":pads,"org":org,"c":c,"aim":Vector3.ZERO,
            "first":true,"second":true,"peak":[0.,0.],"speed":0.,"minimum":[999.,999.]})
    ready_to_run = true

func command(k: int, side: int, aim: Vector3) -> Vector3:
    var t = k * DT
    var gap = .080 - .050 * smoothstep(.80,1.42,t)
    if tick >= CYCLE and t < .3: gap = .030 + .050 * smoothstep(0.,.25,t)
    var y = .115 - .09 * smoothstep(.30,.76,t) + .09 * smoothstep(1.55,2.10,t)
    return aim * smoothstep(0.,.28,t) + Vector3(side*(gap+PAD.x)/2.,y,0.)

func _physics_process(_delta: float) -> bool:
    if not ready_to_run: return false
    var k = tick % CYCLE
    var phase = int(tick / CYCLE)
    for cell in cells:
        var cube: RigidBody3D = cell.cube
        var c: Dictionary = cell.c
        var p = cube.position - cell.org
        if tick == 0: cube.freeze = false
        if not p.is_finite() or abs(p.x)>.29 or abs(p.z)>.29 or p.y < 0 or p.y>.25:
            push_error("Cube left its cell "+str(c.id)+" "+str(p))
            quit(1)
            return true
        if tick == CYCLE:
            var state = []
            for b in [cube,cell.pads[0],cell.pads[1]]:
                state.append_array([b.transform,b.linear_velocity,b.angular_velocity])
            var digest = HashingContext.new()
            digest.start(HashingContext.HASH_SHA256)
            digest.update(var_to_bytes(state))
            cell.digest = digest.finish().hex_encode()
            cell.post = p * 1000.
            cell.post_speed = cube.linear_velocity.length() * 1000.
            if policy != "repeat":
                var noise = float(policy)/1000.
                cell.aim = Vector3(p.x + noise*c.nx, 0., p.z + noise*c.nz)
        if phase == 1 and cell.first:
            # Finished jobs are never offered a second attempt.
            cell.second = false
            cell.aim = Vector3.ZERO
        else:
            cell.peak[phase] = max(cell.peak[phase], p.y*1000.)
            if phase == 1: cell.speed = max(cell.speed, cube.linear_velocity.length()*1000.)
            if k >= CYCLE - 60:
                cell.minimum[phase] = min(cell.minimum[phase], p.y*1000.)
            if k >= CYCLE - 60 and p.y < .07:
                if phase == 0: cell.first = false
                else: cell.second = false
        for j in range(2):
            var pad: RigidBody3D = cell.pads[j]
            var side = [-1,1][j]
            var step = CYCLE if (phase == 1 and cell.first) else k
            var dest = command(step,side,cell.aim)
            var v = (command(step+1,side,cell.aim)-dest)/DT
            var raw = 500.*(dest-(pad.position-cell.org)) + 15.*(v-pad.linear_velocity) + Vector3(0,MASS*9.81,0)
            if tick == 0: pad.freeze = false
            pad.apply_central_force(raw.clamp(-8.*Vector3.ONE,8.*Vector3.ONE))
            if pad.rotation.length()>.001:
                push_error("Finger lock failed")
                quit(1)
                return true
        if tick == 2*CYCLE - 1:
            file.store_line("%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%s" % [int(c.id),int(cell.first),int(cell.second),cell.post.x,cell.post.z,cell.post.y,cell.post_speed,cell.aim.x*1000.,cell.aim.z*1000.,cell.peak[0],cell.peak[1],cell.speed,p.x*1000.,p.z*1000.,cell.minimum[0],0 if cell.first else cell.minimum[1],cell.digest])
    tick += 1
    if tick == 2*CYCLE:
        file.close()
        quit()
        return true
    return false
