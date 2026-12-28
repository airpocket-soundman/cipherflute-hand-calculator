"""7個と31個の例を、歯車の遊びや軸のがたを入れた機構の模擬に通し、毎回の窓をコードと比べる。使い方: python3 examples.py 出力.json"""
import json,sys; from concurrent.futures import ProcessPoolExecutor
from sweep import run,L7,L31
C=[dict(),dict(play=1.5),dict(grow=-.05,jit=1.0,seed=11),dict(grow=.05,jit=1.0,seed=12)]
if __name__=='__main__':
    jobs=[(k,c,v) for k in C for c in(2,1) for v in(L31,L7)]; out=[]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(run,jobs): out.append(r); print(r['kw'],{1:'2倍',2:'4倍'}[r['ch']],r['n'],'個 違う回',r['bad'],'最後の2つ',r.get('last'),'ずれ',r.get('devA'),r.get('devB'),r['first'] if r['bad'] else '',flush=True)
    json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,default=float)
