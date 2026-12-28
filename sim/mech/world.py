"""3Dモデルを書き出した JSON (組み上げた姿勢の全部品の形) から、x=一定 の断面の多角形を取り出す"""
import json,base64,gzip,os,numpy as np,trimesh
from shapely.geometry import Polygon
F=os.environ.get('CALC_BUILT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'geometry.json.gz'))
d=json.load(gzip.open(F,'rt') if F.endswith('.gz') else open(F)); B={(b['id'].split('#')[1] if '#' in b['id'] else b['id']):b for b in d['bodies']}
_c={}; _s={}
def mesh(n):
    if n not in _c:
        b=B[n]; q=d['shapes'][b['shape']]; v=np.frombuffer(base64.b64decode(q['positions']),'<f4').reshape(-1,3).astype(float); i=np.frombuffer(base64.b64decode(q['indices']),'<u4').reshape(-1,3)
        M=np.array(b['matrix']).reshape(4,4).T; m=trimesh.Trimesh(v@M[:3,:3].T+M[:3,3],i,process=True); m.merge_vertices(); _c[n]=m
    return _c[n]
def sec(n,x):
    if (n,x) in _s: return _s[n,x]
    s=mesh(n).section(plane_origin=[x,0,0],plane_normal=[1,0,0]); out=Polygon()
    if s is not None:
        for p in sorted((Polygon(np.asarray(q)[:,1:]).buffer(0) for q in s.discrete if len(q)>3),key=lambda q:-q.area): out=out.symmetric_difference(p)
    _s[n,x]=out; return out
