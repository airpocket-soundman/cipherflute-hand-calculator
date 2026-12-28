"""指(カム溝で出入り)が車のピンを0の位置まで運ぶ動きを、平面形状で確かめる。角度は度、運ぶ向きが+。"""
import numpy as np, sys
U=360/22
class G: # 寸法 mm
    R=22.7      # ピンの中心半径
    rp=1.35     # ピン半径
    w=1.8       # 指の幅
    r_in=20.9; r_out=23.8   # 指先の半径 (引っ込み/出)
    rc=0.4      # 指先の角の丸み
    slope=15.0  # 溝の出入りにかける角度
def ease(x,b=0.2):
    """両端だけ丸めた直線。最大の傾きは 1/(1-b)"""
    x=float(np.clip(x,0,1)); k=1/(1-b)
    if x<b: return k*x*x/(2*b)
    if x>1-b: return 1-k*(1-x)**2/(2*b)
    return k*(x-b/2)
def tip(theta,on,off,g):
    """theta: 軸の角度。on から slope 度で出て、off から slope 度で引っ込む"""
    t=(theta-on)%360; L=(off-on)%360
    s=ease
    if t<g.slope: e=s(t/g.slope)
    elif t<L: e=1
    elif t<L+g.slope: e=1-s((t-L)/g.slope)
    else: e=0
    return g.r_in+(g.r_out-g.r_in)*e
def gap(phi,rt,g):
    """指を真上に置いた座標で、角度差phi(ピン-指, 度)のピンと指先のすき間(負=重なり)"""
    x=g.R*np.sin(np.radians(phi)); y=g.R*np.cos(np.radians(phi))
    hx=g.w/2-g.rc; hy=rt-g.rc
    dx=max(abs(x)-hx,0); dy=max(y-hy,0)
    return np.hypot(dx,dy)-g.rc-g.rp
def sweep(p0,on,off,g,step=0.1,trace=False):
    """p0: ピン角(22目のうち pin0=p, pin1=p+180)。1回転ぶん。戻り: 最終角, 後ろ向きに押した量の最大"""
    p=p0; back=0; mn=9
    for th in np.arange(0,360+step/2,step):
        rt=tip(th,on,off,g)
        for k in(0,180):
            d=((p+k-th+180)%360)-180
            if abs(d)<25 and gap(d,rt,g)<0:
                if d>=0:   # 前に押す
                    while gap(d,rt,g)<0: d+=0.01; p+=0.01
                else:
                    while gap(d,rt,g)<0: d-=0.01; p-=0.01; back+=0.01
    return p,back
if __name__=="__main__":
    g=G()
    for on in [float(sys.argv[1])]:
        for off in np.arange(162,174,2.0):
            r=[];b=0
            for a in range(11):
                for e in(-3,0,3):
                    p,bk=sweep(a*U+e,on,off,g,step=0.25)
                    b=max(b,bk)
                    err=(p+90)%180-90
                    r.append(err)
            r=np.array(r)
            if b<0.5 and abs(r).max()<6: print(f"on={on} off={off} 最終ずれ {r.min():.2f}..{r.max():.2f} 後押し {b:.2f}")
