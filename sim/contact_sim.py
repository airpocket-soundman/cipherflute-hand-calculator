"""照合機の接触の模擬 (MuJoCo)。
接触で解くもの: 指とピン、ラチェットの爪と歯、位置決めの止めと22の歯。
式で結ぶもの: 歯車のかみ合い(歯数比)、指の出入り(カム溝の形)、2本の軸(1:1)。
使い方: python3 contact_sim.py [回転/秒] [例の数] [長さ] [ずれの大きさ度]"""
import numpy as np, mujoco, sys, time
sys.path.insert(0,'.')
from finger2d import G,tip
U=360/22; D=np.pi/180
P=dict(on=5.0,off=170.0,           # 指の出入り(度)
       det_pre=1.6,det_k=700.0,    # 止めの押し N, N/m
       paw_lead=4.0,               # 爪が歯に落ちるための余裕(度)
       paw_k=0.0425,paw_pre=0.0,   # 爪のばね N·m/rad と、遊びでの押し(度)。3.5×1.1 mm、長さ22 mmの PETG から見積もり。押し0は軽く触れるだけ
       mu=0.4)   # PETG どうし。前の版(PLA)は0.3
g=G()
def prism(name,poly,x0,x1):
    v=[]
    for x in(x0,x1):
        for r,ph in poly: v+= [x*1e-3, r*1e-3*np.sin(ph*D), r*1e-3*np.cos(ph*D)]   # 角度+は z→y (x軸まわり負) 
    return f'<mesh name="{name}" vertex="{" ".join(f"{q:.7f}" for q in v)}"/>'
def build(ch, rng=None, jit=0.0, speed=1.0):
    r1,r2={1:(1,2),2:(2,2)}[ch]
    j=lambda s=1.0:(0 if rng is None else rng.uniform(-jit,jit)*s)
    ass=[];
    # 22の歯(止め), ラチェットの内歯
    ass.append(prism("tooth",[(23.4,-U/2),(25.5,-U*.1),(25.5,U*.1),(23.4,U/2)],0,4))
    ass.append(prism("rat",[(21.3,0),(19.6,U),(21.3,U)],0,4))
    def wheel(n,y):
        s=f'<body name="{n}" pos="0 {y} 0"><joint name="{n}" axis="-1 0 0" damping="2e-6" frictionloss="0.002"/>'
        s+='<inertial pos="0 0 0" mass="0.03" diaginertia="9e-6 5e-6 5e-6"/>'
        for k in(0,180):
            a=k+j(.3)
            s+=f'<geom name="{n}pin{k}" class="pin" type="cylinder" size="{g.rp*1e-3} 0.0018" pos="0.0115 {g.R*1e-3*np.sin(a*D)} {g.R*1e-3*np.cos(a*D)}" euler="0 90 0"/>'
            s+=f'<geom name="{n}lug{k}" class="pin" type="box" size="0.0018 {g.rp*1e-3} 0.0011" pos="0.0115 {23.7e-3*np.sin(a*D)} {23.7e-3*np.cos(a*D)}" euler="{-a} 0 0"/>'   # 出っ張りを外の輪につなぐ部分
        for i in range(22):
            # 止めは下(180度)から当たる: 谷が目の位置に来るよう歯を半目ずらす
            s+=f'<geom class="tooth" type="mesh" mesh="tooth" pos="0.022 0 0" euler="{-(i+.5)*U} 0 0"/>'
            s+=f'<geom class="rat" type="mesh" mesh="rat" pos="0.016 0 0" euler="{-i*U} 0 0"/>'
        return s+'</body>'
    def loose(n,y):   # 空回り歯車: 爪2本。爪先は目の位置で歯の面から paw_lead 度手前
        s=f'<body name="{n}" pos="0 {y} 0"><joint name="{n}" axis="-1 0 0" damping="1e-6"/><inertial pos="0 0 0" mass="0.015" diaginertia="3e-6 2e-6 2e-6"/>'
        for q in range(2):
            a0=180*q+P["paw_lead"]+j(1.0)
            tipp=np.array([20.6*np.sin(a0*D),20.6*np.cos(a0*D)]); h=a0+42
            hin=np.array([13.5*np.sin(h*D),13.5*np.cos(h*D)])
            c=(tipp-hin); L=np.linalg.norm(c); 
            s+=f'<body name="{n}p{q}" pos="0.018 {hin[0]*1e-3} {hin[1]*1e-3}"><joint name="{n}p{q}" axis="-1 0 0" stiffness="{P["paw_k"]}" springref="{P["paw_pre"]+j(.4)}" damping="2e-6" range="-40 6" limited="true"/><inertial pos="0 0 0" mass="0.0006" diaginertia="4e-8 4e-8 4e-8"/>'
            s+=f'<geom class="pawl" type="capsule" fromto="0 0 0 0 {c[0]*(1-0.55/L)*1e-3} {c[1]*(1-0.55/L)*1e-3}" size="0.00055"/></body>'
        return s+'</body>'
    def finger(n,y):
        return f'<body name="F{n}" pos="0 {y} 0"><joint name="F{n}" axis="-1 0 0"/><inertial pos="0 0 0" mass="0.02" diaginertia="4e-6 3e-6 3e-6"/><body name="S{n}"><joint name="S{n}" type="slide" axis="0 0 1"/><geom class="tongue" type="box" size="0.0015 {g.w/2*1e-3} 0.004" pos="0.0115 0 {(-4)*1e-3}" mass="0.002"/></body></body>'
    def detent(n,y):
        r0=25.5+0.0
        return f'<body name="D{n}" pos="0.024 {y+ j(.2)*1e-3*0.4} -0.0263"><joint name="D{n}" type="slide" axis="0 0 1" stiffness="{P["det_k"]}" springref="{0.0263-0.02503+P["det_pre"]/P["det_k"]+j(.2)*1e-3}" damping="0.3"/><geom class="det" type="cylinder" size="0.0013 0.0018" euler="0 90 0" mass="0.0008"/></body>'
    ya,yb=0.0,0.0525
    xml=f'''<mujoco><compiler angle="degree" autolimits="true"/><option timestep="0.0002" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic" iterations="30"/>
<size memory="40M"/><default><geom contype="0" conaffinity="0" friction="{P['mu']} 0.0 0.0" condim="3" solref="0.0008 1" solimp="0.95 0.99 0.0001"/>
<default class="pin"><geom contype="1" conaffinity="0"/></default><default class="tongue"><geom contype="0" conaffinity="1"/></default>
<default class="tooth"><geom contype="2" conaffinity="0" mass="0"/></default><default class="det"><geom contype="0" conaffinity="2"/></default>
<default class="rat"><geom contype="4" conaffinity="0" mass="0"/></default><default class="pawl"><geom contype="0" conaffinity="4"/></default></default>
<asset>{"".join(ass)}</asset><worldbody>{wheel("A",ya)}{loose("GA",ya)}{finger("A",ya)}{detent("A",ya)}{wheel("B",yb)}{loose("GB",yb)}{finger("B",yb)}{detent("B",yb)}</worldbody>
<equality><joint joint1="GB" joint2="A" polycoef="0 {-r1} 0 0 0" solref="0.0008 1"/><joint joint1="GA" joint2="B" polycoef="0 {-r2} 0 0 0" solref="0.0008 1"/></equality>
<actuator><position name="FA" joint="FA" kp="60" kv="0.05"/><position name="FB" joint="FB" kp="60" kv="0.05"/><position name="SA" joint="SA" kp="60000" kv="12"/><position name="SB" joint="SB" kp="60000" kv="12"/></actuator></mujoco>'''
    return xml
class Sim:
    def __init__(s,ch,rng=None,jit=0,speed=1.0):
        s.m=mujoco.MjModel.from_xml_string(build(ch,rng,jit)); s.d=mujoco.MjData(s.m); s.ch=ch; s.speed=speed; s.th=4.0
        s.q={n:s.m.jnt_qposadr[mujoco.mj_name2id(s.m,mujoco.mjtObj.mjOBJ_JOINT,n)] for n in("A","B","FA","FB","SA","SB","GA","GB")}
        s.set(4.0); s.d.qpos[s.q["FA"]]=4*D; s.d.qpos[s.q["FB"]]=(4-180)*D
        for n,o in(("SA",0),("SB",180)): s.d.qpos[s.q[n]]=tip(4.0-o,P["on"],P["off"],g)*1e-3
        s.run(0.15); s.tmax=0; s.err=[]
    def set(s,th):
        s.d.ctrl[0]=th*D; s.d.ctrl[1]=(th-180)*D
        s.d.ctrl[2]=tip(th,P["on"],P["off"],g)*1e-3; s.d.ctrl[3]=tip(th-180,P["on"],P["off"],g)*1e-3
    def ang(s,n): return s.d.qpos[s.q[n]]/D
    def run(s,t):
        for _ in range(int(t/s.m.opt.timestep)): mujoco.mj_step(s.m,s.d)
    def crank(s):
        n=int(1/s.speed/s.m.opt.timestep); t0=s.th
        for i in range(n):
            s.set(t0+360*(i+1)/n); mujoco.mj_step(s.m,s.d); s.tmax=max(s.tmax,abs(s.d.actuator_force[0]),abs(s.d.actuator_force[1]))
        s.th=t0+360; s.run(0.08)
    def dial(s,k):   # つまみ: 車Bを運ぶ向きの逆へ k 目
        n=int(0.06*k/s.m.opt.timestep); i=s.q["B"]; v=s.m.jnt_dofadr[mujoco.mj_name2id(s.m,mujoco.mjtObj.mjOBJ_JOINT,"B")]
        b0=s.d.qpos[i]
        for t in range(n):
            tgt=b0-k*U*D*(t+1)/n; s.d.qfrc_applied[v]=np.clip(6*(tgt-s.d.qpos[i])-0.004*s.d.qvel[v],-.25,.25); mujoco.mj_step(s.m,s.d)
        s.d.qfrc_applied[v]=0; s.run(0.06)
    def val(s,n):
        x=-s.ang(n)/U; k=round(x); s.err.append((x-k)*U); return k%11
    def digit(s,k):
        s.dial(k) if k else None; b=s.val("B"); s.crank(); a=s.val("A"); return b,a,s.val("B")
def acc_read(a): return a*6%11      # 車Aには 2acc が入っている → 窓の数字は acc
if __name__=="__main__":
    speed=float(sys.argv[1]) if len(sys.argv)>1 else 1; N=int(sys.argv[2]) if len(sys.argv)>2 else 1; L=int(sys.argv[3]) if len(sys.argv)>3 else 7; jit=float(sys.argv[4]) if len(sys.argv)>4 else 0
    ex=[3,7,0,10,4,10,7]; R=np.random.default_rng(5); ok=tot=0; t=time.time()
    for c in range(N):
        v=ex if (c==0 and L==7) else [int(x) for x in R.integers(0,11,L)]
        for ch,mul in((1,2),(2,4)):
            s=Sim(ch,R if jit else None,jit,speed); acc=0; bad=None
            for i,k in enumerate(v):
                acc=(mul*acc+k)%11; b,a,b2=s.digit(k); tot+=1
                if (b,acc_read(a),b2)!=(k,acc,0): bad=(i,k,"B",b,"A",acc_read(a),"正",acc,"B後",b2); break
                ok+=1
            print("例",c,"系統",mul,"倍", v if L<12 else f"{L}記号","不一致"+str(bad) if bad else f"全部一致 最後 {acc}",f"目からのずれ最大 {max(map(abs,s.err)):.2f}度 軸トルク最大 {s.tmax*1000:.0f} N·mm",flush=True)
    print(ok,"/",tot,f"{time.time()-t:.0f}秒")
