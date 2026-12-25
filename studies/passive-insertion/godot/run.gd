extends SceneTree
var cases: Array
var bodies: Array[RigidBody3D] = []
var origins: Array[Vector3] = []
var tick = 0
var hz = 240
var out: FileAccess
var setup = false
func _initialize():
    var args = OS.get_cmdline_user_args()
    hz = int(args[0])
    Engine.physics_ticks_per_second = hz
    print("Physics backend: ", ProjectSettings.get_setting("physics/3d/physics_engine"))
    cases = JSON.parse_string(FileAccess.get_file_as_string("res://../cases.json"))
    out = FileAccess.open("res://../results/Jolt-%s.csv" % hz, FileAccess.WRITE)
    out.store_line("id,t,x,y,z,speed")
    call_deferred("make_world")
func box(pos: Vector3, size: Vector3, dynamic: bool):
    var body = RigidBody3D.new() if dynamic else StaticBody3D.new()
    var material = PhysicsMaterial.new()
    material.friction = 0.5
    material.bounce = 0.0
    body.physics_material_override = material
    if dynamic:
        body.mass = 0.05
        body.can_sleep = false
        body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
        body.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
        body.linear_damp = 0.0
        body.angular_damp = 0.0
    var c = CollisionShape3D.new()
    var shape = BoxShape3D.new()
    shape.size = size
    c.shape = shape
    body.add_child(c)
    body.position = pos
    root.add_child(body)
    return body
func make_world():
    for c in cases:
        var id = int(c.id)
        var org = Vector3((id % 8 - 3.5)*0.5,0,(id / 8 - 3.5)*0.5)
        origins.append(org)
        var w = float(c.width)
        var span = (0.2-w)/2
        box(org+Vector3(0,-0.01,0),Vector3(0.4,0.02,0.4),false)
        for s in [-1,1]:
            box(org+Vector3(s*(w+span)/2,0.11,0),Vector3(span,0.02,0.2),false)
            box(org+Vector3(0,0.11,s*(w+span)/2),Vector3(w,0.02,span),false)
        var b = box(org+Vector3(float(c.offset),0.2,0),Vector3(0.04,0.04,0.04),true)
        b.rotation.y = deg_to_rad(float(c.yaw))
        b.freeze = true
        bodies.append(b)
    setup = true
func _physics_process(_delta: float) -> bool:
    if not setup:
        return false
    if tick % (hz / 20) == 0:
        for i in range(bodies.size()):
            var b = bodies[i]
            var p = b.global_position-origins[i]
            out.store_line("%s,%.6f,%.9f,%.9f,%.9f,%.9f" % [i,float(tick)/hz,p.x,-p.z,p.y,b.linear_velocity.length()])
    if tick == 0:
        for b in bodies:
            b.freeze = false
    if tick == 2*hz:
        out.close()
        quit()
        return true
    tick += 1
    return false
