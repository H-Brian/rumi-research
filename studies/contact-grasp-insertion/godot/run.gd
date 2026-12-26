extends SceneTree
const G=9.81
const MASS=.15
const KP=500.
const KD=15.
const MAXF=8.
const SRC=-.16
const DST=.16
const PAD=Vector3(.008,.04,.020)
var cases: Array
var cells: Array = []
var tick=0
var hz=240
var out:FileAccess
var setup=false
func _initialize():
    var a=OS.get_cmdline_user_args()
    hz=int(a[0])
    Engine.physics_ticks_per_second=hz
    var dev = a.size()>1 and a[1]=="dev"
    cases=JSON.parse_string(FileAccess.get_file_as_string("res://../"+("dev_cases.json" if dev else "cases.json")))
    out=FileAccess.open("res://../"+("dev" if dev else "results")+"/Jolt-%s.csv" % hz,FileAccess.WRITE)
    out.store_line("id,t,x,y,z,speed,tilt_deg,left,right,lx,ly,lz,rx,ry,rz,force_max")
    print("Physics backend: ",ProjectSettings.get_setting("physics/3d/physics_engine"))
    call_deferred("make_world")
func g(v:Vector3)->Vector3:
    return Vector3(v.x,v.z,-v.y)
func w(v:Vector3)->Vector3:
    return Vector3(v.x,-v.z,v.y)
func smooth(t:float,a:float,b:float)->float:
    var x=clampf((t-a)/(b-a),0.,1.)
    return x*x*(3.-2.*x)
func command(c:Dictionary,t:float,side:int)->Vector3:
    var close=smooth(t,.35,1.15) if not c.open else 0.
    var opening=smooth(t,5.2,5.8)
    var gap=.080-(.080-.030)*close*(1.-opening)
    var cx=float(c.target)*smooth(t,2.9,4.)
    var y=SRC+(DST-SRC)*smooth(t,2.9,4.)
    var z=.033+(.245-.033)*smooth(t,1.5,2.5)
    if c.mode=="lower": z-=(.245-.147)*smooth(t,4.3,5.2)
    z+=(.32-(.147 if c.mode=="lower" else .245))*smooth(t,5.8,6.3)
    return Vector3(cx+side*(gap/2.+PAD.x/2.),y,z)
func make_box(org:Vector3,pos:Vector3,size:Vector3,mass:float,fr:float,pad=false):
    var b=RigidBody3D.new() if mass>0 else StaticBody3D.new()
    var material=PhysicsMaterial.new()
    material.friction=fr
    material.bounce=0.
    b.physics_material_override=material
    if mass>0:
        b.mass=mass
        b.can_sleep=false
        b.linear_damp_mode=RigidBody3D.DAMP_MODE_REPLACE
        b.angular_damp_mode=RigidBody3D.DAMP_MODE_REPLACE
        b.linear_damp=0.
        b.angular_damp=0.
        b.freeze=true
        b.contact_monitor=true
        b.max_contacts_reported=16
        if pad:
            b.axis_lock_angular_x=true
            b.axis_lock_angular_y=true
            b.axis_lock_angular_z=true
    var col=CollisionShape3D.new()
    var shape=BoxShape3D.new()
    shape.size=Vector3(size.x,size.z,size.y)
    col.shape=shape
    b.add_child(col)
    b.position=org+g(pos)
    root.add_child(b)
    return b
func make_world():
    for c in cases:
        var i=int(c.id)
        var org=Vector3((i%8-3.5)*1.,0.,(int(i/8)-3.5)*1.)
        var width=float(c.width)
        var span=(.2-width)/2.
        make_box(org,Vector3(0,0,-.01),Vector3(.6,.65,.02),0.,.5)
        for sg in [-1,1]:
            make_box(org,Vector3(sg*(width+span)/2.,DST,.11),Vector3(span,.2,.02),0.,.5)
            make_box(org,Vector3(0,DST+sg*(width+span)/2.,.11),Vector3(width,span,.02),0.,.5)
        var obj=make_box(org,Vector3(float(c.start),SRC,.02),Vector3(.04,.04,.04),.05,float(c.mu))
        obj.rotation.y=deg_to_rad(float(c.yaw))
        var l=make_box(org,command(c,0.,-1),PAD,MASS,float(c.mu),true)
        var r=make_box(org,command(c,0.,1),PAD,MASS,float(c.mu),true)
        cells.append({"org":org,"obj":obj,"l":l,"r":r,"c":c})
    setup=true
func _physics_process(_delta:float)->bool:
    if not setup: return false
    var t=float(tick)/hz
    for cell in cells:
        var c=cell.c
        var obj:RigidBody3D=cell.obj
        var org:Vector3=cell.org
        var l:RigidBody3D=cell.l
        var r:RigidBody3D=cell.r
        var ps=[w(l.global_position-org),w(r.global_position-org)]
        var maxf=0.
        for j in range(2):
            var pad:RigidBody3D=[l,r][j]
            var side=[-1,1][j]
            var dest=command(c,t,side)
            var v=(command(c,t+1./hz,side)-dest)*hz
            var raw=KP*(dest-ps[j])+KD*(v-w(pad.linear_velocity))+Vector3(0,0,MASS*G)
            var force=raw.clamp(Vector3.ONE*-MAXF,Vector3.ONE*MAXF)
            maxf=maxf if maxf>maxf3(force.abs()) else maxf3(force.abs())
            if tick==0:pad.freeze=false
            pad.apply_central_force(g(force))
            if pad.rotation.length()>.001:
                push_error("Finger rotation lock failed")
                quit(1)
                return true
        if tick%(hz/20)==0:
            var p=w(obj.global_position-org)
            var up=obj.global_transform.basis.y
            var contacts=obj.get_colliding_bodies()
            out.store_line("%d,%.3f,%.6f,%.6f,%.6f,%.6f,%.4f,%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.4f" % [int(c.id),t,p.x,p.y,p.z,obj.linear_velocity.length(),rad_to_deg(acos(clampf(up.y,-1.,1.))),int(l in contacts),int(r in contacts),ps[0].x,ps[0].y,ps[0].z,ps[1].x,ps[1].y,ps[1].z,maxf])
        if tick==0:obj.freeze=false
    if tick==int(7.5*hz):
        out.close()
        quit()
        return true
    tick+=1
    return false
func maxf3(v:Vector3)->float:
    return maxf(v.x,maxf(v.y,v.z))
