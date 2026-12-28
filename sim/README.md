# 動きの模擬

`pip install numpy scipy shapely trimesh networkx rtree mujoco` で動きます。3Dモデルの形は `mech/geometry.json.gz` に入っています。

| ファイル | すること |
|---|---|
| `mech/examples.py out.json` | 7個と31個の例を、歯車の遊びやがたを入れて最後まで通す |
| `mech/sweep.py out.json 12` | がた、印刷の太り、軸の間隔、摩擦、速さを振る |
| `mech/interlock.py` | 止め合い、逆回り止め、カチッと止まる所、行きすぎ、ダイヤルの止め損ない |
| `contact_sim.py` など | 前の段階の簡単な模擬。歯車は歯数の比で、指の出入りは溝の式で動かす |
| `click.py` | カチッと止まるばねの重さの見積もり |
| `verify.py` | 符号をたくさん作って通す。元の CipherFlute の `codec` があれば、環境変数 `CIPHERFLUTE_CODEC` で場所を渡すと、その計算とも比べる |
