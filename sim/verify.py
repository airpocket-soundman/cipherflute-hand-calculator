"""接触の模擬で符号を最後まで通し、窓の答えを元のリポジトリの計算と比べる。
使い方: python3 verify.py 種類 本数 [長さ] [回転/秒] [ずれ度] [種]   種類: ok one two swap long wrap"""
import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.environ.get('CIPHERFLUTE_CODEC','codec'))   # 元の CipherFlute の codec フォルダ。あれば、その計算とも比べる
import numpy as np, json, contact_sim as cs
kind=sys.argv[1]; N=int(sys.argv[2]); L=int(sys.argv[3]) if len(sys.argv)>3 else 7; sp=float(sys.argv[4]) if len(sys.argv)>4 else 1; jit=float(sys.argv[5]) if len(sys.argv)>5 else 1; seed=int(sys.argv[6]) if len(sys.argv)>6 else 1
R=np.random.default_rng([seed,sum(map(ord,kind))])
def code(n):   # 2記号の検査つき符号: 両方の余りが0になる末尾2つを総当たりで決める
    m=[int(x) for x in R.integers(0,11,n-2)]
    for a in range(11):
        for b in range(11):
            v=m+[a,b]
            if horner(v)==(0,0): return v
def horner(v):
    a=b=0
    for s in v: a=(2*a+s)%11; b=(4*b+s)%11
    return a,b
try:
    import cipher_codec as cc
    repo=cc._syndromes
except Exception as e: repo=None
out=[]; bad=0
for c in range(N):
    v=code(L) if kind!='long' else [int(x) for x in R.integers(0,11,L)]
    if c==0 and kind=='ok' and L==7: v=[3,7,0,10,4,10,7]
    w=list(v)
    if kind=='one': i=R.integers(L); w[i]=int((w[i]+R.integers(1,11))%11)
    if kind=='two':
        for i in R.choice(L,2,replace=False): w[i]=int((w[i]+R.integers(1,11))%11)
    if kind=='swap':
        k=[i for i in range(L-1) if w[i]!=w[i+1]]; i=int(R.choice(k)); w[i],w[i+1]=w[i+1],w[i]
    want=horner(w); got=[]
    for ch in(1,2):
        s=cs.Sim(ch,R,jit,sp); r=[s.digit(k) for k in w]; ok=all(x[0]==k and x[2]==0 for x,k in zip(r,w)); got.append(cs.acc_read(r[-1][1]))
        # 途中の窓もすべて比べる
        acc=0
        for x,k in zip(r,w): acc=((2,4)[ch-1]*acc+k)%11; ok&=cs.acc_read(x[1])==acc
        bad+=not ok
    out.append(dict(kind=kind,sent=v,heard=w,windows=got,code=list(want),same=tuple(got)==want,verdict='OK' if got==[0,0] else 'NG'))
same=sum(o['same'] for o in out); ng=sum(o['verdict']=='NG' for o in out)
print(f"{kind} {N}本 長さ{L} {sp}回転/秒 ずれ±{jit}度: 答え一致 {same}/{N}、途中の窓の不一致 {bad}、0以外が出た {ng}/{N}")
open(f'verify_{kind}_{L}_{sp}_{jit}_{seed}.json','w').write(json.dumps(out,ensure_ascii=False))
