# Public counterfactual simulator. Two angularly locked, independently servoed pads.
extends SceneTree
const H = 1.0/240.0
const N = 480
const PM = .15
var cells = []
var tick = 0
var ready_to_run = false
var out: FileAccess
var moves: Array
var retry: int
var first: int

func _initialize():
    Engine.physics_ticks_per_second = 240
    var a = OS.get_cmdline_user_args()
    moves = JSON.parse_string(FileAccess.get_file_as_string(a[0]))
    first = int(a[1])
    retry = int(a[2])
    out = FileAccess.open(a[3],FileAccess.WRITE)
    out.store_line("id,first,retry,h1,h2,dx,dz,theta2,g1,g2,g3,g4,post_x,post_y,post_z,post_yaw,exit")
    call_deferred("make_world")

func box(pos,size,mass,mu,pad=false):
    var b = RigidBody3D.new() if mass>0 else StaticBody3D.new()
    var mat = PhysicsMaterial.new()
    mat.friction = mu
    mat.bounce = 0.
    b.physics_material_override = mat
    if mass>0:
        b.mass = mass
        b.can_sleep = false
        b.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
        b.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
        b.linear_damp = 0.
        b.angular_damp = 0.
        b.freeze=true
        if pad:
            b.axis_lock_angular_x = true
            b.axis_lock_angular_y = true
            b.axis_lock_angular_z = true
    var s = CollisionShape3D.new()
    s.shape = BoxShape3D.new()
    s.shape.size = size
    b.add_child(s)
    b.position=pos
    root.add_child(b)
    return b

func set_move(cell,action,angle,center):
    var yaw = 0.0 if action==0 else deg_to_rad(angle)
    if action==3: yaw += PI/2.
    cell.axis = Vector3(cos(yaw),0.,-sin(yaw))
    cell.center = center
    if tick==0:
        for b in cell.pads:b.get_child(0).rotation.y=yaw
    elif cell.start_axis.dot(cell.axis)<0.:
        cell.axis=-cell.axis
    cell.action=action

func make_world():
    for c in moves:
        var i = int(c.id)%64
        var org = Vector3((i%8-3.5)*.9,0.,(int(i/8)-3.5)*.9)
        box(org+Vector3(0,-.01,0),Vector3(.8,.02,.8),0.,.5)
        var obj = box(org+Vector3(c.x*.001,.02,c.z*.001),Vector3(c.w*.001,.04,c.d*.001),c.mass,c.mu)
        obj.rotation.y = deg_to_rad(c.yaw)
        var pads = []
        for side in [-1,1]:
            pads.append(box(org,Vector3(.008,.020,.040),PM,c.mu,true))
        var cell = {"obj":obj,"pads":pads,"c":c,"org":org,"min1":999.0,"min2":999.0,
                    "g":[],"dx":0.0,"dz":0.0,"theta2":0.0,"post":Vector3.ZERO,"angle":0.0,"exit":0}
        set_move(cell,first,c.theta,Vector3.ZERO)
        for j in range(2): pads[j].position = org+Vector3(0,.115,0)+(2*j-1)*.050*cell.axis
        cells.append(cell)
    ready_to_run=true

func _physics_process(_delta):
    if not ready_to_run:return false
    var k = tick % N
    var t = k*H
    var descent = smoothstep(.32,.68,t)
    var transition = smoothstep(.04,.30,t)
    for cell in cells:
        if cell.exit!=0:continue
        var o = cell.obj
        var c = cell.c
        var p = o.position-cell.org
        if not p.is_finite():
            push_error("Invalid state "+str(c.id))
            quit(1)
            return true
        if abs(p.x)>.25 or abs(p.z)>.25 or p.y<-.01 or p.y>.22:
            # Never discard a case. Count any escape as a failed job and isolate it.
            cell.exit=1 if tick<N else 2
            if tick<N:cell.min1=0.
            if cell.min1<70.:cell.min2=0.
            while cell.g.size()<4:cell.g.append(0.)
            for b in [cell.obj,cell.pads[0],cell.pads[1]]:
                b.collision_layer=0
                b.collision_mask=0
                b.freeze=true
            continue
        if tick==0:
            o.freeze=false
            for b in cell.pads:b.freeze=false
        if tick==N:
            cell.post = p*1000.
            cell.angle = rad_to_deg(o.rotation.y)
            cell.dx = cell.post.x+c.u
            cell.dz = cell.post.z+c.v
            cell.theta2 = cell.angle+c.turnerr
            if cell.min1>=70.0:
                for b in [o,cell.pads[0],cell.pads[1]]:
                    b.collision_layer=0
                    b.collision_mask=0
                    b.freeze=true
            if cell.min1<70.0:
                cell.start_axis = cell.axis
                cell.start_gap = cell.gap
                if retry>=0:set_move(cell,retry,cell.theta2,Vector3(cell.dx*.001,0,cell.dz*.001))
        var done = tick>=N and cell.min1>=70.0
        if k>=N-60:
            if tick<N:cell.min1=min(cell.min1,p.y*1000.)
            elif not done:cell.min2=min(cell.min2,p.y*1000.)
        if tick<N and k in [230,278,338,450]:
            cell.g.append(1000.*(cell.pads[1].position-cell.pads[0].position).dot(cell.axis)-8.+c.enc[cell.g.size()])
        if done:continue
        var slow = cell.action==2
        var gap = .092-(.071 if cell.action==1 or cell.action==3 else .066)*smoothstep(.71,1.24 if slow else 1.13,t)
        var height = .115-.09*descent+.09*smoothstep(1.28 if slow else 1.22,1.73 if slow else 1.57,t)
        var spread = cell.axis*((gap+.008)*.5)
        if tick>=N and k<76:
            var axis: Vector3 = cell.start_axis.slerp(cell.axis,transition)
            spread = axis*((lerp(float(cell.start_gap),gap,transition)+.008)*.5)
            var angle = atan2(-axis.z,axis.x)
            for pad in cell.pads: pad.get_child(0).rotation.y=angle
        cell.gap=gap
        for j in range(2):
            var b = cell.pads[j]
            var target = Vector3(0.,height,0.)+transition*cell.center+(2*j-1)*spread
            var vel = Vector3.ZERO if tick==0 else (target-cell.last[j])/H
            if tick==0 and j==0:cell.last=[Vector3.ZERO,Vector3.ZERO]
            cell.last[j]=target
            var f = (500.*(target-(b.position-cell.org))+15.*(vel-b.linear_velocity)+Vector3(0.,PM*9.81,0.))
            b.apply_central_force(f.clamp(-8.*Vector3.ONE,8.*Vector3.ONE))
    tick+=1
    if tick==2*N:
        for a in cells:
            out.store_line("%d,%d,%d,%.6f,%.6f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%d" % [int(a.c.id),first,retry,a.min1,-1.0 if a.min1>=70. else a.min2,a.dx,a.dz,a.theta2,a.g[0],a.g[1],a.g[2],a.g[3],a.post.x,a.post.y,a.post.z,a.angle,a.exit])
        out.close()
        quit()
        return true
    return false
