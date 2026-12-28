"""歯車の遊び、軸のがた、印刷の太り、軸の間隔、摩擦、速さを振って、窓の数字がコードと合うかを調べる。
使い方: python3 sweep.py 出力.json [数字の数]   (形は環境変数 CALC_BUILT)"""
import warnings; warnings.filterwarnings('ignore')
import sys,json,time; import numpy as np, mech_sim as M
from concurrent.futures import ProcessPoolExecutor
L31=[1,5,8,8,10,1,3,9,9,8,6,9,8,7,9,7,3,0,9,1,1,4,1,7,0,10,7,10,5,5,3]; L7=[3,7,0,10,4,10,7]
BASE=[dict(),dict(play=1.5),dict(play=2.0),dict(play=.5),dict(grow=.05),dict(grow=.1),dict(grow=-.05),dict(grow=-.1),dict(dc=.2),dict(dc=-.2),dict(mu=.25),dict(mu=.55),dict(speed=.5),dict(speed=1.5),dict(jit=1.5,seed=1),dict(jit=1.5,seed=2),dict(grow=-.05,play=1.5,dc=.1,jit=1.5,seed=3),dict(grow=.05,play=.75,dc=-.1,jit=1.5,seed=4)]
def run(a):
    kw,ch,v=a; kw=dict(kw); sp=kw.pop('speed',1.0); mul={1:2,2:4}[ch]
    try:
        s=M.Model(ch=ch,**kw); acc=0; bad=0; first=None; wa=wb=0; w=[]
        for i,k in enumerate(v):
            acc=(mul*acc+k)%11; b,x,b2=s.digit(k,sp); r=x[0]*6%11; w.append(r); ok=(b[0],r,b2[0])==(k,acc,0); bad+=not ok
            if not ok and first is None: first=(i,k,b,r,acc,b2)
            wa=max(wa,abs(x[1])); wb=max(wb,abs(b[1]),abs(b2[1]))
        return dict(kw=a[0],ch=ch,n=len(v),bad=bad,first=str(first),devA=round(wa,2),devB=round(wb,2),last=w[-2:],windows=w,fmax={k:round(q,1) for k,q in s.fmax.items()})
    except Exception as e: return dict(kw=a[0],ch=ch,n=len(v),bad=-1,first=repr(e)[:200])
if __name__=='__main__':
    n=int(sys.argv[2]) if len(sys.argv)>2 else 12; v=(L7+L31)[:n]; jobs=[(k,c,v) for k in BASE for c in(1,2)]; out=[]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(run,jobs): out.append(r); print(r['kw'],r['ch'],'違う回',r['bad'],'/',r['n'],r.get('devA'),r.get('devB'),r['first'] if r['bad'] else '',flush=True)
    json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,indent=0,default=float)
