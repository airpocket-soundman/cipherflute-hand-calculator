"""行きすぎて戻したときの模擬。毎回、真上から X 度行きすぎて、真上まで引き戻し、次の数字を入れる。使い方: overshoot.py X [種]"""
import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, mujoco, contact_sim as cs
X=float(sys.argv[1]); R=np.random.default_rng(int(sys.argv[2]) if len(sys.argv)>2 else 1)
def sweep(s,a,b,rate=360.):
    n=max(1,int(abs(b-a)/rate/s.m.opt.timestep))
    for i in range(n): s.set(a+(b-a)*(i+1)/n); mujoco.mj_step(s.m,s.d)
L31=[1,5,8,8,10,1,3,9,9,8,6,9,8,7,9,7,3,0,9,1,1,4,1,7,0,10,7,10,5,5,3]; L7=[3,7,0,10,4,10,7]
for name,v in(('7個',L7),('31個',L31)):
    for ch,mul in((1,2),(2,4)):
        s=cs.Sim(ch,R,1.0,1.0); s.set(3.5); s.th=3.5; s.run(.05); acc=0; bad=0; mv=0
        for k in v:
            acc=(mul*acc+k)%11
            if k: s.dial(k)
            b=s.val('B'); t=s.th; sweep(s,t,t+360); s.run(.05); a0,b0=s.ang('A'),s.ang('B')
            sweep(s,t+360,t+360+X); mv=max(mv,abs(s.ang('A')-a0),abs(s.ang('B')-b0)); sweep(s,t+360+X,t+360); s.th=t+360; s.run(.08)
            a=s.val('A'); bad+=(b,cs.acc_read(a),s.val('B'))!=(k,acc,0)
        print(X,name,mul,'倍 違う回',bad,'最後',acc,f'行きすぎ中に車が動いた最大 {mv:.1f}度',flush=True)
