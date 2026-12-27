extends SceneTree
# State logs from contact solver, not video or command labels.
class Probe extends RigidBody3D:
	var snapshot: Dictionary = {}
	func _integrate_forces(state: PhysicsDirectBodyState3D):
		var names: Array = []
		var impulse: Dictionary = {}
		for i in range(state.get_contact_count()):
			var collider = state.get_contact_collider_object(i)
			if collider != null:
				var name = str(collider.name)
				if not names.has(name): names.append(name)
				impulse[name]=impulse.get(name,0.0)+state.get_contact_impulse(i).length()
		var p = state.transform.origin
		var q = state.transform.basis.get_rotation_quaternion()
		var v = state.linear_velocity
		snapshot = {"object":[p.x,p.y,p.z],"quat":[q.x,q.y,q.z,q.w],"vel":[v.x,v.y,v.z],"contacts":names,"impulses":impulse}

const DT = 1.0/120.0
const HALF = 0.025
var seed_base: int = 2026122700
var pairs: int = 24
var development: bool = false
var case_index: int = 0
var frame_index: int = 0
var scene_params: Dictionary
var log_rows: Array = []
var output: FileAccess
var world: Node3D
var block: Probe
var near_jaw: AnimatableBody3D
var far_jaw: AnimatableBody3D
var previous_gripper: Vector3
var previous_jaw_gap: float
var engine_label: String
var pairs_rng: RandomNumberGenerator = RandomNumberGenerator.new()

func _initialize():
	var args = OS.get_cmdline_user_args()
	if args.size() != 3:
		printerr("Usage: -- <log-path> <seed> <pairs>"); quit(2); return
	seed_base = int(args[1])
	pairs = int(args[2])
	output = FileAccess.open(args[0], FileAccess.WRITE)
	if output == null: quit(3); return
	engine_label = str(ProjectSettings.get_setting("physics/3d/physics_engine"))
	print("Configured engine: ",engine_label)
	create_case()

func make_shape(size: Vector3, body: PhysicsBody3D, offset: Vector3 = Vector3.ZERO):
	var c = CollisionShape3D.new()
	var shape = BoxShape3D.new()
	shape.size = size
	c.shape = shape
	c.position = offset
	body.add_child(c)

func make_mat(mu: float) -> PhysicsMaterial:
	var mat = PhysicsMaterial.new()
	mat.friction = mu
	mat.rough = true
	mat.bounce = 0.0
	return mat

func create_case():
	pairs_rng.seed = seed_base + case_index / 2
	var variant = case_index / 2
	var paired_release = case_index % 2 == 0
	var condition = variant % 4
	var height = pairs_rng.randf_range(0.16,0.27)
	var start = pairs_rng.randf_range(0.82,1.10)
	var span = pairs_rng.randf_range(0.39,0.49)
	var x = pairs_rng.randf_range(-0.10,0.10)
	var z = pairs_rng.randf_range(-0.018,0.018)
	var mass = pairs_rng.randf_range(0.035,0.08)
	scene_params={"id":case_index,"pair":variant,"release_command":paired_release,"condition":condition,"height":height,"start":start,"span":span,"x":x,"depth":z,"mass":mass}
	frame_index = 0
	log_rows = []
	world = Node3D.new()
	root.add_child(world)
	var floor = StaticBody3D.new()
	floor.name = "table"; floor.position = Vector3(0,-0.035,0)
	floor.physics_material_override = make_mat(0.8)
	make_shape(Vector3(1.1,0.07,0.8),floor)
	world.add_child(floor)
	block=Probe.new()
	block.name = "block"
	block.position=Vector3(x,height,z)
	block.mass=mass
	block.physics_material_override=make_mat(1.0)
	block.linear_damp=0.0
	block.angular_damp=0.0
	block.contact_monitor=true
	block.max_contacts_reported=16
	block.continuous_cd=true
	block.can_sleep=false
	make_shape(Vector3.ONE * (2*HALF),block)
	world.add_child(block)
	near_jaw=AnimatableBody3D.new()
	near_jaw.name="near_jaw";near_jaw.physics_material_override=make_mat(1.0)
	far_jaw=AnimatableBody3D.new()
	far_jaw.name="far_jaw";far_jaw.physics_material_override=make_mat(1.0)
	make_shape(Vector3(0.060,0.075,0.014),near_jaw)
	make_shape(Vector3(0.060,0.075,0.014),far_jaw)
	# L-shaped support jaws: retractable ledges underneath the free rigid cube.
	make_shape(Vector3(0.065,0.008,0.040),near_jaw,Vector3(0,-0.0295,0.010))
	make_shape(Vector3(0.065,0.008,0.040),far_jaw,Vector3(0,-0.0295,-0.010))
	previous_gripper=Vector3(x,height,z)
	previous_jaw_gap=0.0308
	near_jaw.position=previous_gripper+Vector3(0,0,-previous_jaw_gap)
	far_jaw.position=previous_gripper+Vector3(0,0,previous_jaw_gap)
	world.add_child(near_jaw);world.add_child(far_jaw)

func command(t: float) -> Array:
	var par = scene_params
	var d = maxf(0.0,t-par.start)
	var frac = clampf(d/par.span,0,1)
	var smooth = frac*frac*(3-2*frac)
	var y = par.height
	var x = par.x
	var gap = 0.0308
	# Each pair differs only in jaw release. Both receive identical carrier motion.
	# 0: hover; 1: rapid lowering; 2: lateral sweep; 3: slow lowering.
	match par.condition:
		0: y = par.height
		1: y = lerpf(par.height,0.055,smooth)
		2: x = par.x+0.10*smooth
		3:
			var slow = clampf(d/(par.span+0.45),0,1)
			y = lerpf(par.height,0.055,slow*slow*(3-2*slow))
	if par.release_command: gap += 0.060*clampf(d/0.045,0,1)
	return [Vector3(x,y,par.depth),gap]

func _physics_process(_delta: float) -> bool:
	if not is_instance_valid(block) or not is_instance_valid(world): return false
	if frame_index > 0 and block.snapshot.size() > 0:
		var snapshot=block.snapshot.duplicate(true)
		var p=previous_gripper
		snapshot["step"]=frame_index-1
		snapshot["gripper"]=[p.x,p.y,p.z]
		snapshot["gap"]=previous_jaw_gap
		log_rows.append(snapshot)
	if frame_index >= 360:
		output.store_line(JSON.stringify({"params":scene_params,"states":log_rows}))
		output.flush()
		world.free()
		case_index += 1
		if case_index >= pairs*2:
			print("Completed ",case_index," episodes")
			output.close()
			return true
		create_case()
		return false
	var cmd=command(frame_index*DT)
	previous_gripper=cmd[0];previous_jaw_gap=cmd[1]
	near_jaw.position=previous_gripper+Vector3(0,0,-previous_jaw_gap)
	far_jaw.position=previous_gripper+Vector3(0,0,previous_jaw_gap)
	frame_index+=1
	return false
