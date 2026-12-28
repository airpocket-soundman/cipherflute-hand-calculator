"""Partdown の部品を書き出す。寸法は contact_sim.py / finger2d.py と同じ値を使う。"""
import sys, math; import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sim'))
from finger2d import G,tip
import numpy as np
class LV: pass
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'partdown','')
U=360/22; D=math.pi/180; ON,OFF,LEAD=5.0,170.0,4.0; g=G()
def upcut(s):
    """cut(計画, depth: X, up: true) を、X だけ上の平面から下へ切る形に直す"""
    import re
    for m in list(re.finditer(r'cut\((\w+), depth: ([\d.]+) mm, up: true\)',s)):
        nm,x=m.group(1),float(m.group(2)); q=re.search(r'sketch '+nm+r' on (xy|yz)(?:\((-?[\d.]+) mm\))?',s); z=float(q.group(2) or 0)+x
        s=s.replace(q.group(0),f'sketch {nm} on {q.group(1)}({z:.4g} mm)').replace(m.group(0),f'cut({nm}, depth: {x} mm)')
    return s
def w(n,s):
    s=upcut(s)
    if n.endswith('.part') and 'frame flip' not in s:
        s=s.rstrip().rstrip('}').rstrip()+"\n  frame flip = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])\n}"
    if n.endswith('.part') and 'made by print' in s and 'print_bed' not in s:
        bed={'base.part':'place(plate.bottom, at: [0, 0])','web.part':'place(plate.left, at: [0, 0])','grip.part':'place(origin: [0, 0, 0.4 mm], z: [0, 0, -1], x: [1, 0, 0])'}.get(n,'place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])')
        s=s.rstrip().rstrip('}').rstrip()+f"\n  frame print_bed = {bed}\n}}"
    open(OUT+n+'.txt','w').write(s.strip('\n')+'\n')
def pt(r,a,s=1): return f"[{r*math.cos(s*a*D):.3f} mm, {r*math.sin(s*a*D):.3f} mm]"
def poly(ps): return "["+", ".join(ps)+"]"
MODU=1.75
SENSE='param side: count = 1 in -1..1 "向き (1 右, -1 左)"\n  let unit = 360 deg / 22'
def ratchet(name,off=0.0):
    # 内側ラチェットの輪郭。角度 phi は指が運ぶ向きが +
    return f"""{name} = polygon(plot(t, from: 0, to: 43, count: 44, at: [([21.3 mm, 19.6 mm][t - 2 * floor(t / 2)] - {off} mm) * cos(side * (floor((t + 1) / 2)) * unit), ([21.3 mm, 19.6 mm][t - 2 * floor(t / 2)] - {off} mm) * sin(side * (floor((t + 1) / 2)) * unit)]))"""
DET="""let notch = formula(is: polygon([[22.6 mm, -2.75 mm], [23.4 mm, -2.75 mm], [25.5 mm, -0.73 mm], [25.5 mm, 0.73 mm], [23.4 mm, 2.75 mm], [22.6 mm, 2.75 mm]]))"""
DBL="circle(d: {d} mm) & rect({f} mm, 20 mm)"   # 二面取り
def ring(kind,labels):
    B= kind=='B'
    g40 = f"""
  // 相手の車へ値を写す歯車
  sketch gear_plan on xy {{
    teeth = turn(gear(40, module: 1.75 mm, backlash: 0.2 mm), tooth_turn)
    {ratchet('bore')}
    outline = teeth - bore
  }}
  transfer_gear = extrude(gear_plan, 5 mm)
""" if B else ""
    z0 = 5.0+2.8 if B else 0.0      # 輪の下端
    # 下から: (歯車) 止め3.2 / 44歯3 / 数字7 / ピン3.8
    s=f"""partdown 3
part "{'入力と写しの車' if B else '答えの車'}" {{
  material "PETG"
  color "{'#e8b64c' if B else '#f4efe4'}"
  made by print(walls: 5, infill: 60)

  {SENSE}
  param tooth_turn = 0 deg in -10..10 deg "歯の位相"
  {DET}
{g40}
  // 22目の止めが入る歯
  sketch detent_plan on xy({'5 mm' if B else '0 mm'}) {{
    disc = circle(d: 46.8 mm)
    teeth = spin(turn(notch(), unit / 2), count: 22)
    {ratchet('bore')}
    outline = disc + teeth - bore
  }}
  detent_ring = extrude(detent_plan, {z0-(5 if B else 0)+3.2:.1f} mm)

  // 入力ローラーがかむ歯。答えの車では指で回す滑り止めになる
  sketch grip_plan on detent_ring.top {{
    teeth = turn(gear(44, module: 1.1 mm, backlash: 0.25 mm), 180 deg / 44)
    {ratchet('bore')}
    outline = teeth - bore
  }}
  grip_ring = extrude(grip_plan, 3 mm)

  // 数字の帯
  sketch band_plan on grip_ring.top {{
    disc = circle(d: 51 mm)
    {ratchet('bore')}
    outline = disc - bore
  }}
  band = extrude(band_plan, 7 mm)

  // 指が運ぶ2つの出っ張り。車と一体で、外の輪にもつながるので折れにくい
  sketch rim_plan on band.top {{
    ring = circle(r: 25.5 mm) - circle(r: 24.3 mm)
    round_a = circle(d: 2.7 mm, center: [22.7 mm, 0]) + polygon([[22.7 mm, -1.35 mm], [24.15 mm, -1.35 mm], [24.9 mm, -2.85 mm], [24.9 mm, 2.85 mm], [24.15 mm, 1.35 mm], [22.7 mm, 1.35 mm]])
    round_b = circle(d: 2.7 mm, center: [-22.7 mm, 0]) + polygon([[-22.7 mm, -1.35 mm], [-24.15 mm, -1.35 mm], [-24.9 mm, -2.85 mm], [-24.9 mm, 2.85 mm], [-24.15 mm, 1.35 mm], [-22.7 mm, 1.35 mm]])
    outline = ring + round_a + round_b
  }}
  rim = extrude(rim_plan, 3.8 mm)
  // 指が届かない根もとだけ、すそを広げる
  sketch flare_plan on band.top {{
    foot_a = circle(r: 2.1 mm, center: [23 mm, 0]) + rect(1.6 mm, 5.5 mm, center: [24.2 mm, 0])
    foot_b = circle(r: 2.1 mm, center: [-23 mm, 0]) + rect(1.6 mm, 5.5 mm, center: [-24.2 mm, 0])
    outline = (foot_a + foot_b) & circle(r: 25.4 mm)
  }}
  flare = extrude(flare_plan, 0.5 mm)
  sketch collar_plan on xy({z0+13.2:.2f} mm) {{
    foot_a = circle(r: 1.75 mm, center: [22.85 mm, 0]) + polygon([[22.85 mm, -1.75 mm], [24.3 mm, -1.75 mm], [24.9 mm, -2.9 mm], [24.9 mm, 2.9 mm], [24.3 mm, 1.75 mm], [22.85 mm, 1.75 mm]])
    foot_b = circle(r: 1.75 mm, center: [-22.85 mm, 0]) + polygon([[-22.85 mm, -1.75 mm], [-24.3 mm, -1.75 mm], [-24.9 mm, -2.9 mm], [-24.9 mm, 2.9 mm], [-24.3 mm, 1.75 mm], [-22.85 mm, 1.75 mm]])
    outline = (foot_a + foot_b) & circle(r: 25.4 mm)
  }}
  collar = extrude(collar_plan, 1.1 mm)
"""
    # 数字: 位置 phi=v*U。円周方向の長さ
    zc=z0+3.2+3+3.5
    # 彫り込みは位置ごとに小さな平面で切る (22枚)
    txt=[]
    for v in range(22):
        # 10 は幅が7 mm の帯に収まらないので、線の幅1 mm の細長い字を自分で描く
        ten="(rect(1 mm, 5.6 mm, center: [-1.7 mm, 0]) + rect(0.8 mm, 1 mm, center: [-2.4 mm, 2.3 mm]) + (rect(3.1 mm, 5.6 mm, center: [1.25 mm, 0], corner: 1.5 mm) - rect(1.1 mm, 3.6 mm, center: [1.25 mm, 0], corner: 0.5 mm)))"
        txt.append(f'turn({ten}, side * -90 deg)' if labels[v%11]==10 else f'turn(text("{labels[v%11]}", height: 5.6 mm, font: bold, at: [0, -2.8 mm], align: center), side * -90 deg)')
    arcs=[]
    circ=2*math.pi*25.5
    for v in range(22):
        for sd in (1,): pass
        # 正面(-y)がスケッチの x=0。目 v は部品の角度 side*v*U (+x が0)
        r=((v*U+90+180)%360-180)/360*circ; l=((-v*U+90+180)%360-180)/360*circ
        arcs.append(f'move({txt[v]}, by: [[{l:.3f} mm, 0 mm, {r:.3f} mm][side + 1], {zc:.2f} mm])')
    s+=f"""
  // 0から10を2周ぶん彫る
  sketch digits_plan on xz {{
    digits = {" + ".join(arcs)}
  }}
  digits = cut(digits_plan, depth: 1 mm, wrap: band.sides)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])
}}
"""
    return s

DD=lambda d,f: f"circle(d: {d} mm) & rect(30 mm, {f} mm)"     # 二面取りの軸穴。平らな面は部品の y 側
def profile(r,zcut):  # 2本の軸を囲む形 (y=0 と y=-52.5)。スケッチ yz: x=y, y=z
    return f"circle(r: {r} mm) + circle(r: {r} mm, center: [-52.5 mm, 0]) + rect(52.5 mm, {2*r} mm, center: [-26.25 mm, 0])"
def parts():
    S=SENSE
    w('plate_a.part',f"""partdown 3
part "答えの車の底板" {{
  material "PETG"
  color "#f4efe4"
  made by print(walls: 3, infill: 40)
  {S}
  // 輪の内側の歯形にはまり、向きが1通りに決まる
  sketch plan on xy {{ {ratchet('rim',0.15)}
    seat = turn(ngon(6, across: 12.25 mm), 0 deg)
    outline = rim - seat }}
  plate = extrude(plan, 3 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    w('hub_b.part',f"""partdown 3
part "入力の車の軸受け" {{
  material "PETG"
  color "#e8b64c"
  made by print(walls: 3, infill: 40)
  {S}
  // 輪の内側の歯形にはまる板
  sketch plan on xy {{ {ratchet('rim',0.15)}
    bore = circle(d: 9.3 mm)
    outline = rim - bore }}
  plate = extrude(plan, 3 mm)
  // 空回り歯車が載る筒
  sketch tube_plan on plate.top {{ outline = circle(d: 14 mm) - circle(d: 9.3 mm) }}
  tube = extrude(tube_plan, 23.4 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    w('gear_a.part',"""partdown 3
part "答えの車の歯車" {
  material "PETG"
  color "#2f7f86"
  made by print(walls: 3, infill: 30)
  param teeth: count = 30 in 20..40 "歯の数"
  param tooth_turn = 0 deg in -10..10 deg "歯の位相"
  // 答えの車から入力の車へ値を写す歯車
  sketch plan on xy { teeth_out = turn(gear(teeth, module: 1.75 mm, backlash: 0.2 mm), tooth_turn)
    bore = circle(d: 9.3 mm)
    outline = teeth_out - bore }
  gear = extrude(plan, 5 mm)
  // 空回り歯車が載る筒
  sketch tube_plan on gear.top { outline = circle(d: 14 mm) - circle(d: 9.3 mm) }
  tube = extrude(tube_plan, 18.4 mm)
  // 底板にはまる六角
  sketch hex_plan on tube.top { outline = ngon(6, across: 12 mm) - circle(d: 9.3 mm) }
  hex = extrude(hex_plan, 3.2 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}""")
    w('loose.part',"""partdown 3
part "空回り歯車" {
  material "PETG"
  color "#4fa3a5"
  made by print(walls: 3, infill: 30)
  param teeth: count = 20 in 20..40 "歯の数"
  param neck = 8.3 mm in 0..12 mm "首の長さ"
  param tooth_turn = 0 deg in -10..10 deg "歯の位相"
  // 相手の車から値を受け取る歯車
  sketch plan on xy { teeth_out = turn(gear(teeth, module: 1.75 mm, backlash: 0.2 mm), tooth_turn)
    bore = circle(d: 14.4 mm)
    outline = teeth_out - bore }
  gear = extrude(plan, 5 mm)
  // 爪の板までの首
  sketch neck_plan on gear.top { outline = circle(r: 11.5 mm) - circle(d: 14.4 mm) }
  neck_ring = extrude(neck_plan, neck)
  // 爪の板がはまる六角
  sketch hex_plan on neck_ring.top { outline = ngon(6, across: 19 mm) - circle(d: 14.4 mm) }
  hex = extrude(hex_plan, 3.7 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}""")
    # 爪の板: phi が増える向き = side*角度。爪先 phi=LEAD, 根元 phi=LEAD+62
    def arm(k):
        P=[]
        for t in np.linspace(0,1,7):
            r=19.72-(19.72-12.6)*t; a=LEAD+1.2+58*t+180*k; P.append((r,a))
        return "stroke(["+", ".join(f"[{r*math.cos(a*D):.3f} mm, side * {r*math.sin(a*D):.3f} mm]" for r,a in P)+"], width: 1.1 mm)"
    w('pawls.part',f"""partdown 3
part "爪の板" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 100)
  {S}
  // 2本のしなる爪が、輪の内側の歯を1方向にだけ押す
  sketch plan on xy {{
    hub = circle(r: 13.2 mm)
    arm_1 = {arm(0)}
    arm_2 = {arm(1)}
    bore = ngon(6, across: 19.3 mm)
    outline = hub + arm_1 + arm_2 - bore
  }}
  plate = extrude(plan, 3.5 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    w('finger_disc.part',f"""partdown 3
part "指の円板" {{
  material "PETG"
  color "#5b6b73"
  made by print(walls: 3, infill: 40)
  // 軸と一緒に回り、指を外へ出し入れする溝を持つ
  sketch plan on xy {{ disc = circle(d: 50 mm)
    bore = {DD(9.2,7.8)}
    outline = disc - bore }}
  disc = extrude(plan, 5 mm)
  // 指の台が滑る溝
  sketch slot_plan on disc.top {{ track = rect(20 mm, 8.3 mm, center: [18.8 mm, 0]) }}
  slide = cut(slot_plan, depth: 3.4 mm)
  // 指先が裏へ抜ける窓
  sketch window_plan on disc.top {{ gap = rect(18 mm, 5.6 mm, center: [19.3 mm, 0]) }}
  window = cut(window_plan)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame rail = place(origin: [0, 0, 1.8 mm], z: [1, 0, 0], x: [0, 0, 1])
}}""")
    w('finger.part',f"""partdown 3
part "指" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 100)
  // 原点は軸の中心。形は指が引っ込んだときの位置
  sketch body_plan on xy {{ body = rect(10 mm, 8 mm, center: [16 mm, 0], corner: 0.6 mm) }}
  body = extrude(body_plan, 3 mm)
  // 車のピンを押す指先 (先端の半径 20.9)
  sketch tip_plan on body.bottom {{ tip = rect(9.8 mm, 1.8 mm, center: [16 mm, 0], corner: 0.4 mm) }}
  tip = extrude(tip_plan, 4.7 mm)
  // 端だけ細くして、出っ張りの太い根もとをよける
  sketch end_plan on xy(-4.7 mm) {{ end = rect(9.8 mm, 0.8 mm, center: [16 mm, 0]) }}
  tip_end = extrude(end_plan, 0.8 mm, down: true)
  // 円板の中に隠れる根もとは、指先の2.5倍の幅にする
  sketch root_plan on body.bottom {{ root = rect(9.8 mm, 5 mm, center: [16 mm, 0], corner: 0.4 mm) }}
  root = extrude(root_plan, 1.9 mm)
  // カム溝をなぞる丸い突起。指と一体で、根もとほど太い
  sketch post_plan on place(origin: [17 mm, 0, 0], z: [0, -1, 0], x: [1, 0, 0]) {{
    post = polygon([[0, 1 mm], [3.5 mm, 1 mm], [3.5 mm, 3 mm], [2 mm, 4.5 mm], [2 mm, 6.2 mm], [0, 6.2 mm]]) }}
  post = revolve(post_plan, axis: y)
  frame print_bed = place(origin: [21 mm, 0, 1.5 mm], z: [1, 0, 0], x: [0, 1, 0])
  frame rail = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
}}""")
    # カム溝 (世界の角度 phi: 上=0, +y 側が正)。スケッチ yz: x=y, y=z
    N=180
    P=[]
    for i in range(N):
        a=i*360/N; r=tip(a,ON,OFF,g)-3.9; P.append((r*math.sin(a*D), r*math.cos(a*D)))
    def curve(cy): return "spline(["+", ".join(f"[{y+cy:.3f} mm, {z:.3f} mm]" for y,z in P)+"])"
    w('web.part',f"""partdown 3
part "中央の板" {{
  material "PETG"
  color "#e6ddca"
  made by print(walls: 4, infill: 30)
  // 2本の軸を支え、両面のカム溝が指を出し入れする
  sketch plan on yz {{
    a = circle(r: 25.5 mm)
    b = circle(r: 25 mm, center: [-52.5 mm, 0])
    bridge = rect(52.5 mm, 30 mm, center: [-26.25 mm, 0])
    foot = rect(66 mm, 36 mm, center: [-22 mm, -23 mm])
    bores = circle(d: 9.3 mm) + circle(d: 9.3 mm, center: [-52.5 mm, 0])
    outline = a + b + bridge + foot - bores
  }}
  plate = extrude(plan, 8 mm, both: true)
  // カム溝。半回転は指を出し、残りの半回転は引っ込める
  sketch cam_right_plan on plate.right {{
    path_a = {curve(0)}
    path_b = {curve(-52.5)}
    outline = offset(path_a, 2.25 mm) - offset(path_a, -2.25 mm) + (offset(path_b, 2.25 mm) - offset(path_b, -2.25 mm))
  }}
  cam_right = cut(cam_right_plan, depth: 3.1 mm)
  // 溝の口を広げ、突起の太い根もとを通す
  sketch mouth_plan on plate.right {{
    path_a = {curve(0)}
    path_b = {curve(-52.5)}
    outline = offset(path_a, 3.1 mm) - offset(path_a, -3.1 mm) + (offset(path_b, 3.1 mm) - offset(path_b, -3.1 mm))
  }}
  mouth_right = cut(mouth_plan, depth: 0.9 mm)
  cam_left = mirror(cam_right, across: yz)
  mouth_left = mirror(mouth_right, across: yz)
  sketch track_a_plan on yz {{ island_a = offset({curve(0)}, -2 mm) }}
  sketch track_b_plan on yz {{ island_b = offset({curve(-52.5)}, -2 mm) }}
  frame rim_a = track(track_a_plan)
  frame rim_b = track(track_b_plan)
  screws = hole(plate.bottom, at: [[0, 0, -41 mm], [0, -40 mm, -41 mm]], d: 2.7 mm, depth: 14 mm)
  frame axis_a = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame axis_b = place(origin: [0, -52.5 mm, 0], z: [1, 0, 0], x: [0, 0, 1])
}}""")
    for n,x in(("shaft_a","答えの車の軸"),("shaft_b","入力の車の軸")):
        tail = f"""
  // 段から先は細く、カバーの内側に当たって抜けない。端にナットを横から入れ、クランクを留める
  sketch neck_plan on rod.top {{ outline = circle(d: 8.1 mm) & rect(30 mm, 6.8 mm, center: [0, -0.4 mm]) }}
  neck = extrude(neck_plan, 15 mm)
  crank_hole = hole(neck.top, at: [0, 0], d: 3.4 mm, depth: 9.5 mm)
  sketch nut_plan on xy(107 mm) {{ pocket = rect(5.7 mm, 20 mm, center: [0, 6.7 mm]) }}
  nut_slot = cut(nut_plan, depth: 2.7 mm, up: true)
  frame nut = place(origin: [0, 0, 107.1 mm], z: [0, 0, 1], x: [0, 1, 0])""" if n=="shaft_a" else f"""
  // 左の側板を抜けて、止めの円板が付く細い首
  sketch neck_plan on xy(-6 mm) {{ outline = circle(d: 8.1 mm) & rect(30 mm, 6.8 mm, center: [0, -0.4 mm]) }}
  neck = extrude(neck_plan, 6 mm)
  lock_tap = hole(neck.bottom, at: [0, 0], d: 2.7 mm, depth: 12 mm)
  frame lock = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])"""
        w(n+'.part',f"""partdown 3
part "{x}" {{
  material "PETG"
  color "#8d989e"
  made by print(walls: 5, infill: 100)
  // 二面取りの丸棒。寝かせて印刷する
  sketch plan on xy {{ outline = {DD(9.0,7.6)} }}
  rod = extrude(plan, 97 mm){tail}
  // 原点から 45 mm の所が中央の板の中心。z は右向き
  frame back_seat = place(origin: [0, 0, 45 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame gear_seat = place(origin: [0, 0, 91.6 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame crank_seat = place(origin: [0, 0, 100.4 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame disc_r = place(origin: [0, 0, 54.5 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame disc_l = place(origin: [0, 0, 35.5 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame disc_r_far = place(origin: [0, 0, 54.5 mm], z: [0, 0, -1], x: [-1, 0, 0])
  frame disc_l_far = place(origin: [0, 0, 35.5 mm], z: [0, 0, 1], x: [-1, 0, 0])
  frame print_bed = place(origin: [0, {-7.6/2} mm, 48 mm], z: [0, -1, 0], x: [1, 0, 0])
}}""")
    w('idler_post.part',"""partdown 3
part "中継ぎ歯車の軸" {
  material "PETG"
  color "#8d989e"
  made by print(walls: 5, infill: 100)
  // 原点は側板の外側の面。穴に差し、カバーで押さえる
  sketch plan on xy(-4.1 mm) { outline = circle(d: 8 mm) }
  post = extrude(plan, 10.1 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(post.bottom, at: [0, 0])
}""")
    def screw(n,title,d,L,des,head,kind='cap'):
        hd={'cap':f"""
  sketch head_plan on xy {{ outline = circle(d: {head[0]} mm) }}
  head = extrude(head_plan, {head[1]} mm)""" if head else '','csk':f"""
  sketch head_plan on xz {{ cone = polygon([[0, 0], [{head[0]/2 if head else 0} mm, 0], [{d/2} mm, {-(head[1] if head else 0)} mm], [0, {-(head[1] if head else 0)} mm]]) }}
  head = revolve(head_plan, axis: y)"""}[kind]
        w(n+'.part',f"""partdown 3
part "{title}" {{
  material "304 stainless"
  color "#b9c0c4"
  bought
  designation "{des}"
  // z は頭の向き。原点は頭の座
  sketch plan on xy {{ outline = circle(d: {d} mm) }}
  shank = extrude(plan, {L} mm, down: true){hd}
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    screw('m3x12.part'[:-5],'M3ねじ 12 mm',3,12,'M3 × 12 mm 六角穴付きボルト (ISO 4762)',(5.5,3))
    screw('m3x10','M3ねじ 10 mm',3,10,'M3 × 10 mm 六角穴付きボルト (ISO 4762)',(5.5,3))
    screw('m3x16csk','M3皿ねじ 16 mm',3,16,'M3 × 16 mm 六角穴付き皿ボルト (ISO 10642)',(6.0,1.5),'csk')
    screw('m3x20','M3ねじ 20 mm',3,20,'M3 × 20 mm 六角穴付きボルト (ISO 4762)',(5.5,3))
    screw('m3x25csk','M3皿ねじ 25 mm',3,25,'M3 × 25 mm 六角穴付き皿ボルト (ISO 10642)',(6.0,1.5),'csk')
    for n,t,af,h,dd in(('m3nut','M3ナット',5.5,2.4,3.0),('m4nut','M4ナット',7,3.2,4.0)):
        w(n+'.part',f"""partdown 3
part "{t}" {{
  material "304 stainless"
  color "#b9c0c4"
  bought
  designation "{t[:2]} 六角ナット (ISO 4032)"
  // 原点は下の面の中心。x は平らな面の向き
  sketch plan on xy {{ outline = turn(ngon(6, across: {af} mm), 0 deg) - circle(d: {dd} mm) }}
  nut = extrude(plan, {h} mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    screw('m4x30','M4ねじ 30 mm',4,30,'M4 × 30 mm 六角穴付きボルト (ISO 4762)',(7,4))

def frame_parts():
    for side,name in(("r","右の側板"),("l","左の側板")):
        R=side=="r"
        extra = """
  // 中継ぎ歯車の軸がはまる穴
  idler_seat = hole(plate.right, at: [-26.25 mm, 17.41 mm], d: 8.15 mm, depth: 4.2 mm)
  // レバーの軸の端を受ける、底のある穴
  pivot_seat = hole(plate.left, at: [[68.989 mm, -56 mm]], d: 9.3 mm, depth: 4.1 mm)
  // 同期歯車のカバーを留めるねじ穴と、内側のナットのくぼみ
  cover_holes = hole(plate.right, at: [[8 mm, 22 mm], [-60.5 mm, 22 mm], [-26.25 mm, -23.5 mm]], d: 3.4 mm)
  sketch nut_plan on plate.left { nuts = repeat(ngon(6, across: 5.7 mm), at: [[-8 mm, 22 mm], [60.5 mm, 22 mm], [26.25 mm, -23.5 mm]]) }
  nut_pockets = cut(nut_plan, depth: 2.6 mm)
  frame cover_nut_a = place(origin: [0.1 mm, 8 mm, 22 mm], z: [1, 0, 0], x: [0, 1, 0])
  frame cover_nut_b = place(origin: [0.1 mm, -60.5 mm, 22 mm], z: [1, 0, 0], x: [0, 1, 0])
  frame cover_nut_c = place(origin: [0.1 mm, -26.25 mm, -23.5 mm], z: [1, 0, 0], x: [0, 1, 0])""" if R else f"""
  // 入力の軸とレバーの軸は、細い首だけが外へ抜ける
  neck_holes = hole(plate.right, at: [[-52.5 mm, 0], [-68.989 mm, -56 mm]], d: 8.4 mm)
  pivot_seat = hole(plate.left, at: [[68.989 mm, -56 mm]], d: 9.3 mm, depth: 4.1 mm)
  // ダイヤルの軸が前後に動く切り欠き
  sketch dial_slot_plan on yz {{ way = slot(from: [{LV.D[0]:.3f} mm, {LV.D[1]:.3f} mm], to: [-100.5 mm, -28.6 mm], width: 11.6 mm) }}
  dial_slot = cut(dial_slot_plan)
  // レバーが倒した位置と戻した位置で止まるくぼみ
  clicks = hole(plate.right, at: [{LV.CL[0]}, {LV.CL[1]}], d: 2.6 mm, depth: 2 mm, countersink_d: 5.8 mm)
  // クランクを真上で止めるばねを付ける穴。内側にナットのくぼみ
  snap_holes = hole(plate.right, at: [[-10 mm, 27.5 mm], [-19 mm, 9.5 mm]], d: 3.4 mm)
  sketch snap_nuts on plate.left {{ nuts = repeat(ngon(6, across: 5.7 mm), at: [[10 mm, 27.5 mm], [19 mm, 9.5 mm]]) }}
  snap_pockets = cut(snap_nuts, depth: 2.6 mm)
  // 戻したレバーが当たるねじ
  stop_hole = hole(plate.right, at: [-95.8 mm, -40.2 mm], d: 2.7 mm)
  frame stop = axis(stop_hole, at: plate.right)
  frame snap_nut_a = place(origin: [0.1 mm, -10 mm, 27.5 mm], z: [1, 0, 0], x: [0, 1, 0])
  frame snap_nut_b = place(origin: [0.1 mm, -19 mm, 9.5 mm], z: [1, 0, 0], x: [0, 1, 0])"""
        bore = "through" if R else "blind"
        w(f'wall_{side}.part',f"""partdown 3
part "{name}" {{
  material "PETG"
  color "#e6ddca"
  made by print(walls: 4, infill: 30)
  // 2本の軸を支える板
  sketch plan on yz {{
    a = circle(r: 41 mm)
    b = circle(r: 41 mm, center: [-52.5 mm, 0])
    bridge = rect(52.5 mm, 82 mm, center: [-26.25 mm, 0])
    // クランクの握りが机に当たらないよう、台より 25 mm 下まで伸ばした脚
    foot = rect(149 mm, 45 mm, center: [-33.5 mm, -47.5 mm], corner: 2 mm)
    arch = rect(70 mm, 30 mm, center: [-18.1 mm, -69 mm], corner: 8 mm)
    outline = a + b + bridge + foot - arch
  }}
  plate = extrude(plan, 5 mm)
  // {'軸が通る穴' if R else '軸の端を受ける、底のある穴'}
  bores = hole(plate.left, at: [[0, 0], [52.5 mm, 0]], d: 9.3 mm{'' if R else ', depth: 4.1 mm'})
  // 数字のカバーと歯車のカバーをまとめて留める皿ねじの穴
  roof_screw = hole(plate.right, at: [-26.25 mm, 34.5 mm], d: 3.4 mm, countersink_d: 6.4 mm)
  // カバーの内側にはまる段
  sketch lip_plan on plate.left {{
    a = circle(r: 38.6 mm)
    b = circle(r: 38.6 mm, center: [52.5 mm, 0])
    bridge = rect(52.5 mm, 77.2 mm, center: [26.25 mm, 0])
    inner = circle(r: 37.4 mm) + circle(r: 37.4 mm, center: [52.5 mm, 0]) + rect(52.5 mm, 74.8 mm, center: [26.25 mm, 0])
    lower = rect(200 mm, 60 mm, center: [26 mm, -36 mm])
    outline = a + b + bridge - inner - lower
  }}
  cover_lip = extrude(lip_plan, 2 mm)
  base_screws = hole(plate.right, at: [[26 mm, -41.3 mm], [-26.25 mm, -41.3 mm], [-66 mm, -41.3 mm]], d: 3.4 mm){extra}
  frame axis_a = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame axis_b = place(origin: [0, -52.5 mm, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame screw_seats = axis(base_screws, at: plate.right)
  frame roof = place(origin: [5 mm, -26.25 mm, 34.5 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(plate.right, at: [0, 0])
}}""")
    w('base.part',"""partdown 3
part "台" {
  material "PETG"
  color "#e6ddca"
  made by print(walls: 4, infill: 25)
  // 底の板
  sketch plan on xy(-45 mm) { outline = rect(82 mm, 122.5 mm, center: [0, -20.25 mm], corner: 2 mm) }
  plate = extrude(plan, 4 mm)
  // 側板をねじで留める両端の土手
  sketch rail_plan on plate.top { rails = rect(8 mm, 122.5 mm, center: [37 mm, -20.25 mm]) + rect(8 mm, 122.5 mm, center: [-37 mm, -20.25 mm]) }
  rails = extrude(rail_plan, 3.3 mm)
  screws_right = hole(plate.right, at: [[26 mm, -41.3 mm], [-26.25 mm, -41.3 mm], [-66 mm, -41.3 mm]], d: 3.4 mm, depth: 14 mm)
  screws_left = hole(plate.left, at: [[-26 mm, -41.3 mm], [26.25 mm, -41.3 mm], [66 mm, -41.3 mm]], d: 3.4 mm, depth: 14 mm)
  // 側板のねじが入るナットを、上から落とす溝
  sketch nut_plan on rails.top { slots = repeat(rect(2.7 mm, 5.7 mm), at: [[37.4 mm, 26 mm], [37.4 mm, -26.25 mm], [37.4 mm, -66 mm], [-37.4 mm, 26 mm], [-37.4 mm, -26.25 mm], [-37.4 mm, -66 mm]]) }
  nut_slots = cut(nut_plan, depth: 6.9 mm)
  // レバーの右の腕が通る切り欠き
  sketch arm_plan on xy(-46 mm) { gap = rect(6 mm, 28 mm, center: [25.8 mm, -83 mm]) }
  arm_gap = cut(arm_plan, depth: 20 mm, up: true)
  // ダイヤルの戻り止めの爪が入る受け
  sketch pawl_plan on plate.top { block = rect(12 mm, 13 mm, center: [2 mm, -70 mm]) - rect(8.3 mm, 9.3 mm, center: [2 mm, -70 mm]) }
  pawl_block = extrude(pawl_plan, 6 mm)
  pawl_hole = hole(plate.bottom, at: [2 mm, 70 mm], d: 3.4 mm)
  frame pawl_bolt = place(origin: [2 mm, -70 mm, -45 mm], z: [0, 0, -1], x: [1, 0, 0])
  web_screws = hole(plate.bottom, at: [[0, 0, -45 mm], [0, -40 mm, -45 mm]], d: 3.4 mm, countersink_d: 6.4 mm)
  // 止めばねの足が入る受け
  sketch spring_plan on plate.top {
    blocks = repeat(rect(7 mm, 13 mm), at: [[25.4 mm, 34.5 mm], [-25.4 mm, 34.5 mm], [25.4 mm, -17.5 mm], [-25.4 mm, -17.5 mm]])
    slots = repeat(rect(3.1 mm, 9.2 mm), at: [[25.4 mm, 34.5 mm], [-25.4 mm, 34.5 mm], [25.4 mm, -17.5 mm], [-25.4 mm, -17.5 mm]])
    outline = blocks - slots
  }
  spring_blocks = extrude(spring_plan, 6 mm)
  // 止めばねの強さを下から六角レンチで決める、止めねじの台
  sketch boss_plan on xy(-41 mm) { bosses = repeat(circle(r: 3.6 mm), at: [[25.4 mm, 17.5 mm], [-25.4 mm, 17.5 mm], [25.4 mm, -34.5 mm], [-25.4 mm, -34.5 mm]]) }
  bosses = extrude(boss_plan, 5 mm)
  tension_holes = hole(plate.bottom, at: [[25.4 mm, 17.5 mm, -45 mm], [-25.4 mm, 17.5 mm, -45 mm], [25.4 mm, -34.5 mm, -45 mm], [-25.4 mm, -34.5 mm, -45 mm]], d: 2.7 mm, depth: 9 mm)
  frame tension = axis(tension_holes, at: plate.bottom)
  frame tension_0 = place(origin: [25.4 mm, 17.5 mm, -50.75 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_nut_0 = place(origin: [25.4 mm, 17.5 mm, -45.05 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_1 = place(origin: [-25.4 mm, 17.5 mm, -50.75 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_nut_1 = place(origin: [-25.4 mm, 17.5 mm, -45.05 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_2 = place(origin: [25.4 mm, -34.5 mm, -50.75 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_nut_2 = place(origin: [25.4 mm, -34.5 mm, -45.05 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_3 = place(origin: [-25.4 mm, -34.5 mm, -50.75 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame tension_nut_3 = place(origin: [-25.4 mm, -34.5 mm, -45.05 mm], z: [0, 0, -1], x: [1, 0, 0])
  frame web_seats = axis(web_screws, at: plate.bottom)
  frame spring_ar = place(origin: [25.4 mm, 34.5 mm, -41 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame spring_al = place(origin: [-25.4 mm, 34.5 mm, -41 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame spring_br = place(origin: [25.4 mm, -17.5 mm, -41 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame spring_bl = place(origin: [-25.4 mm, -17.5 mm, -41 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame pawl = place(origin: [0, -70 mm, -41 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame nut_r0 = place(origin: [38.6 mm, 26 mm, -41.3 mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame nut_r1 = place(origin: [38.6 mm, -26.25 mm, -41.3 mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame nut_r2 = place(origin: [38.6 mm, -66 mm, -41.3 mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame nut_l0 = place(origin: [-38.6 mm, 26 mm, -41.3 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame nut_l1 = place(origin: [-38.6 mm, -26.25 mm, -41.3 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame nut_l2 = place(origin: [-38.6 mm, -66 mm, -41.3 mm], z: [1, 0, 0], x: [0, 0, 1])
}""")
    # 止めばね: 足の中心が原点(下端)。腕は -y へ 35 mm 伸び、先端が輪の下に当たる
    zt=-25.15+41  # 先端の丸の中心の高さ (足の下端から)
    w('detent.part',f"""partdown 3
part "止めばね" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 100)
  param arm = 1.5 mm in 1.2..3 mm "腕の厚み"
  // 車を目の位置で止める板ばね。横に寝かせて印刷する
  sketch plan on yz {{
    foot = rect(9 mm, 11 mm, center: [0, 5.6 mm])
    leaf = stroke([[2 mm, 10 mm], [-35 mm, {zt-3.6:.2f} mm]], width: arm)
    nose = polygon([[-37.2 mm, {zt-4.6:.2f} mm], [-32.8 mm, {zt-4.6:.2f} mm], [-34.0 mm, {zt+0.7:.2f} mm], [-36.0 mm, {zt+0.7:.2f} mm]])
    tip = circle(r: 1.3 mm, center: [-35 mm, {zt:.2f} mm])
    outline = foot + leaf + nose + tip
  }}
  spring = extrude(plan, 2.8 mm, both: true)
  frame seat = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(spring.left, at: [0, 0])
}}""")
    w('timing_gear.part',f"""partdown 3
part "同期歯車" {{
  material "PETG"
  color "#2f7f86"
  made by print(walls: 3, infill: 40)
  param tooth_turn = 0 deg in -20..20 deg "歯の位相"
  param round_bore: count = 0 in 0..1 "丸穴 (1) か二面取り (0)"
  // クランクの軸と入力の車の軸を同じ向きに同じだけ回す
  sketch plan on xy {{ teeth = turn(gear(18, module: 1.75 mm, backlash: 0.2 mm), tooth_turn)
    flat_bore = {DD(9.2,7.8)}
    outline = teeth - flat_bore }}
  gear = extrude(plan, 5 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    w('idler.part',"""partdown 3
part "中継ぎ歯車" {
  material "PETG"
  color "#4fa3a5"
  made by print(walls: 3, infill: 40)
  param tooth_turn = 0 deg in -20..20 deg "歯の位相"
  sketch plan on xy { teeth = turn(gear(18, module: 1.75 mm, backlash: 0.2 mm), tooth_turn)
    bore = circle(d: 8.3 mm)
    outline = teeth - bore }
  gear = extrude(plan, 5 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}""")
    prof=lambda r: f"circle(r: {r} mm) + circle(r: {r} mm, center: [-52.5 mm, 0]) + rect(52.5 mm, {2*r} mm, center: [-26.25 mm, 0])"
    w('hump.part',f"""partdown 3
part "歯車のカバー" {{
  material "PETG"
  color "#cfd8d6"
  made by print(walls: 3, infill: 20)
  // 原点は内側の面。歯車を覆う殻
  sketch shell_plan on yz {{
    outer = {prof(41)}
    inner = {prof(39)}
    lower = rect(200 mm, 60 mm, center: [-26 mm, -46 mm])
    outline = outer - inner - lower
  }}
  shell_wall = extrude(shell_plan, 13.4 mm)
  // 数字のカバーを支える内側の壁
  sketch end_plan on yz {{
    outer = {prof(41)}
    inner = {prof(28.4)}
    lower = rect(200 mm, 60 mm, center: [-26 mm, -36 mm])
    outline = outer - inner - lower
  }}
  end_wall = extrude(end_plan, 1.6 mm)
  // 側板からのねじが通る柱
  sketch post_plan on yz {{ post = rect(10 mm, 5.8 mm, center: [-26.25 mm, 34.3 mm]) }}
  post = extrude(post_plan, 13.4 mm)
  sketch bridge_plan on yz {{ post = rect(10 mm, 7 mm, center: [-26.25 mm, 36.5 mm]) }}
  post_top = extrude(bridge_plan, 11.2 mm)
  // 印刷のとき、切り欠きの上に橋を渡す薄い板
  sketch tie_plan on yz(1.6 mm) {{ tie = rect(14 mm, 6.8 mm, center: [-26.25 mm, 36.4 mm]) }}
  // 数字のカバーの耳がはまる切り欠き
  sketch lug_plan on yz {{ lug = rect(10.6 mm, 13 mm, center: [-26.25 mm, 33.3 mm]) }}
  lug_gap = cut(lug_plan, depth: 1.6 mm, up: true)
  tie = extrude(tie_plan, 1.2 mm)
  screw_way = hole(post.right, at: [-26.25 mm, 34.5 mm], d: 3.4 mm)
  frame seat = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(end_wall.left, at: [0, 0])
}}""")
    win=lambda y,x: f"rect(7.6 mm, 7 mm, center: [{x} mm, {y} mm], corner: 1 mm)"
    w('deck.part',f"""partdown 3
part "数字のカバー" {{
  material "PETG"
  color "#2b3a42"
  made by print(walls: 3, infill: 20)
  // 2本の車の上を覆う板
  sketch shell_plan on yz {{
    outer = {prof(28.2)}
    inner = {prof(26.4)}
    lower = rect(200 mm, 60 mm, center: [-26 mm, -32 mm])
    outline = outer - inner - lower
  }}
  shell_wall = extrude(shell_plan, 58.2 mm, both: true)
  // 両側の歯車カバーが内へずれないようにする段
  sketch rib_plan on yz {{
    outer = {prof(29.8)}
    inner = {prof(27)}
    lower = rect(200 mm, 60 mm, center: [-26 mm, -32 mm])
    outline = outer - inner - lower
  }}
  rib_right = extrude(rib_plan, 2 mm, from: 25.4 mm)
  rib_left = mirror(rib_right, across: yz)
  // 左右の側板からのねじを受ける耳。内側の面にナットのくぼみ
  sketch lug_plan on yz(22.4 mm) {{ lug = rect(10 mm, 12 mm, center: [-26.25 mm, 33 mm]) }}
  lug_right = extrude(lug_plan, 6.7 mm)
  sketch gusset_plan on xz(21.25 mm) {{ gusset = polygon([[22.4 mm, 27 mm], [22.4 mm, 39 mm], [10.4 mm, 27 mm]]) }}
  gusset_right = extrude(gusset_plan, 10 mm)
  lug_left = mirror(lug_right, across: yz)
  gusset_left = mirror(gusset_right, across: yz)
  lug_holes = hole(lug_right.right, at: [-26.25 mm, 34.5 mm], d: 3.4 mm)
  sketch nut_right_plan on yz(24.9 mm) {{ nut = move(ngon(6, across: 5.7 mm), by: [-26.25 mm, 34.5 mm]) }}
  nut_right = cut(nut_right_plan, depth: 30 mm)
  sketch nut_left_plan on yz(-24.9 mm) {{ nut = move(ngon(6, across: 5.7 mm), by: [-26.25 mm, 34.5 mm]) }}
  nut_left = cut(nut_left_plan, depth: 30 mm, up: true)
  // 答え(奥)と入力(手前)の窓
  sketch window_plan on xy(40 mm) {{
    windows = {win(0,17.3)} + {win(0,-17.3)} + {win(-52.5,17.3)} + {win(-52.5,-17.3)}
  }}
  windows = cut(window_plan, depth: 30 mm)
  // 答えの車を0へ戻すとき、指で歯を送る口
  sketch thumb_plan on xz(-5 mm) {{ mouths = rect(6.6 mm, 13 mm, center: [23.7 mm, 13 mm], corner: 1 mm) + rect(6.6 mm, 13 mm, center: [-23.7 mm, 13 mm], corner: 1 mm) }}
  mouths = cut(thumb_plan, depth: 40 mm)
  // 0のしるし
  frame seat = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(shell_wall.left, at: [0, 0])
}}""")
    w('side_cover.part',"""partdown 3
part "同期歯車のカバー" {
  material "PETG"
  color "#e6ddca"
  made by print(walls: 3, infill: 25)
  // 原点は側板の外側の面
  sketch plan on yz { a = circle(r: 20 mm)
    b = circle(r: 20 mm, center: [-52.5 mm, 0])
    c = circle(r: 20 mm, center: [-26.25 mm, 17.41 mm])
    fill = polygon([[0, -20 mm], [-52.5 mm, -20 mm], [-52.5 mm, 10 mm], [-26.25 mm, 30 mm], [0, 10 mm]])
    ears = circle(r: 4.6 mm, center: [8 mm, 22 mm]) + circle(r: 4.6 mm, center: [-60.5 mm, 22 mm]) + circle(r: 4.6 mm, center: [-26.25 mm, -23.5 mm])
    ribs = polygon([[8 mm, 26 mm], [-3 mm, 24 mm], [-3 mm, 10 mm], [12.5 mm, 10 mm]]) + polygon([[-60.5 mm, 26 mm], [-49.5 mm, 24 mm], [-49.5 mm, 10 mm], [-65 mm, 10 mm]]) + rect(9.2 mm, 6 mm, center: [-26.25 mm, -20.5 mm])
    outline = a + b + c + fill + ears + ribs }
  cap = extrude(plan, 9 mm)
  sketch room_plan on cap.left { a = circle(r: 18 mm)
    b = circle(r: 18 mm, center: [52.5 mm, 0])
    c = circle(r: 18 mm, center: [26.25 mm, 17.41 mm])
    fill = polygon([[0, -18 mm], [52.5 mm, -18 mm], [52.5 mm, 10 mm], [26.25 mm, 28 mm], [0, 10 mm]])
    outline = a + b + c + fill }
  room = cut(room_plan, depth: 6.6 mm)
  crank_hole = hole(cap.right, at: [0, 0], d: 8.4 mm)
  cover_screws = hole(cap.right, at: [[8 mm, 22 mm], [-60.5 mm, 22 mm], [-26.25 mm, -23.5 mm]], d: 3.4 mm, counterbore_d: 6.2 mm, counterbore_depth: 4.2 mm)
  frame screw_seats = axis(cover_screws, at: cover_screws.counterbore_floor)
  // 逆回り止めの爪の足が入る穴
  sketch pawl_plan on cap.right { seat = rect(8.2 mm, 4.2 mm, center: [-28 mm, -15.5 mm]) }
  pawl_seat = cut(pawl_plan)
  frame seat = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame axis = place(origin: [9 mm, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame pawl = place(origin: [1 mm, -28 mm, -15.5 mm], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(cap.right, at: [0, 0])
}""")
    w('crank.part',f"""partdown 3
part "クランク" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 50)
  param reach = 45 mm in 35..60 mm "腕の長さ"
  // 上を向いた位置が休みの位置
  sketch plan on xy {{ hub = circle(d: 20 mm)
    arm = slot(from: [0, 0], to: [reach, 0], width: 13 mm)
    outline = hub + arm }}
  arm = extrude(plan, 7 mm)
  // 軸の首が奥まで入る厚い胴。ふたの 1.4 mm をねじの頭が押さえる
  sketch boss_plan on arm.top {{ boss = circle(d: 18 mm) }}
  boss = extrude(boss_plan, 6.1 mm)
  sketch bore_plan on xy {{ bore = (circle(d: 8.3 mm) & rect(30 mm, 7 mm, center: [0, -0.4 mm])) + rect(1.8 mm, 1 mm, center: [0, 2.9 mm]) }}
  bore = cut(bore_plan, depth: 11.7 mm, up: true)
  crank_screw = hole(boss.top, at: [0, 0], d: 3.4 mm)
  grip_screw = hole(arm.top, at: [reach, 0], d: 4.3 mm)
  sketch nut_plan on xy {{ nut = move(ngon(6, across: 7.2 mm), by: [reach, 0]) }}
  nut_pocket = cut(nut_plan, depth: 3.4 mm, up: true)
  frame grip_nut = place(origin: [reach, 0, 0.15 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame screw = place(origin: [0, 0, 13.1 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame grip_bolt = place(origin: [reach, 0, 30.1 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame grip = place(origin: [reach, 0, 7 mm], z: [0, 0, 1], x: [1, 0, 0])
}}""")
    w('grip.part',"""partdown 3
part "握り" {
  material "PETG"
  color "#f4efe4"
  made by print(walls: 4, infill: 30)
  // M4ねじを軸にして回る
  sketch plan on xz { half = polygon([[2.2 mm, 0.4 mm], [6 mm, 0.4 mm], [8 mm, 6 mm], [8.5 mm, 18 mm], [7 mm, 27.6 mm], [4.4 mm, 27.6 mm], [4.4 mm, 23 mm], [2.2 mm, 23 mm]]) }
  grip = revolve(plan, axis: y)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}""")

# ---- レバーとダイヤル (倒した位置を基準の形にする) ----
LV.P=(-68.989,-56.0); LV.C=42.35; LV.D=(-52.5-42.35*math.cos(30*D),-42.35*0.5); LV.TH=-14.0; LV.SNAP=97.0; LV.BETA=720/33
def _pol(o,r,a): return (o[0]+r*math.sin(a*D),o[1]+r*math.cos(a*D))      # 角度は上が0、奥が+
def _yz(p): return f"[{p[0]:.3f} mm, {p[1]:.3f} mm]"
LV.CL=[_yz(_pol(LV.P,40,52)),_yz(_pol(LV.P,40,52+LV.TH))]
def lever_parts(tooth=-2.0):
    P0,D0=LV.P,LV.D; B0=(-52.5,0.0); u=(-1.0,0.0); n=(-u[1],u[0])
    bl=lambda q,h:(B0[0]+q*u[0]+h*n[0],B0[1]+q*u[1]+h*n[1])
    K=(-79.5,13.3); H=(-56.0,50.0); LV.H=H
    fan=[D0]+[_pol(D0,r_,a) for r_,a in((21,-114),(26.5,-86),(27,-66),(32.5,-62),(32.5,-28),(26,-24))]
    post=lambda r_,a:_yz(_pol(D0,r_,a))
    T=_pol(P0,40,52); T0=_pol(P0,7.5,75)
    w('lever_l.part',f"""partdown 3
part "レバー" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 60)
  // 倒した位置の形。左の側板のすぐ外で、下の軸を中心に前後へ倒れる
  sketch plan on yz(-52.6 mm) {{
    hub = circle(r: 10 mm, center: {_yz(P0)})
    arm = stroke([{_yz(P0)}, {_yz(D0)}, {_yz(K)}, {_yz(H)}], width: 11 mm)
    eye = circle(r: 8 mm, center: {_yz(D0)})
    // ダイヤルを受ける扇形
    fan = polygon([{", ".join(_yz(q) for q in fan)}])
    grip = circle(r: 6.5 mm, center: {_yz(H)})
    outline = hub + arm + eye + fan + grip
  }}
  plate = extrude(plan, 5.6 mm)
  sketch tongue_plan on yz(-50 mm) {{
    // 軸が休みの位置のときだけ、止めの円板の切り欠きに入る舌
    tongue = polygon([{_yz(bl(12.3,-2.1))}, {_yz(bl(14.5,-2.6))}, {_yz(bl(31,-2.6))}, {_yz(bl(31,2.6))}, {_yz(bl(14.5,2.6))}, {_yz(bl(12.3,2.1))}])
  }}
  tongue = extrude(tongue_plan, 3 mm)
  // 側板のくぼみに、とがり先のねじを押し当てる、しなる腕
  sketch click_plan on yz(-49.8 mm) {{ click = stroke([{_yz(T0)}, {_yz(T)}], width: 8 mm) + circle(r: 4.6 mm, center: {_yz(T)}) }}
  click = extrude(click_plan, 2.8 mm)
  click_screw = hole(plate.right, at: {_yz(T)}, d: 2.7 mm)
  dial_bore = hole(plate.right, at: {_yz(D0)}, d: 7.7 mm)
  // レバーの軸の首が入る穴。ふたをねじの頭が押さえる
  sketch pivot_plan on plate.right {{ bore = move(circle(d: 8.3 mm) & rect(7 mm, 30 mm, center: [0.4 mm, 0]), by: {_yz(P0)}) }}
  pivot_bore = cut(pivot_plan, depth: 4.2 mm)
  pivot_screw = hole(plate.left, at: [{-P0[0]:.3f} mm, {P0[1]:.3f} mm], d: 3.4 mm)
  // 指で持つ棒、ばねの柱、ダイヤルの回りすぎ止め、いまの数字をはさむ印
  sketch knob_plan on yz(-74 mm) {{ knob = circle(r: 6.5 mm, center: {_yz(H)}) }}
  knob = extrude(knob_plan, 22 mm)
  sketch spring_post_plan on yz(-62 mm) {{ post = circle(d: 3.5 mm, center: {post(17.6,-100)}) + circle(d: 3.6 mm, center: {post(23.3,-75)}) }}
  posts = extrude(spring_post_plan, 10 mm)
  sketch mark_plan on yz(-65.6 mm) {{ marks = circle(d: 3 mm, center: {post(30.4,-57.5)}) + circle(d: 3 mm, center: {post(30.4,-32.5)}) }}
  marks = extrude(mark_plan, 14 mm)
  frame pivot = place(origin: [0, {P0[0]} mm, {P0[1]} mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame dial = place(origin: [0, {D0[0]:.4f} mm, {D0[1]:.4f} mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame pivot_bolt = place(origin: [-52.6 mm, {P0[0]} mm, {P0[1]} mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame click_tip = place(origin: [-54.65 mm, {T[0]:.3f} mm, {T[1]:.3f} mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame click_nut = place(origin: [-49.85 mm, {T[0]:.3f} mm, {T[1]:.3f} mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(plate.right, at: [0, 0])
}}""")
    w('lever_r.part',f"""partdown 3
part "レバーの右の腕" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 50)
  // ダイヤルの軸の右の端を支える
  sketch plan on yz(24.2 mm) {{
    hub = circle(r: 9 mm, center: {_yz(P0)})
    arm = stroke([{_yz(P0)}, {_yz(D0)}], width: 10 mm)
    eye = circle(r: 7 mm, center: {_yz(D0)})
    outline = hub + arm + eye }}
  plate = extrude(plan, 3.2 mm)
  sketch hub_plan on plate.right {{ hub = circle(r: 9 mm, center: {_yz(P0)}) }}
  hub = extrude(hub_plan, 9 mm)
  sketch bore_plan on plate.left {{ bore = move(circle(d: 9.2 mm) & rect(7.8 mm, 30 mm), by: [{-P0[0]:.3f} mm, {P0[1]:.3f} mm]) }}
  bore = cut(bore_plan)
  dial_bore = hole(plate.left, at: [{-D0[0]:.3f} mm, {D0[1]:.3f} mm], d: 7.3 mm)
  // 軸の平らな面を押さえるねじ
  grub = hole(place(origin: [32 mm, {P0[0]-9} mm, {P0[1]} mm], z: [0, -1, 0], x: [1, 0, 0]), at: [0, 0], d: 2.7 mm, depth: 7 mm)
  frame grub_seat = place(origin: [32 mm, {P0[0]-13.85:.2f} mm, {P0[1]} mm], z: [0, -1, 0], x: [1, 0, 0])
  frame grub_nut = place(origin: [32 mm, {P0[0]-9.05:.2f} mm, {P0[1]} mm], z: [0, -1, 0], x: [1, 0, 0])
  frame pivot = place(origin: [0, {P0[0]} mm, {P0[1]} mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(plate.left, at: [0, 0])
}}""")
    w('lever_rod.part',f"""partdown 3
part "レバーの軸" {{
  material "PETG"
  color "#8d989e"
  made by print(walls: 5, infill: 100)
  // 左右の腕を同じだけ倒す。寝かせて印刷する
  sketch plan on xy(-45 mm) {{ outline = {DD(9.0,7.6)} }}
  rod = extrude(plan, 90 mm)
  sketch neck_plan on xy(-51.1 mm) {{ outline = circle(d: 8.1 mm) & rect(30 mm, 6.8 mm, center: [0, -0.4 mm]) }}
  neck = extrude(neck_plan, 6.1 mm)
  tap = hole(neck.bottom, at: [0, 0], d: 2.7 mm, depth: 12 mm)
  frame pivot = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])
  frame print_bed = place(origin: [0, -3.8 mm, 0], z: [0, -1, 0], x: [1, 0, 0])
}}""")
    w('dial_shaft.part',f"""partdown 3
part "ダイヤルの軸" {{
  material "PETG"
  color "#8d989e"
  made by print(walls: 5, infill: 100)
  // z は左向き。つばと2つの段で、軸も歯車も左右にずれない
  sketch plan on xy(-24.1 mm) {{ outline = {DD(9.0,5.6)} }}
  rod = extrude(plan, 70.7 mm)
  sketch collar_plan on xy(23.95 mm) {{ outline = {DD(11.4,5.6)} }}
  collar = extrude(collar_plan, 1.4 mm)
  sketch left_plan on xy(46.6 mm) {{ outline = {DD(7.4,5.6)} }}
  left_neck = extrude(left_plan, 21.2 mm)
  sketch right_plan on xy(-28 mm) {{ outline = {DD(7.0,5.6)} }}
  right_neck = extrude(right_plan, 3.9 mm)
  tap = hole(left_neck.top, at: [0, 0], d: 2.7 mm, depth: 12 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame back = place(origin: [0, 0, 0], z: [0, 0, -1], x: [1, 0, 0])
  frame bolt = place(origin: [0, 0, 69.4 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(origin: [0, -2.8 mm, 10 mm], z: [0, -1, 0], x: [1, 0, 0])
}}""")
    bore=DD(9.2,5.75)
    w('pinion.part',f"""partdown 3
part "ダイヤルの歯車" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 60)
  param tooth_turn = {tooth:.3f} deg in -20..20 deg "歯の位相"
  // 入力の車の44歯にかむ33歯。歯先を少し落とし、歯の山どうしが当たりにくくする
  sketch gear_plan on xy(21 mm) {{ teeth = turn(gear(33, module: 1.1 mm, backlash: 0.25 mm), tooth_turn) & circle(r: 18.95 mm)
    bore = {bore}
    outline = teeth - bore }}
  gear = extrude(gear_plan, 2.8 mm)
  sketch hub_plan on xy(2.15 mm) {{ ring = circle(r: 7 mm)
    bore = {bore}
    outline = ring - bore }}
  hub = extrude(hub_plan, 18.85 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(gear.top, at: [0, 0])
}}""")
    # 戻り止めの歯: 爪の先は 130度、歯の面は 6度先
    b=LV.BETA; pts=[]
    for k in range(10,-1,-1):
        a=130+6-k*b; pts.append((11,a-0.05)); pts.append((13,a)); 
        for q in(.25,.5,.75): 
            if k>0: pts.append((13-2*q,a+b*q))
    pts+= [(13-2*q,136+b*q) for q in(.25,.5,.75,1)]
    a0=136+b; a1=136-10*b+360; pts+= [(11,a0+(a1-a0)*q) for q in(.25,.5,.75)]
    poly="polygon(["+", ".join(pt(r_,a) for r_,a in pts)+"])"
    w('dial_ratchet.part',f"""partdown 3
part "ダイヤルの戻り止め" {{
  material "PETG"
  color "#5b6b73"
  made by print(walls: 4, infill: 60)
  // 1数字ごとに1つの歯。倒している間、爪が当たって数字が戻らない
  sketch plan on xy(-2 mm) {{ teeth = {poly}
    bore = {bore}
    outline = teeth - bore }}
  wheel = extrude(plan, 4 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(wheel.bottom, at: [0, 0])
}}""")
    # 爪 (台に差す)。座標は足の中心 (y=-70, z=-41) から
    q=_pol(D0,12.05,130); rel=lambda y,z:f"[{y+70:.3f} mm, {z+41:.3f} mm]"
    w('dial_pawl.part',f"""partdown 3
part "ダイヤルの爪" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 100)
  // しなって1数字ずつカチッと進ませ、逆には回らせない
  sketch foot_plan on yz(-2 mm) {{ foot = rect(9 mm, 11.5 mm, center: [0, 5.85 mm]) }}
  foot = extrude(foot_plan, 8 mm)
  sketch plan on yz(-2 mm) {{
    foot = rect(9 mm, 11.5 mm, center: [0, 5.85 mm])
    post = polygon([{rel(-74.3,-31)}, {rel(-66.3,-31)}, {rel(-70,-18)}, {rel(-73.6,-18)}])
    leaf = stroke([{rel(-73,-19)}, {rel(-74.9,-24.3)}, {rel(-76.9,-27.4)}, {_yz((q[0]+70,q[1]+41))}], width: 1.1 mm)
    outline = foot + post + leaf }}
  pawl = extrude(plan, 4 mm)
  // 台の下からネジで留める
  tap = hole(place(origin: [2 mm, 0, 0.1 mm], z: [0, 0, -1], x: [1, 0, 0]), at: [0, 0], d: 2.7 mm, depth: 10 mm)
  frame seat = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(foot.left, at: [0, 0])
}}""")
    # ダイヤル
    R=28.0; fr0=-45.0; circ=2*math.pi*R; arcs=[]
    for k in range(11):
        hh=7.0 if k==10 else 7.4; a=fr0-k*b; c=((a+90+180)%360-180)/360*circ
        arcs.append(f'move(turn(text("{k}", height: {hh} mm, font: bold, at: [0, {-hh/2} mm], align: center), -90 deg), by: [{c:.3f} mm, 59.6 mm])')
    h=math.degrees(math.asin(1.8/23.3)); rib0=-75+h; rib1=rib0+360-10*b-2*h-0.6; LV.stop=(rib0,rib1)
    sec=[pt(21.6,rib0+(rib1-rib0)*i/16) for i in range(17)]+[pt(25.8,rib1-(rib1-rib0)*i/16) for i in range(17)]
    dbore=DD(7.55,5.75)
    w('dial.part',f"""partdown 3
part "ダイヤル" {{
  material "PETG"
  color "#f4efe4"
  made by print(walls: 3, infill: 25)
  // z は左向き。0から10までの数字が1つずつ、21.8度おきに並ぶ
  sketch face_plan on xy(66.4 mm) {{ teeth = circle(r: 29.6 mm) - spin(circle(d: 2.6 mm, center: [30.2 mm, 0]), count: 33) }}
  face = extrude(face_plan, 3 mm)
  sketch rim_plan on xy(53.6 mm) {{ outer = circle(r: {R} mm)
    inner = circle(r: 25.4 mm)
    outline = outer - inner }}
  rim = extrude(rim_plan, 13 mm)
  // 0 と 10 で止まる、内側の壁
  sketch rib_plan on xy(55 mm) {{ rib = polygon([{", ".join(sec)}]) }}
  rib = extrude(rib_plan, 12 mm)
  sketch hub_plan on xy(62.6 mm) {{ hub = circle(r: 7 mm) }}
  hub = extrude(hub_plan, 4 mm)
  sketch bore_plan on xy(62 mm) {{ bore = {dbore} }}
  bore = cut(bore_plan, depth: 6 mm, up: true)
  screw = hole(face.top, at: [0, 0], d: 3.4 mm)
  sketch digits_plan on xz {{ digits = {" + ".join(arcs)} }}
  digits = cut(digits_plan, depth: 1 mm, wrap: rim.side(outer))
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(face.top, at: [0, 0])
}}""")
    # うず巻きばね: 内から外へ、回す向きと逆に巻く
    N=150; r0,r1=6.9,14.0; turns=(r1-r0)/1.75; a_end=-100+14; P=[]
    for i in range(N+1):
        t=i/N; P.append((r0+(r1-r0)*t, a_end+turns*360*(1-t)))
    P+=[(15.4,-100+7),(17.2,-100+8.5)]
    w('dial_spring.part',f"""partdown 3
part "ダイヤルを0へ戻すばね" {{
  material "PETG"
  color "#cfd8d6"
  made by print(walls: 2, infill: 100)
  // 半回転巻いてからダイヤルを付けると、いつも0へ戻る力が残る
  sketch plan on xy(54 mm) {{
    coil = stroke([{", ".join(pt(a,c) for a,c in P)}], width: 0.8 mm)
    hub = circle(r: 7 mm)
    eye = circle(r: 3.1 mm, center: {pt(17.6,-100)})
    bore = {DD(7.6,5.8)}
    pin = circle(d: 3.9 mm, center: {pt(17.6,-100)})
    outline = coil + hub + eye - bore - pin }}
  spring = extrude(plan, 8 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(spring.bottom, at: [0, 0])
}}""")
    # 止めの円板 (入力の軸の左端)。軸の休みの角度 3.5度を引く
    a=math.degrees(math.atan2(u[0],u[1]))-3.5; e=(math.cos(a*D),math.sin(a*D)); m=(-e[1],e[0]); q2=lambda r_,h_:f"[{r_*e[0]+h_*m[0]:.3f} mm, {r_*e[1]+h_*m[1]:.3f} mm]"
    b_=(LV.SNAP-3.5)*D; e2=(math.cos(b_),math.sin(b_)); m2=(-e2[1],e2[0]); v2=lambda r_,h_:f"[{r_*e2[0]+h_*m2[0]:.3f} mm, {r_*e2[1]+h_*m2[1]:.3f} mm]"
    # カチッと止まるばね。円板の右わきに、上から下がる板ばね。山は45度の斜面にすわる
    N=(-52.5+20.36*math.sin(LV.SNAP*D),20.36*math.cos(LV.SNAP*D))
    w('snap_spring.part',f"""partdown 3
part "クランクを真上で止めるばね" {{
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 100)
  // 左の側板の外側に2本のボルトで付く。寝かせて印刷する
  sketch plan on yz(-53.5 mm) {{
    top = rect(26.7 mm, 7 mm, center: [-17.35 mm, 27.5 mm])
    side = rect(10 mm, 25 mm, center: [-19 mm, 18.5 mm])
    leaf = rect(2.4 mm, {24.5-N[1]:.3f} mm, center: [-29.6 mm, {(24.5+N[1])/2:.3f} mm])
    outline = top + side + leaf }}
  body = extrude(plan, 7 mm)
  sketch pad_plan on yz(-46.5 mm) {{ pads = rect(16 mm, 7 mm, center: [-12 mm, 27.5 mm]) + rect(10 mm, 8 mm, center: [-19 mm, 10 mm]) }}
  pads = extrude(pad_plan, 0.5 mm)
  // くぼみに落ちる丸い山
  sketch nose_plan on yz(-53.5 mm) {{ nose = circle(r: 2 mm, center: {_yz(N)}) + polygon([[-29.6 mm, {N[1]+4.5:.3f} mm], [{N[0]-0.6:.3f} mm, {N[1]+1.9:.3f} mm], [{N[0]-0.6:.3f} mm, {N[1]-1.9:.3f} mm], [-29.6 mm, {N[1]-2:.3f} mm], [-28.5 mm, {N[1]-2:.3f} mm], [-28.5 mm, {N[1]+1:.3f} mm]]) }}
  nose = extrude(nose_plan, 2.8 mm)
  mounts = hole(body.left, at: [[10 mm, 27.5 mm], [19 mm, 9.5 mm]], d: 3.4 mm, counterbore_d: 6.4 mm, counterbore_depth: 0.7 mm)
  // 強さを決めるボルトの穴。板ばねの根もとを横から押す
  adjust = hole(place(origin: [-50 mm, -14 mm, 15.5 mm], z: [0, 1, 0], x: [1, 0, 0]), at: [0, 0], d: 2.7 mm, depth: 10 mm)
  frame seat = place(origin: [0, 0, 0], z: [-1, 0, 0], x: [0, 0, 1])
  frame mount_a = place(origin: [-52.8 mm, -10 mm, 27.5 mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame mount_b = place(origin: [-52.8 mm, -19 mm, 9.5 mm], z: [-1, 0, 0], x: [0, 0, 1])
  frame adjust_bolt = place(origin: [-50 mm, -8.3 mm, 15.5 mm], z: [0, 1, 0], x: [1, 0, 0])
  frame adjust_nut = place(origin: [-50 mm, -13.95 mm, 15.5 mm], z: [0, 1, 0], x: [1, 0, 0])
  frame print_bed = place(body.left, at: [0, 0])
}}""")
    w('lock_disc.part',f"""partdown 3
part "止めの円板" {{
  material "PETG"
  color "#2f7f86"
  made by print(walls: 4, infill: 50)
  // クランクと一緒に回る。内側の段の切り欠きが、レバーの舌と合うのは1回転に1度だけ
  sketch plan on xy(1.6 mm) {{ disc = circle(r: 20 mm)
    notch = polygon([{q2(11.9,-2.5)}, {q2(14,-2.95)}, {q2(18,-2.95)}, {q2(21,-5.2)}, {q2(21,5.2)}, {q2(18,2.95)}, {q2(14,2.95)}, {q2(11.9,2.5)}])
    outline = disc - notch }}
  disc = extrude(plan, 3.8 mm)
  // 外側の段。クランクが真上のとき、ばねの山がこの V のくぼみに落ちて、カチッと止まる
  sketch snap_plan on xy(5.4 mm) {{ disc = circle(r: 20 mm)
    dent = polygon([{v2(17.47,0)}, {v2(20.8,3.33)}, {v2(20.8,-3.33)}])
    outline = disc - dent }}
  snap = extrude(snap_plan, 2.5 mm)
  sketch bore_plan on xy(1.6 mm) {{ bore = circle(d: 8.3 mm) & rect(30 mm, 7 mm, center: [0, 0.4 mm]) }}
  bore = cut(bore_plan, depth: 4.5 mm, up: true)
  screw = hole(snap.top, at: [0, 0], d: 3.4 mm, counterbore_d: 6.4 mm, counterbore_depth: 0.4 mm)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame bolt = place(origin: [0, 0, 7.5 mm], z: [0, 0, 1], x: [1, 0, 0])
  frame print_bed = place(snap.top, at: [0, 0])
}}""")
def lever_asm(A,fr,v):
    P0=LV.P
    A('  // レバー。0度が倒した(数字を入れる)位置、-14度が戻した位置')
    fr('at_lever',0,P0[0],P0[1],-1)
    A('  use lever_l = part("lever_l.part")'); A('  use lever_r = part("lever_r.part")'); A('  use lever_rod = part("lever_rod.part")')
    A(f'  joint lever = revolute(at_lever, lever_l.pivot, same_way: true, limit: -14..0 deg, at: {v["lever"]} deg)')
    A('  joint lever_rod_on = fixed(lever_l.pivot, lever_rod.pivot, same_way: true)'); A('  joint lever_r_on = fixed(lever_rod.pivot, lever_r.pivot, same_way: true)')
    A('  use dial_shaft = part("dial_shaft.part")'); A(f'  joint dial_turn = revolute(lever_l.dial, dial_shaft.seat, same_way: true, limit: 0..{10*LV.BETA:.4f} deg, at: {v["dial"]:.4f} deg)')
    A('  use pinion_l = part("pinion.part")'); A('  use pinion_r = part("pinion.part", mirror: xy)')
    for n in('pinion_l','pinion_r','dial_ratchet','dial'):
        if not n.startswith('pinion'): A(f'  use {n} = part("{n}.part")')
        A(f'  joint {n}_on = fixed(dial_shaft.{"back" if n=="pinion_r" else "seat"}, {n}.seat, same_way: true)')
    A('  use dial_spring = part("dial_spring.part")'); A('  joint dial_spring_on = fixed(lever_l.dial, dial_spring.seat, same_way: true)')
    A('  use dial_pawl = part("dial_pawl.part")'); A('  joint dial_pawl_on = fixed(base.pawl, dial_pawl.seat, same_way: true)')
    A('  use lock_disc = part("lock_disc.part")'); A('  joint lock_disc_on = fixed(shaft_b.lock, lock_disc.seat, same_way: true)')
    fr('at_snap',0,0,0,-1); A('  use snap_spring = part("snap_spring.part")'); A('  joint snap_spring_on = fixed(at_snap, snap_spring.seat, same_way: true)')
    for n,fm,p in(('snap_bolt_a','snap_spring.mount_a','m3x12'),('snap_bolt_b','snap_spring.mount_b','m3x12'),('snap_adjust','snap_spring.adjust_bolt','m3x20'),('dial_bolt','dial_shaft.bolt','m3x10'),('pawl_bolt','base.pawl_bolt','m3x12'),('lock_bolt','lock_disc.bolt','m3x10'),('lever_bolt','lever_l.pivot_bolt','m3x10'),('lever_stop','wall_l.stop','m3x10'),('click_screw','lever_l.click_tip','m3x10'),('lever_grub','lever_r.grub_seat','m3x10')):
        A(f'  use {n} = part("{p}.part")'); A(f'  joint {n}_on = fixed({fm}, {n}.seat, same_way: true)')
    for n,fm in(('snap_nut_a','wall_l.snap_nut_a'),('snap_nut_b','wall_l.snap_nut_b'),('snap_adjust_nut','snap_spring.adjust_nut'),('click_nut','lever_l.click_nut'),('lever_nut','lever_r.grub_nut')):
        A(f'  use {n} = part("m3nut.part")'); A(f'  joint {n}_on = fixed({fm}, {n}.seat, same_way: true)')
    A('  fit snap_threads = threaded(snap_adjust, snap_spring)')
    A('  fit dial_threads = threaded(dial_bolt, dial_shaft)'); A('  fit pawl_threads = threaded(pawl_bolt, dial_pawl)'); A('  fit lock_threads = threaded(lock_bolt, shaft_b)'); A('  fit lever_threads = threaded(lever_bolt, lever_rod)'); A('  fit stop_threads = threaded(lever_stop, wall_l)'); A('  fit click_threads = threaded(click_screw, lever_l)'); A('  fit grub_threads = threaded(lever_grub, lever_r)')

def stop_part():
    w('stop_pawl.part',"""partdown 3
part "逆回り止めの爪" {
  material "PETG"
  color "#d1533a"
  made by print(walls: 4, infill: 100)
  // 原点は足の中心。クランクが逆に回ると歯に突き当たる
  sketch plan on yz {
    foot = rect(7.8 mm, 3.8 mm)
    leaf = stroke([[2 mm, 0.5 mm], [7 mm, 13.5 mm], [11.988 mm, 17.183 mm]], width: 1.3 mm)
    outline = foot + leaf }
  pawl = extrude(plan, 4.8 mm)
  // 足だけ長く、カバーの穴に入る
  sketch foot_plan on pawl.right { foot = rect(7.8 mm, 3.8 mm) }
  foot = extrude(foot_plan, 3 mm)
  frame seat = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 0, 1])
  frame print_bed = place(pawl.left, at: [0, 0])
}""")
def asm(vals=None):
    """vals: 車の目の値と、クランク角(度)。静止時は 3.5"""
    v=dict(crank=3.5,al=0,ar=0,bl=0,br=0,lever=-14,dial=0); v.update(vals or {})
    delta=lambda y,z: math.degrees(math.atan2(y,z))
    dI=delta(-26.25,17.41); dB=delta(-26.25,-17.41)
    tI=(10-(0-dI)-(-(dI+180)))%20; tI=(10-(-dI)+(dI+180))%20
    tFB=(10-(tI-dB)+(dB+180))%20
    if tI>10: tI-=20
    if tFB>10: tFB-=20
    L=[]; A=L.append
    A('partdown 3'); A('assembly "笛の符号の照合機" {')
    A('  // 奥の軸が答え、手前の軸が入力。右側(+x)が4倍の系統、左側(-x)が2倍の系統')
    A('  use base = part("base.part")'); A('  use web = part("web.part")')
    A('  frame origin = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])')
    A('  use wall_r = part("wall_r.part")'); A('  use wall_l = part("wall_l.part", mirror: yz)')
    A('  use hump_r = part("hump.part")'); A('  use hump_l = part("hump.part", mirror: yz)'); A('  use deck = part("deck.part")'); A('  use side_cover = part("side_cover.part")')
    A('  use stop_pawl = part("stop_pawl.part")')
    A('  joint web_on_base = fixed(base.flip, web.flip, same_way: true)')
    def fr(n,x,y,z,zz): A(f'  frame {n} = place(origin: [{x} mm, {y} mm, {z} mm], z: [{zz}, 0, 0], x: [0, 0, 1])')
    fr('at_wall_r',41,0,0,1); A('  joint wall_r_on = fixed(at_wall_r, wall_r.axis_a, same_way: true)')
    fr('at_wall_l',-41,0,0,-1); A('  joint wall_l_on = fixed(at_wall_l, wall_l.axis_a, same_way: true)')
    fr('at_hump_r',27.6,0,0,1); A('  joint hump_r_on = fixed(at_hump_r, hump_r.seat, same_way: true)')
    fr('at_hump_l',-27.6,0,0,-1); A('  joint hump_l_on = fixed(at_hump_l, hump_l.seat, same_way: true)')
    fr('at_deck',0,0,0,1); A('  joint deck_on = fixed(at_deck, deck.seat, same_way: true)')
    fr('at_cover',46,0,0,1); A('  joint cover_on = fixed(at_cover, side_cover.seat, same_way: true)')
    A('  joint stop_on = fixed(side_cover.pawl, stop_pawl.seat, same_way: true)')
    # ねじ
    A('  use base_bolts_r = part("m3x12.part", copies: 3)'); A('  joint base_bolts_r_on = fixed(wall_r.screw_seats, base_bolts_r.seat, same_way: true)')
    A('  use base_bolts_l = part("m3x12.part", copies: 3)'); A('  joint base_bolts_l_on = fixed(wall_l.screw_seats, base_bolts_l.seat, same_way: true)')
    A('  use cover_bolts = part("m3x10.part", copies: 3)'); A('  joint cover_bolts_on = fixed(side_cover.screw_seats, cover_bolts.seat, same_way: true)')
    A('  use web_bolts = part("m3x16csk.part", copies: 2)'); A('  joint web_bolts_on = fixed(base.web_seats, web_bolts.seat, same_way: true)')
    [(A(f'  use tension_bolt_{i} = part("m3x20.part")'),A(f'  joint tension_bolt_{i}_on = fixed(base.tension_{i}, tension_bolt_{i}.seat, same_way: true)'),A(f'  use tension_nut_{i} = part("m3nut.part")'),A(f'  joint tension_nut_{i}_on = fixed(base.tension_nut_{i}, tension_nut_{i}.seat, same_way: true)'),A(f'  fit tension_threads_{i} = threaded(tension_bolt_{i}, base)')) for i in range(4)]
    [(A(f'  use base_nut_{k} = part("m3nut.part")'),A(f'  joint base_nut_{k}_on = fixed(base.nut_{k}, base_nut_{k}.seat, same_way: true)')) for k in('r0','r1','r2','l0','l1','l2')]
    [(A(f'  use cover_nut_{k} = part("m3nut.part")'),A(f'  joint cover_nut_{k}_on = fixed(wall_r.cover_nut_{k}, cover_nut_{k}.seat, same_way: true)')) for k in 'abc']
    for k,x in(('r',1),('l',-1)):
        A(f'  use roof_bolt_{k} = part("m3x25csk.part")'); A(f'  joint roof_bolt_{k}_on = fixed(wall_{k}.roof, roof_bolt_{k}.seat, same_way: true)')
        A(f'  use roof_nut_{k} = part("m3nut.part")'); A(f'  frame at_roof_nut_{k} = place(origin: [{x*22.45} mm, -26.25 mm, 34.5 mm], z: [{x}, 0, 0], x: [0, 1, 0])'); A(f'  joint roof_nut_{k}_on = fixed(at_roof_nut_{k}, roof_nut_{k}.seat, same_way: true)')
    A('  fit web_threads = threaded(web_bolts, web)');
    # 止めばね
    for k in('ar','al','br','bl'):
        A(f'  use spring_{k} = part("detent.part")'); A(f'  joint spring_{k}_on = fixed(base.spring_{k}, spring_{k}.seat, same_way: true)')
    # 軸
    fr('ax_a',0,0,0,-1); fr('ax_b',0,-52.5,0,-1); fr('ax_i',46.6,-26.25,17.41,-1)
    A('  use shaft_a = part("shaft_a.part")'); A('  use shaft_b = part("shaft_b.part")')
    A(f'  joint crank_turn = revolute(ax_a, shaft_a.back_seat, same_way: true, at: {v["crank"]} deg)')
    A(f'  joint shaft_b_turn = revolute(ax_b, shaft_b.back_seat, same_way: true, follows: crank_turn, ratio: 1, at: {v["crank"]} deg)')
    A(f'  use timing_a = part("timing_gear.part")'); A(f'  use timing_b = part("timing_gear.part", tooth_turn: {-tFB:.3f} deg)'); A(f'  use idler = part("idler.part", tooth_turn: {-tI:.3f} deg)')
    A('  joint timing_a_on = fixed(shaft_a.gear_seat, timing_a.seat, same_way: true)'); A('  joint timing_b_on = fixed(shaft_b.gear_seat, timing_b.seat, same_way: true)')
    A(f'  joint idler_turn = revolute(ax_i, idler.flip, same_way: true, follows: crank_turn, ratio: -1, at: {-v["crank"]} deg)')
    A('  use crank = part("crank.part")'); A('  joint crank_on = fixed(shaft_a.crank_seat, crank.seat, same_way: true)')
    A('  use crank_bolt = part("m3x10.part")'); A('  joint crank_bolt_on = fixed(crank.screw, crank_bolt.seat, same_way: true)'); A('  use crank_nut = part("m3nut.part")'); A('  joint crank_nut_on = fixed(shaft_a.nut, crank_nut.seat, same_way: true)')
    A('  use grip = part("grip.part")'); A('  joint grip_on = revolute(crank.grip, grip.seat, same_way: true)')
    A('  frame grip_bolt_seat = place(origin: [0, 0, 22 mm], z: [0, 0, 1], x: [1, 0, 0])') if False else None
    A('  use grip_bolt = part("m4x30.part")'); A('  joint grip_bolt_on = fixed(crank.grip_bolt, grip_bolt.seat, same_way: true)'); A('  use grip_nut = part("m4nut.part")'); A('  joint grip_nut_on = fixed(crank.grip_nut, grip_nut.seat, same_way: true)')
    # 指
    for ax,sh in(('a','shaft_a'),('b','shaft_b')):
        for sd,sg in(('r',1),('l',-1)):
            k=ax+sd; ph=0 if ax=='a' else 180
            A(f'  use disc_{k} = part("finger_disc.part")'); A(f'  use finger_{k} = part("finger.part")');
            A(f'  joint disc_{k}_on = fixed({sh}.disc_{sd}{"_far" if ax=="b" else ""}, disc_{k}.seat, same_way: true)')
            phi=(v['crank']-ph); e=tip(phi,ON,OFF,g)-g.r_in
            A(f'  joint finger_{k}_slide = prismatic(disc_{k}.rail, finger_{k}.rail, same_way: true, limit: 0..2.9 mm, at: {e:.3f} mm)')
    # 車
    X=dict(ring_a=27.0,ring_b=34.8,plate_a=16.8,hub_b=13.8,gear_a=40.4,loose_a=34.8,pawls_a=21.4,loose_b=40.4,pawls_b=34.1)
    for sd,sg in(('r',1),('l',-1)):
        ra = 2 if sd=='r' else 1          # A→B の比 (右=4倍系, 左=2倍系)
        za=40 if sd=='r' else 30; zb=20 if sd=='r' else 30
        a=-v['a'+sd]*U; b=-v['b'+sd]*U
        F='seat' if sg==1 else 'flip'      # 部品の z を内向きに
        def put(name,file,opts,ax,joint):
            A(f'  use {name} = part("{file}"{opts})'); fr('at_'+name,sg*X[name[:-2]],0 if ax=='a' else -52.5,0,-1)
            inward = not name.startswith('hub')
            f=(F if inward else ('flip' if sg==1 else 'seat'))
            A(f'  joint {joint} = revolute(at_{name}, {name}.{f}, same_way: true')
        def close(extra,at): L[-1]+=f'{extra}, at: {at:.4f} deg)'
        for nm,file,opts in(('ring_a_'+sd,'ring_a.part',f', side: {sg}'),):
            put(nm,file,opts,'a','answer_'+sd); close('',a)
        put('plate_a_'+sd,'plate_a.part',f', side: {sg}','a','plate_a_'+sd+'_turn'); close(f', follows: answer_{sd}, ratio: 1',a)
        put('gear_a_'+sd,'gear_a.part',f', teeth: {za}','a','gear_a_'+sd+'_turn'); close(f', follows: answer_{sd}, ratio: 1',a)
        put('ring_b_'+sd,'ring_b.part',f', side: {sg}','b','input_'+sd); close('',b)
        put('hub_b_'+sd,'hub_b.part',f', side: {-sg}','b','hub_b_'+sd+'_turn'); close(f', follows: input_{sd}, ratio: 1',b)
        tb= 9 if zb==20 else 6
        put('loose_a_'+sd,'loose.part',f', teeth: 20, neck: 8.3 mm, tooth_turn: 9 deg','a','loose_a_'+sd+'_turn'); close(f', follows: input_{sd}, ratio: -2',-2*b)
        put('pawls_a_'+sd,'pawls.part',f', side: {sg}','a','pawls_a_'+sd+'_turn'); close(f', follows: input_{sd}, ratio: -2',-2*b)
        put('loose_b_'+sd,'loose.part',f', teeth: {zb}, neck: 1.2 mm, tooth_turn: {tb} deg','b','loose_b_'+sd+'_turn'); close(f', follows: answer_{sd}, ratio: {-ra}',-ra*a)
        put('pawls_b_'+sd,'pawls.part',f', side: {sg}','b','pawls_b_'+sd+'_turn'); close(f', follows: answer_{sd}, ratio: {-ra}',-ra*a)
    A('  use idler_post = part("idler_post.part")'); fr('at_post',46,-26.25,17.41,1); A('  joint idler_post_on = fixed(at_post, idler_post.seat, same_way: true)')
    lever_asm(A,fr,v)
    A('}')
    L2=[x for x in L if x]
    open(OUT+'main.asm.txt','w').write("\n".join(L2)+"\n"); return tI,tFB
if __name__=="__main__":
    w('ring_a.part',ring('A',[(v*6)%11 for v in range(11)]))
    w('ring_b.part',ring('B',list(range(11))))
    parts()
    frame_parts()
    stop_part(); lever_parts(); print(asm())
