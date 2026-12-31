"""Common simulated observations, public comparison policies, and offline scoring."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from design import cases

class Trials:
    def __init__(self, root, engine, split):
        self.engine=engine
        self.case=pd.DataFrame(cases(split))
        p=Path(root)/(engine+'-'+split)/'all.csv'
        t=pd.read_csv(p).sort_values(['id','first','retry'])
        n=len(self.case)
        assert len(t)==n*20 and not t.isna().any().any()
        def col(c):return t[c].to_numpy().reshape(n,4,5)
        assert (col('id')==np.arange(n)[:,None,None]).all()
        assert (col('first')==np.arange(4)[None,:,None]).all()
        assert (col('retry')==np.arange(-1,4)[None,None,:]).all()
        for c in ['h1','dx','dz','theta2','g1','g2','g3','g4','post_x','post_y','post_z','post_yaw']:
            assert np.all(col(c)==col(c)[:,:,[0]]), c
        self.initial=self.case[['mw','md','theta','q']].to_numpy()
        self.after=np.stack([col(c)[:,:,0] for c in ['dx','dz','theta2','g1','g2','g3','g4']],axis=-1)
        self.one=col('h1')[:,:,0]>=70
        self.done=self.one[:,:,None] | (col('h2')>=70)
        self.exit=col('exit')
        self.h1=col('h1')
        self.h2=col('h2')
        assert np.array_equal(self.h2==-1,np.broadcast_to(self.one[...,None],self.h2.shape))
        assert not np.any((self.exit!=0)&self.done)
        self.idx=np.arange(n)
    def labels(self,pair):
        a,b=pair
        first=self.one[self.idx,a].astype(int)
        done=self.done[self.idx,a,b].astype(int)
        seconds=2+2.25*(1-first)+3*done+10*(1-done)
        return first,done,seconds
    def rank(self,pair):
        first,done,time=self.labels(pair)
        return int(done.sum()),int(first.sum())
    def fixed(self,a,b):return np.full(len(self.idx),a),np.full(len(self.idx),b)
    def rows(self,method,pair):
        first,done,seconds=self.labels(pair)
        for i in self.idx:
            yield [self.engine,i,'new' if self.case.new[i] else 'familiar',method,first[i],done[i]-first[i],seconds[i]]

def rule(x,z,threshold,wide,normal,again):
    # Turn across a narrow edge. Otherwise pick one of two face approaches.
    w,d,yaw,q=x.T
    a=np.where(w<threshold,wide,normal)
    b=np.where(w<threshold,4,again)
    return a,b

def features(x):
    return np.column_stack([x[:,0],x[:,1],np.abs(x[:,2]),x[:,3]])

class Controls:
    def fit(self,train,dev):
        self.pair=max(((a,b) for a in range(4) for b in range(5)),key=lambda ab:dev.rank(dev.fixed(*ab)))
        grid=((t,3,a,b) for t in (19,22,25,28,31,34,37,42) for a in range(4) for b in range(5))
        self.rule=max(grid,key=lambda par:dev.rank(rule(dev.initial,dev.after,*par)))
        self.net=make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(20,),activation='tanh',random_state=447,max_iter=700))
        x=np.vstack([features(t.initial) for t in train])
        y=np.concatenate([t.done.reshape(len(t.idx),20) for t in train])
        self.net.fit(x,y)
        return self
    def predict(self,t):
        a=self.net.predict(features(t.initial)).argmax(axis=1)
        return dict(repeat=t.fixed(0,0),reaim=t.fixed(0,1),fixed=t.fixed(*self.pair),
                    heuristic=rule(t.initial,t.after,*self.rule),learned=(a//5,a%5))
