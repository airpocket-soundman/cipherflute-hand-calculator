"""機構の模擬。3Dモデルの部品の断面をそのまま使い、歯車の歯、指の溝、ラチェット、ダイヤル、レバー、
逆回り止め、カチッと止まるばねを、すべて接触で動かす (MuJoCo)。歯数比などの式は使わない。
動かすのは、クランク(手のばねごし)、レバー、ダイヤルの3つだけ。
部品の形: world.py が、3Dモデルを書き出した JSON から x=一定 の断面を取り出す。"""
import os,sys,math; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, mujoco
from shapely.geometry import Polygon,Point,MultiPolygon
from shapely.affinity import rotate,translate
import world
from world import sec
U=360/22; D=np.pi/180
AX=dict(A=(0,0),B=(-52.5,0),I=(-26.25,17.41))
def pol(o,r,a): return (o[0]+r*math.sin(a*D),o[1]+r*math.cos(a*D))
def ang(p,o=(0,0)): return math.degrees(math.atan2(p[0]-o[0],p[1]-o[1]))
DEF=dict(ch=1,play=1.0,grow=0.0,dc=0.0,mu=0.4,kh=20.0,dt=2e-4,seed=0,jit=0.0,click_k=2460.0,click_k2=6040.0,click_gap=0.1,det_pre=1.6,det_k=700.0,timing_grow=0.0,lever=True,stop=3.0)
class Model:
    def __init__(s,**kw):
        s.p=dict(DEF); s.p.update(kw); p=s.p; s.R=np.random.default_rng(p['seed']); s.sd={1:'l',2:'r'}[p['ch']]
        s.sg={1:-1,2:1}[p['ch']]; s.mesh={}; s.nm=0; s.build()
    def j(s,a=1.0): return s.R.uniform(-1,1)*s.p['jit']*a
    # ---- 形 ----
    def prism(s,poly,o,rot=0.0,h=1.5):
        """凸の多角形 → 中心 o、角度 rot を0にした局所座標の柱"""
        q=np.array(Polygon(poly).convex_hull.exterior.coords[:-1] if not hasattr(poly,'exterior') else poly.convex_hull.exterior.coords[:-1])-np.array(o)
        c,n=math.cos(rot*D),math.sin(rot*D); q=np.c_[q[:,0]*c-q[:,1]*n, q[:,0]*n+q[:,1]*c]   # φ+ は上→奥。局所へは +rot だけ戻す
        s.nm+=1; name=f'm{s.nm}'; v=[]
        for x in(-h,h): v+=[f'{x*1e-3:.6f} {a*1e-3:.7f} {b*1e-3:.7f}' for a,b in q]
        cen=np.array(Polygon(q).representative_point().coords[0])
        s.mesh[name]=f'<mesh name="{name}" vertex="{" ".join(v)}" inertia="convex"/>'; return name
    def geoms(s,polys,o,cls,rot=0.0,tag=''): return ''.join(f'<geom name="{tag}{i}" class="{cls}" type="mesh" mesh="{s.prism(q,o,rot)}"/>' for i,q in enumerate(polys))
    def teeth(s,poly,o,n,rin,inner=False,grow=None):
        """歯を1枚ずつの凸の形に分ける"""
        g=s.p['grow'] if grow is None else grow; poly=poly.buffer(g,join_style=1) if g else poly
        ring=np.array((max(poly.geoms,key=lambda q:q.area) if isinstance(poly,MultiPolygon) else poly).exterior.coords)
        r=np.hypot(*(ring-np.array(o)).T); a=np.degrees(np.arctan2(ring[:,0]-o[0],ring[:,1]-o[1]))
        ph=math.degrees(np.angle(np.sum(np.exp(1j*n*a[r>r.max()-.03]*D))))/n; out=[]
        for k in range(n):
            c=ph+k*360/n; w=180/n
            sect=Polygon([pol(o,rin,c-w),pol(o,rin,c),pol(o,rin,c+w),pol(o,r.max()*1.1,c+w),pol(o,r.max()*1.1,c),pol(o,r.max()*1.1,c-w)])
            q=poly.intersection(sect); q=max(q.geoms,key=lambda t:t.area) if hasattr(q,'geoms') else q
            s.exc=max(getattr(s,'exc',0),q.convex_hull.area-q.area); out.append(q.convex_hull.simplify(.002))
        return out
    def build(s):
        p=s.p; sd,sg=s.sd,s.sg; A,B,I=AX['A'],AX['B'],AX['I']; B=(B[0]-p['dc'],B[1]); s.B=B; mvB=lambda q:translate(q,-p['dc'],0)
        G=p['grow']; TG=p['timing_grow'] or G; rest=3.5; G_=s.geoms; X=''
        cl=lambda c: max(.02,(c-2*G)*p['play'])      # 半径のすき間。太ると軸も穴も太る
        cS=cl(.15); cW=cl(.15); cL=cl(.2); s.cl=(cS,cW,cL)
        jy=lambda n,d=.02:f'<joint name="{n}y" type="slide" axis="0 1 0" damping="{d*20}"/><joint name="{n}z" type="slide" axis="0 0 1" damping="{d*20}"/>'
        hin=lambda n,fr,da=2e-6:f'<joint name="{n}" axis="-1 0 0" frictionloss="{fr}" damping="{da}"/>'
        iner=lambda m,i:f'<inertial pos="0 0 0" mass="{m}" diaginertia="{i} {i} {i}"/>'
        ps=lambda o,x=0:f'{x} {o[0]*1e-3:.7f} {o[1]*1e-3:.7f}'
        # ---- 軸 A, B と同期歯車、指 ----
        zA=40 if sd=='r' else 30; tA=s.teeth(sec('timing_a',49),A,18,14.2,grow=TG); tI=s.teeth(sec('idler',49),I,18,14.2,grow=TG); tB=s.teeth(mvB(sec('timing_b',49)),B,18,14.2,grow=TG)
        fx=2.6*sg; px=12.0*sg; fin={}
        for k,o,ph in(('a',A,0),('b',B,180)):
            post=sec(f'finger_{k}{sd}',fx); pr=sec(f'finger_{k}{sd}',px)
            if k=='b': post,pr=mvB(post),mvB(pr)
            c=np.array(post.centroid.coords[0]); a0=rest+ph; rp=math.hypot(c[0]-o[0],c[1]-o[1])
            loc=lambda q:rotate(translate(q,-o[0],-o[1]),0)
            u=(math.sin(a0*D),math.cos(a0*D)); prg=pr.buffer(G,join_style=2) if G else pr
            fin[k]=(f'<body name="S{k}"><joint name="S{k}" type="slide" axis="0 {u[0]*0+math.sin(ph*D):.6f} {math.cos(ph*D):.6f}" damping="0.4"/><joint name="L{k}" type="slide" axis="0 {math.cos(ph*D):.6f} {-math.sin(ph*D):.6f}" range="{-cl(.15)*1e-3} {cl(.15)*1e-3}" limited="true" solreflimit="0.0008 1" solimplimit="0.95 0.99 0.0001" damping="0.4" frictionloss="0.2"/>{iner(.002,1e-7)}'
              f'<geom name="post{k}" class="post{k}" type="cylinder" size="{(math.sqrt(post.area/math.pi)+G)*1e-3:.6f} 0.0015" euler="0 90 0" pos="0 {rp*math.sin(ph*D)*1e-3:.7f} {rp*math.cos(ph*D)*1e-3:.7f}"/>'
              +G_([prg],o,'prong',rest,f'prong{k}')+'</body>')
        # 止めの円板 (外の段=カチッ、内の段=舌の切り欠き)
        def disc(q,apex):   # 切り欠きのある円板を、扇形の凸の形に分ける
            out=[]; a0=apex
            for i in range(14):
                l=a0+i*360/14; h=l+360/14; w=Polygon([pol(B,9,l),pol(B,30,l),pol(B,30,(l+h)/2),pol(B,30,h),pol(B,9,h)]); t=q.intersection(w)
                for g in getattr(t,'geoms',[t]):
                    if g.area>.5: out.append(g.convex_hull); s.dexc=max(getattr(s,'dexc',0),g.convex_hull.area-g.area)
            return out
        snap=mvB(sec('lock_disc',-51.8)); lock=mvB(sec('lock_disc',-48.5))
        snapP=disc(snap,97.0); lk=lock.exterior; 
        # 内の段: 切り欠きの両岸を別に
        lockP=[]; nw=Polygon([pol(B,6,-90-40),pol(B,40,-90-40),pol(B,40,-90),pol(B,40,-90+40),pol(B,6,-90+40)])
        X+=f'<body name="SA" pos="{ps(A)}">{jy("SA")}{hin("FA",.004,2e-4)}{iner(.08,6e-5)}{G_(tA,A,"tA",rest,"tA")}<geom name="tAroot" class="root" type="cylinder" size="{(13.56+TG)*1e-3:.6f} 0.0015" euler="0 90 0"/>{fin["a"]}</body>'
        X+=f'<body name="SB" pos="{ps(B)}">{jy("SB")}{hin("FB",.004)}{iner(.08,2e-5)}{G_(tB,B,"tB",rest,"tB")}{fin["b"]}{G_(snapP,B,"snap",rest,"snap")}@LOCK@</body>'
        X+=f'<body name="ID" pos="{ps(I)}">{jy("ID")}{hin("ID",.002)}{iner(.02,2e-6)}{G_(tI,I,"tI",0,"tI")}</body>'
        # カム溝の壁 (止まっている)
        web=sec('web',fx)
        for k,o0,o in(('a',A,A),('b',AX['B'],B)):
            m=web if k=='a' else mvB(web); void=Point(o).buffer(24).difference(m); c=[g for g in void.geoms if g.contains(Point(pol(o,17.0,180 if k=='a' else 0)))][0]
            if G: c=c.buffer(-G)
            segs=[]
            for ring,out in((c.exterior,1),(c.interiors[0],-1)):
                P=np.array([ring.interpolate(t,normalized=True).coords[0] for t in np.linspace(0,1,150)]); 
                ccw=1 if Polygon(P).exterior.is_ccw else -1
                for q0,q1 in zip(P[:-1],P[1:]):
                    t=(q1-q0)/np.hypot(*(q1-q0)); n=np.array([t[1],-t[0]])*ccw*out     # 溝の外へ向く向き
                    segs.append(Polygon([q0,q1,q1+n*1.4,q0+n*1.4]))
            X+=f'<body name="cam{k}" pos="0 0 0">'+G_(segs,(0,0),'cam'+k,0,'cam'+k)+'</body>'
        # ---- 車と空回り歯車 ----
        rx=19.7 if False else None
        def wheel(n,o,ring,gear,ng,xg,xpaw,xdet,xlug,extra=''):
            mv=(lambda q:q) if n=='A' else mvB
            gt=s.teeth(mv(sec(gear,xg*sg)),o,ng,{40:33.4,30:24.7}[ng]); s.wear=gt
            dt=mv(sec(ring,xdet*sg)); det=s.teeth(dt.buffer(0),o,22,23.45)
            rat=mv(sec(ring,xpaw*sg)); rat=rat.buffer(G) if G else rat; ho=max(rat.interiors,key=lambda r:Polygon(r).area) if not isinstance(rat,MultiPolygon) else None
            h=np.array(ho.coords)[:-1]; h=np.roll(h,-int(np.argmax(np.hypot(*(h-np.array(o)).T))),0); h=np.array(Polygon(h).simplify(.03).exterior.coords); r=np.hypot(*(h-np.array(o)).T); a=np.degrees(np.arctan2(h[:,0]-o[0],h[:,1]-o[1])); 
            # 内歯: 歯1枚=谷(21.3)から山(19.6)までの三角。角度は実物の頂点から
            q=[(aa,rr) for aa,rr in zip(a,r)]; kp=[q[0]]      # 辺のとなりを見て、歯のなだらかな側を決める
            for t in q[1:]:
                if math.hypot(t[1]-kp[-1][1],((t[0]-kp[-1][0]+180)%360-180)*.35)>1: kp.append(t)
            if math.hypot(kp[0][1]-kp[-1][1],((kp[0][0]-kp[-1][0]+180)%360-180)*.35)<1: kp.pop()
            tr=[]; df=lambda u,v:(u-v+180)%360-180
            for i,(aa,rr) in enumerate(kp):
                if rr>20.2: continue
                nb=[kp[i-1],kp[(i+1)%len(kp)]]; same=min(nb,key=lambda t:abs(df(t[0],aa))); ot=max(nb,key=lambda t:abs(df(t[0],aa))); s1=df(same[0],aa); s2=df(ot[0],aa)
                assert abs(s2)>14 and abs(s1)<2,(s1,s2)
                tr.append(Polygon([pol(o,rr,aa),pol(o,same[1],aa+s1),pol(o,same[1]+2,aa+s1),pol(o,ot[1]+2,aa+s2),pol(o,ot[1],aa+s2)]).convex_hull)
            lug=mv(sec(ring,xlug*sg)); lug=lug.buffer(G) if G else lug; lg=lug.intersection(Point(o).buffer(24.2)); lg=[g for g in lg.geoms if g.area>1]
            assert len(tr)==22 and len(lg)==2,(len(tr),len(lg)); s.trn=tr
            fr=.004
            return f'<body name="{n}" pos="{ps(o)}">{jy(n)}{hin(n,fr)}{iner(.035,1.1e-5)}{G_(gt,o,"g"+n,0,"g"+n)}{G_(det,o,"dt"+n,0,"dt"+n)}{G_(tr,o,"rat"+n,0,"rat"+n)}{G_(lg,o,"lug"+n,0,"lug"+n)}{extra}</body>'
        grip=G_(s.teeth(mvB(sec(f'ring_b_{sd}',22.4*sg)),B,44,22.9),B,'grip',0,'grip') if p['lever'] else ''
        X+=wheel('A',A,f'ring_a_{sd}',f'gear_a_{sd}',zA,38,19.7,25.4,12.1); X+=wheel('B',B,f'ring_b_{sd}',f'ring_b_{sd}',40,32.3,32.3,25.4,12.1,grip)
        def loose(n,o,name,ng,xg,pn,xp):
            mv=(lambda q:q) if n=='GA' else mvB
            t=s.teeth(mv(sec(name,xg*sg)),o,ng,{20:15.9,30:24.7}[ng]); pw=mv(sec(pn,xp*sg)); c=np.array(pw.exterior.coords); r=np.hypot(*(c-np.array(o)).T); out=f'<body name="{n}" pos="{ps(o)}">{jy(n)}{hin(n,.002,1e-6)}{iner(.015,3e-6)}{G_(t,o,n+"t",0,n+"t")}'
            # 爪: 実物の断面の、根もと(r 13.6)を回転ばねにした棒。形は断面の凸な先半分
            i=int(np.argmax(r)); 
            for q in range(2):
                tp=c[i] if q==0 else 2*np.array(o)-c[i]; at=ang(tp,o)
                arm=pw.intersection(Point(o).buffer(30).difference(Point(o).buffer(13.7))); arm=[g for g in arm.geoms if g.distance(Point(tp))<.3][0]
                pts=np.array(arm.exterior.coords); rr=np.hypot(*(pts-np.array(o)).T); base=pts[rr<13.75].mean(0); L=np.hypot(*(tp-base))
                near=arm.intersection(Point(tp).buffer(6.0)); near=near if near.geom_type=='Polygon' else max(near.geoms,key=lambda t:t.area); s.pexc=near.convex_hull.area-near.area
                if G: near=near.buffer(G)
                sig=1 if ((ang(base,o)-at+180)%360-180)>0 else -1; s.sig=sig
                k_=3*2000*(3.5*1.1**3/12)/(L**3)*1e3*(L*1e-3)**2     # N·m/rad (先端の横ばねと同じ硬さ)
                out+=f'<body name="{n}p{q}" pos="0 {(base[0]-o[0])*1e-3:.7f} {(base[1]-o[1])*1e-3:.7f}"><joint name="{n}p{q}" axis="{-1*sig} 0 0" stiffness="{k_:.4f}" springref="{s.j(.4)}" damping="4e-6" range="-40 3" limited="true" solreflimit="0.001 1"/>{iner(.0005,4e-8)}{G_([near.convex_hull.simplify(.01)],tuple(base),n+"p",0,f"{n}p{q}g")}</body>'
            return out+'</body>'
        X+=loose('GB',B,f'loose_b_{sd}',{'r':20,'l':30}[sd],38,f'pawls_b_{sd}',32.3); X+=loose('GA',A,f'loose_a_{sd}',20,32.3,f'pawls_a_{sd}',19.7)
        # 止めばね (上下に動く丸い先)
        for n,o in(('A',A),('B',B)):
            X+=f'<body name="D{n}" pos="0 {(o[0]+s.j(.08))*1e-3:.7f} -0.0263"><joint name="D{n}" type="slide" axis="0 0 1" stiffness="{p["det_k"]}" springref="{0.0263-0.02503+p["det_pre"]/p["det_k"]:.6f}" damping="0.4"/><geom name="det{n}" class="det{n}" type="cylinder" size="{(1.3+G)*1e-3} 0.0015" euler="0 90 0" mass="0.001"/></body>'
        # 逆回り止め
        pw=sec('stop_pawl',49); foot=(-25.0,-13.6); tp=min(pw.exterior.coords,key=lambda c:math.hypot(*c)); L=math.dist(tp,foot); k_=3*2000*(4.8*1.3**3/12)/L*1e-3
        far=pw.intersection(Point(tp).buffer(5.0)); s.rpexc=far.convex_hull.area-far.area; far=far.buffer(TG) if TG else far
        X+=f'<body name="RP" pos="{ps(foot)}"><joint name="RP" axis="-1 0 0" stiffness="{k_:.4f}" damping="2e-5" range="-30 30" limited="true"/>{iner(.0005,4e-8)}{G_([far.convex_hull],foot,"rpawl",0,"rp")}</body>'
        # カチッと止まるばね (y に動く丸い山)。調整ボルトに当たると硬くなる
        N=(B[0]+20.36*math.sin(97*D),20.36*math.cos(97*D)); s.y0=p['click_gap']/(81*72/(2*27**3))
        X+=f'<body name="CK" pos="{ps(N)}"><joint name="CK" type="slide" axis="0 1 0" stiffness="{p["click_k"]}" damping="1.0" range="-0.0003 0.004" limited="true" solreflimit="0.001 1"/><geom name="nose" class="nose" type="cylinder" size="0.002 0.0015" euler="0 90 0" mass="0.003"/></body>'
        # ---- レバーとダイヤル ----
        eq=''; act=''
        if p['lever']:
            P=(-68.989,-56.0); Dd=(-52.5-42.35*math.cos(30*D),-21.175); th=-14.0   # 書き出しはレバーを戻した姿勢
            c,n=math.cos(-th*D),math.sin(-th*D); back=lambda q:rotate(q,th,origin=P)  # 戻した姿勢→倒した姿勢
            lev=back(sec('lever_l',-48.5)); 
            tong=lev.intersection(Point(AX['B']).buffer(21.5)); tong=max(tong.geoms,key=lambda t:t.area) if hasattr(tong,'geoms') else tong
            tong=mvB(tong) if False else tong
            pin=back(sec(f'pinion_{sd}',22.4*sg)); tp=s.teeth(pin,Dd,33,16.95)
            rat=back(sec('dial_ratchet',0.5)); 
            X+=f'<body name="LV" pos="{ps(P)}"><joint name="LV" axis="-1 0 0" damping="0.002" frictionloss="0.01"/>{iner(.06,1e-4)}{G_([tong.convex_hull],P,"tong",0,"tong")}<body name="DS" pos="{ps((Dd[0]-P[0],Dd[1]-P[1]))}">{jy("DS")}{hin("DS",.003,2e-5)}{iner(.05,1.2e-5)}{G_(tp,Dd,"pin",0,"pin")}</body></body>'
            act+=f'<position name="LV" joint="LV" kp="40" kv="0.4"/><position name="DS" joint="DS" kp="1.2" kv="0.006" forcerange="-0.12 0.12"/>'
            # 切り欠きのある内の段
            nb=[g for g in [lock.intersection(Polygon([pol(B,13.4,a),pol(B,26,a),pol(B,26,a+d/2),pol(B,26,a+d),pol(B,13.4,a+d)])) for a,d in((-90-34,34),(-90,34))]]
            lk=[]
            for g in nb: g=max(g.geoms,key=lambda t:t.area) if hasattr(g,'geoms') else g; lk.append(g.convex_hull); s.lexc=max(getattr(s,'lexc',0),g.convex_hull.area-g.area)
            for i in range(9): lk.append(lock.intersection(Polygon([pol(B,9,-56+i*33),pol(B,30,-56+i*33),pol(B,30,-39.5+i*33),pol(B,30,-23+i*33),pol(B,9,-23+i*33)])).convex_hull)
            X=X.replace('@LOCK@',G_(lk[:2]+[q for q in lk[2:] if not q.is_empty and q.intersects(Point(B).buffer(21).difference(Polygon([pol(B,0,0),pol(B,60,-90-33),pol(B,60,-90),pol(B,60,-90+33)])))],B,'lock',rest,'lock'))
        X=X.replace('@LOCK@','')
        # ---- 軸と穴のすき間 (8方向の限り) ----
        ten=''
        def lim(a,b,c,k):
            t=''
            for i in range(8):
                q=i*45*D; cs,sn=math.cos(q),math.sin(q)
                r=f'<joint joint="{a}y" coef="{cs:.6f}"/><joint joint="{a}z" coef="{sn:.6f}"/>'+('' if b is None else f'<joint joint="{b}y" coef="{-cs:.6f}"/><joint joint="{b}z" coef="{-sn:.6f}"/>')
                t+=f'<fixed name="{a}{k}{i}" limited="true" range="-1 {c*1e-3:.7f}" solreflimit="0.001 1" solimplimit="0.95 0.99 0.0001">{r}</fixed>'
            return t
        ten=lim('SA',None,cS,'w')+lim('SB',None,cS,'w')+lim('ID',None,cS,'w')+lim('A','SA',cW,'s')+lim('B','SB',cW,'s')+lim('GB','B',cL,'s')+lim('GA','A',cL,'s')+(lim('DS',None,cl(.15),'w') if p['lever'] else '')
        pairs=[('tA','tI'),('tI','tB'),('tA','rpawl'),('root','rpawl'),('posta','cama'),('postb','camb'),('prong','lugA'),('prong','lugB'),('gA','GBt'),('gB','GAt'),('ratA','GAp'),('ratB','GBp'),('dtA','detA'),('dtB','detB'),('snap','nose'),('grip','pin'),('lock','tong')]
        cls={}
        for i,(a,b) in enumerate(pairs): cls.setdefault(a,[0,0])[0]|=1<<i; cls.setdefault(b,[0,0])[1]|=1<<i
        dfl=''.join(f'<default class="{k}"><geom contype="{v[0]}" conaffinity="{v[1]}"/></default>' for k,v in cls.items())
        s.xml=f'''<mujoco><compiler angle="degree" autolimits="true"/><option timestep="{p['dt']}" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic" iterations="40"><flag filterparent="disable"/></option>
<size memory="80M"/><default><geom contype="0" conaffinity="0" mass="0" friction="{p['mu']} 0 0" condim="3" solref="0.0008 1" solimp="0.95 0.99 0.0001"/>{dfl}</default>
<asset>{"".join(s.mesh.values())}</asset><worldbody>{X}</worldbody><tendon>{ten}</tendon>
<actuator><position name="FA" joint="FA" kp="{p['kh']}" kv="0.02"/>{act}</actuator></mujoco>'''
        s.m=mujoco.MjModel.from_xml_string(s.xml); s.d=mujoco.MjData(s.m); m=s.m
        s.q={m.joint(i).name:m.jnt_qposadr[i] for i in range(m.njnt)}; s.v={m.joint(i).name:m.jnt_dofadr[i] for i in range(m.njnt)}
        s.a={m.actuator(i).name:i for i in range(m.nu)}
        s.d.qpos[s.q['FA']]=rest*D; s.d.qpos[s.q['FB']]=rest*D; s.d.ctrl[s.a['FA']]=rest*D; s.th=rest; s.rec=[]
        if p['lever']: s.d.qpos[s.q['LV']]=-14*D; s.d.ctrl[s.a['LV']]=-14*D
        s.fmax={}; s.n=0
        s.run(.12)
    # ---- 動かす ----
    def step(s):
        y=s.d.qpos[s.q['CK']]*1e3; s.d.qfrc_applied[s.v['CK']]=-max(0,y-s.y0)*(s.p['click_k2']-s.p['click_k'])*1e-3
        mujoco.mj_step(s.m,s.d); s.n+=1
        if s.n%10==0: s.forces()
    def forces(s):
        f=np.zeros(6)
        for i in range(s.d.ncon):
            c=s.d.contact[i]; mujoco.mj_contactForce(s.m,s.d,i,f); k=''.join(x for x in s.m.geom(int(c.geom1)).name if not x.isdigit())+'/'+''.join(x for x in s.m.geom(int(c.geom2)).name if not x.isdigit()); s.fmax[k]=max(s.fmax.get(k,0),float(np.linalg.norm(f[:3])))
    def run(s,t):
        for _ in range(int(t/s.m.opt.timestep)): s.step()
    def ang(s,n): return s.d.qpos[s.q[n]]/D
    def move(s,name,to,t):
        i=s.a[name]; a=s.d.ctrl[i]; n=int(t/s.m.opt.timestep)
        for k in range(n): s.d.ctrl[i]=a+(to*D-a)*(k+1)/n; s.step()
    def hand(s,k):
        """手の硬さ (N·m/rad)。0 は手を離した状態"""
        i=s.a['FA']; s.m.actuator_gainprm[i,0]=k; s.m.actuator_biasprm[i,1]=-k; s.m.actuator_biasprm[i,2]=-.02 if k else -.0005
    def crank(s,speed=1.0,over=0.0):
        """1回転。カチッと止まる所の少し先 (stop 度) まで回して、手を離す"""
        s.turn=getattr(s,'turn',0)+1; t=s.turn*360+3.5+s.p['stop']+over; s.d.ctrl[s.a['FA']]=s.d.qpos[s.q['FA']]; s.hand(s.p['kh']); d=t-s.ang('FA'); s.move('FA',t,d/360/speed)
        if over: s.move('FA',t-over,over/360/speed)
        s.run(.03); s.hand(0); s.run(.08)
    def digit(s,k,speed=1.0,over=0.0):
        """レバーを倒す → ダイヤルを k まで回す → レバーを戻す → ダイヤルは0へ戻る → クランク1回転"""
        s.move('LV',0,.25); s.run(.04); s.lv_in=s.ang('LV')
        if k: s.move('DS',k*720/33*s.dsg,.06*k+.05); s.run(.05)
        s.dsv=s.ang('DS'); s.move('LV',-14,.25); s.run(.04); b=s.val('B'); s.move('DS',0,.2); s.crank(speed,over); return b,s.val('A'),s.val('B')
    dsg=1
    def val(s,n):
        x=-s.ang(n)/U; k=round(x); return k%11,(x-k)*U
if __name__=='__main__':
    import time; t=time.time(); s=Model(ch=int(sys.argv[1]) if len(sys.argv)>1 else 1); print('凸にした誤差 mm2',s.exc,s.dexc,s.pexc,getattr(s,'lexc',0),'形',s.nm,time.time()-t,'s'); print({k:round(s.ang(k),2) for k in('FA','FB','ID','A','B','GA','GB','LV','DS')})
    t=time.time(); s.crank(); print({k:round(s.ang(k),2) for k in('FA','FB','ID','A','B','GA','GB')},time.time()-t,'s',s.fmax)
