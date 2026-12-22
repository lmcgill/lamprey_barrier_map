"""Step 5: follow every stream down its main path to its outlet (the NHDPlus 'terminal path' idea) and keep
the ones whose outlet is a Great Lake, a connecting channel, or within 1.5 km of the shoreline."""
import project  # sets the working directory to the project root
from network import *
from collections import Counter
from shapely import distance
from lakes import great_lakes
# next flowline on the main path (skip minor divergences)
dn=np.full(N,-1)
for i in idx:
    d=dl(i)
    if not d:continue
    m=[y for y in d if div[y]!=2] or d
    dn[i]=m[0]
tp=np.full(N,-1);state=np.zeros(N,int);loops=0
for i in idx:
    path=[];q=i
    while tp[q]<0 and state[q]!=1:
        state[q]=1;path.append(q)
        if dn[q]<0:tp[q]=q;break
        q=dn[q]
    if tp[q]<0:loops+=1;tp[q]=-2;t=-2
    else:t=tp[q]
    for p in path:tp[p]=t if tp[p]==-1 else tp[p];state[p]=2
print('loops',loops);np.save('data/work/tp.npy',tp)
_,_,lake=great_lakes()
big=[]
for f in json.load(open('data/layers/shore.json')):
    r=max((Polygon(r) for r in f['geometry']['rings'] if len(r)>3),key=lambda p:p.area);big.append(r.buffer(0).simplify(30))
S=unary_union(big);prepare(S)
e1=xy[off[1:]-1]
km=Counter()
for i in idx:km[tp[i]]+=L[i]
T_=np.array(list(km));V_=np.array([km[t] for t in T_]);dd=distance(points(e1[T_]),S);inl=(glh[T_]<0)|lake[T_]
good=set(T_[inl|(dd<=1500)].tolist());dr=np.array([t in good for t in tp]);np.save('data/work/dr.npy',dr)
print('km draining to a Great Lake',round(L[dr&valid].sum()))
