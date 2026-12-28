"""31個の例と7個の例を接触の模擬に通す。使い方: python3 examples.py [回転/秒] [ずれ度] [種]"""
import sys,json; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, contact_sim as cs
import mujoco
FMAX=[0,0]; _o=mujoco.mj_step; _n=[0]
def _step(m,d):   # 指が出っ張りを押す力と、突起が溝から受ける半径方向の力の最大
    _o(m,d); _n[0]+=1
    if _n[0]%5: return
    f=np.zeros(6)
    for i in range(d.ncon):
        c=d.contact[i]; nm=[m.geom(int(q)).name for q in(c.geom1,c.geom2)]
        if any('pin' in x or 'lug' in x for x in nm): mujoco.mj_contactForce(m,d,i,f); FMAX[0]=max(FMAX[0],float(np.linalg.norm(f[:3])))
    FMAX[1]=max(FMAX[1],float(np.abs(d.actuator_force[2:4]).max()))
cs.mujoco.mj_step=_step
sp,jit,seed=float(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3])
L31=[1,5,8,8,10,1,3,9,9,8,6,9,8,7,9,7,3,0,9,1,1,4,1,7,0,10,7,10,5,5,3]; L7=[3,7,0,10,4,10,7]
R=np.random.default_rng(seed); out={}
for name,v in(('7個',L7),('31個',L31)):
    W=[]; bad=0
    for ch,m in((1,2),(2,4)):
        s=cs.Sim(ch,R,jit,sp); acc=0; w=[]
        for k in v:
            acc=(m*acc+k)%11; b,a,b2=s.digit(k); w.append(cs.acc_read(a)); bad+=(b,w[-1],b2)!=(k,acc,0)
        W.append(w)
    out[name]=dict(digits=v,x2=W[0],x4=W[1],mismatch=bad); print(name,'最後',W[0][-1],W[1][-1],'1つ手前',W[0][-2],W[1][-2],'コードと違う回',bad,flush=True)
print('最大の力 N 指→出っ張り %.1f 溝→突起 %.1f'%tuple(FMAX)); out['fmax']=FMAX
json.dump(out,open(f'examples_{sp}_{jit}_{seed}.json','w'),ensure_ascii=False)
