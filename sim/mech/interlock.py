"""止め合い、逆回り止め、カチッと止まる所、行きすぎ、ダイヤルの止め損ないを、機構の模擬で確かめる"""
import warnings; warnings.filterwarnings('ignore')
import sys,mujoco; import numpy as np, mech_sim as M
from concurrent.futures import ProcessPoolExecutor
L7=[3,7,0,10,4,10,7]; rd=lambda a:a*6%11
def torque(s,T,t=.3):
    i=s.v['FA']; n=int(t/s.m.opt.timestep); o=s.d.qfrc_applied[i]
    for k in range(n): s.d.qfrc_applied[i]=o+(T-o)*(k+1)/n; s.step()
def a_lock(_):
    s=M.Model(ch=1); s.move('LV',0,.25); s.run(.05); s.hand(0); r=[]
    for T in(1.0,-1.0):
        f0=s.ang('FA'); s.fmax={}; torque(s,T); s.run(.2); r.append((T,round(s.ang('FA')-f0,2),'軸B',round(s.ang('FB')-3.5,2),'舌',round(s.fmax.get('lock/tong',0),1),'N','逆爪',round(s.fmax.get('tA/rp',0),1))); torque(s,0); s.run(.05)
    return 'レバーを倒したままクランクに1 N·m',r
def b_mid(_):
    r=[]
    for a in(15,40,90,180,270,330,350):
        s=M.Model(ch=1); s.move('FA',a,a/360); s.m.actuator_forcerange[s.a['LV']]=[-1.,1.]; s.m.actuator_forcelimited[s.a['LV']]=1; s.move('LV',0,.3); s.run(.1); r.append((a,round(s.ang('LV'),1)))
    return '途中でレバーを倒す(1 N·m)。-2.9度より手前なら歯はかまない',r
def c_rev(_):
    r=[]
    for a,T in[(a,T) for T in(.3,1.0) for a in(3.5,20,50,100,200,300)]:
        s=M.Model(ch=2); s.move('FA',a,max(.05,a/360)); s.run(.05); s.hand(0); f0=s.ang('FA'); torque(s,-T); s.run(.2); r.append((T,a,round(s.ang('FA')-f0,1),round(s.fmax.get('tA/rp',0),1)))
    return '逆に回す: N·m, 始めの角度, 戻った角度, 爪の力 N',r
def d_click(g):
    s=M.Model(ch=1,click_gap=g); s.hand(0); s.run(.05); i=s.v['FA']; out=None; n=int(1.5/s.m.opt.timestep)
    for k in range(n):
        s.d.qfrc_applied[i]=.6*k/n; s.step()
        if s.ang('FB')>12: out=.6*k/n; break
    r=[('抜け出す重さ N·m',None if out is None else round(out,3),'取っ手 N',None if out is None else round(out/.045,1))]
    for x in(-4,-3,-2,-1,0,1,2,4):
        s=M.Model(ch=1,click_gap=g); s.crank(); s.hand(20); s.move('FA',363.5+x+(360 if x<0 else 0) ,1.0 if x<0 else .05); s.run(.05); b=s.ang('FB'); s.hand(0); s.run(.3); r.append((x,'軸B',round((b-3.5+180)%360-180,1),'→',round((s.ang('FB')-3.5+180)%360-180,1)))
    return f'カチッと止まる所 調整すき間 {g}',r
def e_mom(g):
    r=[]
    for sp in(.5,1.0,1.5,2.0):
        s=M.Model(ch=1,click_gap=g); n=s.p; s.move('FA',340,340/360/sp); s.hand(0); s.run(1.0); r.append((sp,round(s.ang('FB')-363.5,1),round(s.ang('FA')-363.5,1)))
    return f'20度手前で手を離す 調整すき間 {g}: 回転/秒, 真上からのずれ 軸B, クランク',r
def f_over(x):
    r=[]
    for ch,mul in((1,2),(2,4)):
        s=M.Model(ch=ch); acc=bad=0
        for k in L7:
            acc=(mul*acc+k)%11; b,a,b2=s.digit(k,1.0,x); bad+=(b[0],rd(a[0]),b2[0])!=(k,acc,0)
        r.append(bad)
    return f'毎回 {x} 度行きすぎて戻す: 違う回 (2倍,4倍)/7',r
def g_dial(e):
    r=[]
    for k in(2,5,9):
        s=M.Model(ch=1); s.move('LV',0,.25); s.move('DS',(k+e)*720/33,.06*k+.05); s.run(.05); s.m.actuator_forcerange[s.a['DS']]=[0,0]; s.move('LV',-14,.25); s.run(.1); b=s.val('B'); r.append((k,b[0],round(b[1],1)))
    return f'ダイヤルを {e:+} 目ずらして止め、レバーを戻す: 狙い, 車, ずれ',r
if __name__=='__main__':
    J=[(a_lock,0),(b_mid,0),(c_rev,0)]+[(d_click,g) for g in(.3,.1,0)]+[(e_mom,g) for g in(.3,0)]+[(f_over,x) for x in(5,8,10,12,14,16)]+[(g_dial,e) for e in(-.4,-.25,.25,.4)]
    with ProcessPoolExecutor(4) as ex:
        F=[ex.submit(f,a) for f,a in J]
        for q in F:
            try: t,r=q.result(); print(t); print('    '+'\n    '.join(str(x).replace('np.float64','') for x in r),flush=True)
            except Exception as e: print('ERR',repr(e)[:300],flush=True)
