"""カチッと止まるばねの手ごたえの見積もり(幾何 + 片持ちばりの式 + 摩擦)。印刷品の実測ではない。
調整ボルトは板ばねの根もと側の支え。すき間 gap mm を詰めるほど、早く当たって硬くなる。真上で止まっている間は押さない。"""
import numpy as np, math
from shapely.geometry import Point,Polygon,LineString
def run(t=2.4,gap=0.1,w=7,L=27.0,a=9.0,E=2000.,mu=.35,show=True):
    I=w*t**3/12; disc=Point(0,0).buffer(20,720).difference(Polygon([(17.47,0),(20.8,3.33),(20.8,-3.33)])).buffer(1.999,180)
    ph=np.arange(-14,14.01,.1); r=[]
    for p in ph:
        b=math.radians(p); g=disc.intersection(LineString([(10*math.cos(b),10*math.sin(b)),(30*math.cos(b),30*math.sin(b))]))
        r.append(max(math.hypot(*c) for q in getattr(g,'geoms',[g]) for c in q.coords))
    r=np.array(r); y=r-r.min(); k=3*E*I/L**3; kp=3*E*I/((L-a)**2*(L-a+.75*a))
    y0=gap/(a*a*(3*L-a)/(2*L**3))          # この持ち上がりでボルトに当たる
    F=np.where(y<y0,k*y,k*min(y0,99)+kp*(y-y0)); s=np.gradient(r,np.radians(ph))
    T=F*s*1e-3; f=mu*F*20*np.sqrt(1+(s/20)**2)*1e-3; m=(ph>=0)&(ph<9)
    M=np.where(y<y0,F*L,np.maximum(F*(L-a),0)).max(); sg=6*M/(w*t*t); Wk=((T+f)[m].sum())*math.radians(.1)*1e3
    if show: print(f'厚み{t} すき間{gap}: 持ち上がり{y.max():.2f}mm 山の力{F.max():.1f}N 抜け出す重さ{(T+f).max():.3f}N·m(取っ手{(T+f).max()/.045:.1f}N) 円周の引きずり{mu*F.max()*.02/.045:.1f}N 引き込み{(-T-f).max()/.045:.1f}N 抜けるのに要る仕事{Wk:.1f}mJ 曲げ{sg:.0f}MPa')
    return ph,r,T,f,Wk
if __name__=='__main__':
    for t in(2.4,):
        for g in(.3,.2,.1,0): run(t,g)
    ph,r,T,f,W=run(show=False); lo=ph[(T>1e-4)|(T<-1e-4)]; print('くぼみの効く角度',lo.min().round(1),lo.max().round(1))
