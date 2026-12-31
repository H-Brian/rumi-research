"""Public simulated starts and instrument errors. All lengths in mm."""
from random import Random


SPLITS={'smoke':(8831,64),'train':(331081,768),'dev':(79571,256),'test':(912335,512),
        'vartrain':(543221,512),'stress':(61735,512)}
ACTIONS=['square','align','gentle','turn']
RETRIES=['repeat']+ACTIONS
def cases(split):
    seed,n=SPLITS[split]
    r=Random(seed)
    for i in range(n):
        # Equal numbers from each shape family, with new dimensions in half the test.
        new=split=='test' and (i//2)%2==1
        w,d=([(31,31),(32,57)] if new else [(40,40),(33,48)])[i%2]
        if split=='vartrain':
            w,d=r.choice([(17,43),(23,52),(28,63),(45,52)])
        if split=='stress':
            new=(i//2)%2==1
            w,d=([(18,52),(27,60)] if new else [(17,43),(28,63)])[i%2]
        yaw=r.uniform(-44,44)
        sigma=r.choice([13,20,26,31] if split in ('vartrain','stress') else [4,9,16,24])
        # One observed reference frame. The initial measured center is the origin.
        # Persistent bias shared by both observations, plus independent jitter.
        bx,bz=(r.gauss(0,.55*sigma) for _ in range(2))
        x,z=(-v-r.gauss(0,.84*sigma) for v in (bx,bz))
        u,v=(v+r.gauss(0,.84*sigma) for v in (bx,bz))
        yield dict(id=i,w=w,d=d,new=int(new),yaw=yaw,x=x,z=z,mu=r.choice([.23,.36,.56,.8]),
                   mass=r.choice([.04,.075,.105]),q=sigma,u=u,v=v,
                   theta=yaw+r.gauss(0,6),turnerr=r.gauss(0,6),
                   mw=w+r.gauss(0,2),md=d+r.gauss(0,2),
                   enc=[r.gauss(0,.6) for _ in range(4)])
