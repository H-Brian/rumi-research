// Rumi Robotics. All dimensions in m before the Jolt coordinate scaling.
#include <Jolt/Jolt.h>
#include <Jolt/RegisterTypes.h>
#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemSingleThreaded.h>
#include <Jolt/Physics/PhysicsSystem.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/Collision/ObjectLayerPairFilterTable.h>
#include <Jolt/Physics/Collision/BroadPhase/BroadPhaseLayerInterfaceTable.h>
#include <Jolt/Physics/Collision/BroadPhase/ObjectVsBroadPhaseLayerFilterTable.h>
#include <Jolt/Physics/Constraints/HingeConstraint.h>
#include <Jolt/Physics/Constraints/SliderConstraint.h>
#include <algorithm>
#include <cmath>
#include <sstream>
#include <iostream>
#include <iomanip>
using namespace JPH;
constexpr float S=10.f;
constexpr double pi=3.141592653589793;
enum { Ground, Arm, Cube };
struct Case {
 int id,hz,width,yaw,shift;
 double mu,offset;
 int lower,opened,fixed,feedback;
 double sample,bias,noise,loss;
 std::string suite,name;
};
struct Sample {double x,y,z,tilt,speed; bool touch;};
struct State {double shoulder, elbow, wrist, rise, grip;};
double ramp(double t,double a,double b){
 return .5-.5*cos(pi*std::clamp((t-a)/(b-a),0.,1.));
}
State targets(const Case& c,double t,double applied){
 double r=ramp(t,2,3.8);
 double x=.36+.001*c.offset*r-.001*applied*ramp(t,3.95,4.65);
 double y=-.16+.32*r;
 double b=acos((x*x+y*y)/(.28*.28*2)-1);
 double q=atan2(y,x)-b/2;
 return {q,b,-q-b,.19*ramp(t,.7,1.8)-c.lower*.074*(ramp(t,4,4.9)-ramp(t,5.6,6.4)),
     c.opened ? 0 : .015*(ramp(t,.1,.55)-ramp(t,5.2,5.5))};
}
bool run(const Case& c, TempAllocatorImpl& mem, JobSystemSingleThreaded& jobs, bool debug){
 ObjectLayerPairFilterTable pairs(3);
 pairs.EnableCollision(Ground,Cube); pairs.EnableCollision(Arm,Cube); pairs.EnableCollision(Arm,Ground);
 BroadPhaseLayerInterfaceTable bp(3,1);
 ObjectVsBroadPhaseLayerFilterTable filter(bp,1,pairs,3);
 PhysicsSystem world;
 world.Init(64,0,128,128,bp,filter,pairs);
 world.SetGravity(Vec3(0,0,-9.81*S));
 PhysicsSettings cfg;
 cfg.mNumVelocitySteps=40;
 cfg.mNumPositionSteps=8;
 cfg.mPenetrationSlop=.00005*S;
 cfg.mSpeculativeContactDistance=.0005*S;
 cfg.mUseBodyPairContactCache=false;
 cfg.mAllowSleeping=false;
 world.SetPhysicsSettings(cfg);
 auto& bi=world.GetBodyInterface();
 auto box=[&](int layer,Vec3 half,Vec3 pos,double angle=0,float mass=0,float armature=0,float gravity=1){
   BodyCreationSettings b(new BoxShape(half*S,.00005*S),pos*S,Quat::sRotation(Vec3::sAxisZ(),angle),
                           mass?EMotionType::Dynamic:EMotionType::Static,layer);
   b.mLinearDamping=0; b.mAngularDamping=0; b.mFriction=c.mu; b.mGravityFactor=gravity; b.mRestitution=0;
   if(mass){
     b.mOverrideMassProperties=EOverrideMassProperties::CalculateInertia;
     b.mMassPropertiesOverride.mMass=mass;
     if(armature){
       b.mMassPropertiesOverride=b.GetMassProperties();
       b.mOverrideMassProperties=EOverrideMassProperties::MassAndInertiaProvided;
       for(int i=0;i<3;++i)b.mMassPropertiesOverride.mInertia(i,i)+=armature*S*S;
     }
   }
   auto* p=bi.CreateBody(b);
   bi.AddBody(p->GetID(),mass?EActivation::Activate:EActivation::DontActivate);
   return p;
 };
 auto hinge=[&](Body* parent,Body* child,Vec3 pivot,float kp,float kd,float limit){
    HingeConstraintSettings h;
    h.mPoint1=h.mPoint2=pivot*S;
    h.mHingeAxis1=h.mHingeAxis2=Vec3::sAxisZ();
    h.mNormalAxis1=h.mNormalAxis2=Vec3::sAxisX();
    h.mMotorSettings.mSpringSettings=SpringSettings(ESpringMode::StiffnessAndDamping,kp*S*S,kd*S*S);
    h.mMotorSettings.SetTorqueLimit(limit*S*S);
    auto* joint=static_cast<HingeConstraint*>(h.Create(*parent,*child));
    joint->SetMotorState(EMotorState::Position);
    world.AddConstraint(joint); return joint;
 };
 auto slider=[&](Body* parent,Body* child,Vec3 axis,float kp,float kd,float limit){
    SliderConstraintSettings s;
    s.mAutoDetectPoint=true;
    s.SetSliderAxis(axis);
    s.mMotorSettings.mSpringSettings=SpringSettings(ESpringMode::StiffnessAndDamping,kp,kd);
    s.mMotorSettings.SetForceLimit(limit*S);
    auto* joint=static_cast<SliderConstraint*>(s.Create(*parent,*child));
    joint->SetMotorState(EMotorState::Position);
    world.AddConstraint(joint); return joint;
 };
 box(Ground,{1,1,.02},{0,0,-.02});
 double a=c.width/2000.;
 for(int sign:{-1,1}){
   box(Ground,{float((.11-a)/2),.11,.01},{float(sign*(a+.11)/2),.16,.11});
   box(Ground,{float(a),float((.11-a)/2),.01},{0,float(.16+sign*(a+.11)/2),.11});
 }
 State init=targets(c,0,0);
 Vec3 base(-.36,0,.35),mid=base+Vec3(.28*cos(init.shoulder),.28*sin(init.shoulder),0), tip(0,-.16,.35);
 auto* upper=box(Arm,{.14,.018,.015},(base+mid)/2,init.shoulder,.5,.05);
 auto* lower=box(Arm,{.14,.018,.015},(mid+tip)/2,init.shoulder+init.elbow,.4,.03);
 auto* end=box(Arm,{.01,.01,.01},tip,0,.1,.005);
 auto* cross=box(Arm,{.05,.01,.006},{0,-.16,.0685},0,.3,0,0);
 auto* left=box(Arm,{.005,.015,.014},{-.034,-.16,.0205},0,.08);
 auto* right=box(Arm,{.005,.015,.014},{.034,-.16,.0205},0,.08);
 auto* cube=box(Cube,{.02,.02,.02},{float(c.shift*.001),-.16,.0201},c.yaw*pi/180,.05);
 auto* shoulder=hinge(&Body::sFixedToWorld,upper,base,800,18,35);
 auto* elbow=hinge(upper,lower,mid,500,9,25);
 auto* wrist=hinge(lower,end,tip,60,1,5);
 auto* zjoint=slider(end,cross,Vec3::sAxisZ(),3000,60,40);
 auto* gripL=slider(cross,left,Vec3::sAxisX(),900,15,8);
 auto* gripR=slider(cross,right,-Vec3::sAxisX(),900,15,8);
 Sample log[150];
 double sensed=0,applied=0;
 int cadence=c.hz/20;
 for(int i=0;i<15*c.hz/2;++i){
   State tar=targets(c,double(i)/c.hz,applied);
   shoulder->SetTargetAngle(tar.shoulder-init.shoulder);
   elbow->SetTargetAngle(tar.elbow-init.elbow);
   wrist->SetTargetAngle(tar.wrist-init.wrist);
   zjoint->SetTargetPosition(tar.rise*S);
   gripL->SetTargetPosition(tar.grip*S);
   gripR->SetTargetPosition(tar.grip*S);
   auto err=world.Update(1.0f/c.hz,1,&mem,&jobs);
   if(err!=EPhysicsUpdateError::None)std::abort();
   if(i+1==int(std::round(c.sample*c.hz))){
      sensed=cube->GetPosition().GetX()*(1000./S)+c.bias+c.noise;
      applied=c.feedback? std::copysign(std::max(0.,std::min(4.,std::abs(sensed))-c.loss),sensed):c.fixed;
   }
   if((i+1)%cadence==0){
     Vec3 pos=cube->GetPosition()*(1000/S);
     double tilt=acos(std::clamp(cube->GetRotation().RotateAxisZ().GetZ(),-1.f,1.f))*180/pi;
     bool touches=world.WereBodiesInContact(left->GetID(),cube->GetID())||world.WereBodiesInContact(right->GetID(),cube->GetID());
     int k=(i+1)/cadence-1;
     log[k]={pos.GetX(),pos.GetY()-160,pos.GetZ(),tilt,cube->GetLinearVelocity().Length()/S,touches};
     if(!std::isfinite(pos.LengthSq()+tilt+log[k].speed))std::abort();
     if(debug&&k%5==4){
       Vec3 p=(left->GetPosition()+right->GetPosition())*(500/S);
       std::cerr<<(k+1)*.05<<" cube "<<pos.GetX()<<" "<<pos.GetY()<<" "<<pos.GetZ()<<" fingers "<<p.GetX()<<" "<<p.GetY()<<" "<<p.GetZ()<<" touch "<<touches<<"\n";
     }
   }
 }
 bool lift=true;
 auto nearxy=[](Sample p){return p.x*p.x+p.y*p.y<900;};
 for(int i=36;i<40;i++)lift&=log[i].z>170;
 bool carry=lift;
 for(int i=77;i<80;i++)carry&=log[i].z>170&&nearxy(log[i]);
 bool near=carry;
 for(int i=101;i<104;i++)near&=log[i].z<140&&nearxy(log[i])&&log[i].tilt<10;
 bool done=carry;
 for(int i=144;i<150;i++)done&=log[i].z<65&&nearxy(log[i])&&log[i].speed<.02&&!log[i].touch;
 std::cout<<c.id<<','<<std::fixed<<std::setprecision(6)<<sensed<<','<<applied<<','<<lift<<','<<carry<<','<<near<<','<<done;
 for(int idx:{103,149}){
  auto p=log[idx];
  std::cout<<','<<std::setprecision(3)<<p.x<<','<<p.y<<','<<p.z<<','<<p.tilt;
 }
 std::cout<<std::endl;
 return c.suite!="control"||(c.name=="wide"?done:(c.name=="blocked"?carry&&!done:!lift&&!carry&&!done));
}
int main(int argc,char** argv){
 RegisterDefaultAllocator(); Factory::sInstance=new Factory(); RegisterTypes();
 int fails=0,controls=0;
 {
 TempAllocatorImpl mem(16*1024*1024);
 JobSystemSingleThreaded jobs(cMaxPhysicsJobs);
 std::string line;
 std::getline(std::cin,line);
 std::cout<<"id,sensed,applied,lift,carry,near,done,preX,preY,preZ,preTilt,endX,endY,endZ,endTilt\n";
 while(std::getline(std::cin,line)){
  std::replace(line.begin(),line.end(),',',' ');
  std::istringstream in(line); Case c;
  if(!(in>>c.id>>c.suite>>c.name>>c.hz>>c.width>>c.yaw>>c.shift>>c.mu>>c.offset>>c.lower>>c.opened>>c.fixed>>c.feedback>>c.sample>>c.bias>>c.noise>>c.loss))return 3;
  if(c.suite=="control")controls++;
  else if(fails||controls!=8)return 2;
  if(!run(c,mem,jobs,argc>1&&c.id==0))fails++;
 }
 }
 UnregisterTypes(); delete Factory::sInstance; Factory::sInstance=nullptr;
 return fails?2:0;
}
