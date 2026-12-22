"""The stream network: loaded once, then imported by every tracing step.
ul(x) / dl(x) give the segments directly upstream / downstream; up(x, stop) traces upstream."""
import project
import json,glob,numpy as np,pandas as pd,pickle
from shapely import linestrings,points,polygons,contains_xy,STRtree,prepare,unary_union
from shapely.geometry import Polygon
from pyproj import Transformer
Z=np.load('data/work/net.npz');xy,off,L,ft,ida,inn=[Z[k] for k in('xy','off','L','ft','id','inn')];N=len(L)
rows=[r for f in glob.glob('data/topology/*.json') for r in json.load(open(f))]
pos={int(v):i for i,v in enumerate(ida)}
div=np.zeros(N,int);frm=np.zeros(N,np.int64);to=np.zeros(N,np.int64);glh=np.zeros(N,np.int64);pid={}
for i_,p,d,a,b,g in rows:
    k=pos[int(i_)];div[k]=d or 0;frm[k]=a or 0;to[k]=b or 0;glh[k]=g or 0;pid[p.strip('{}').upper()]=k
print('div',np.unique(div,return_counts=True),'nonode',(frm==0).sum())
# in-network flowlines with no FromNode/ToNode: rebuild nodes from endpoint coordinates (1 m)
noid=((frm==0)|(to==0))&(inn==1)
_k=lambda p:[(int(round(a)),int(round(b))) for a,b in p]
_s=_k(xy[off[:-1]]);_e=_k(xy[off[1:]-1]);_nd={}
for i in np.where((frm!=0)&(to!=0))[0]:
    _nd.setdefault(_e[i],int(to[i]));_nd.setdefault(_s[i],int(frm[i]))
_new=-1
for i in np.where(noid)[0]:
    for kk,arr in((_s[i],frm),(_e[i],to)):
        if kk not in _nd:_nd[kk]=_new;_new-=1
        arr[i]=_nd[kk]
print('rebuilt nodes for',noid.sum(),'flowlines km',round(L[noid].sum()))
u,inv=np.unique(np.concatenate([frm,to]),return_inverse=True);F=inv[:N];T=inv[N:]
valid=(frm!=0)&(to!=0)
idx=np.where(valid)[0]
oT=idx[np.argsort(T[idx],kind='stable')];pT=np.searchsorted(T[oT],np.arange(len(u)+1))
oF=idx[np.argsort(F[idx],kind='stable')];pF=np.searchsorted(F[oF],np.arange(len(u)+1))
ul=lambda x:oT[pT[F[x]]:pT[F[x]+1]].tolist()
dl=lambda x:oF[pF[T[x]]:pF[T[x]+1]].tolist()
geo=linestrings(xy,indices=np.repeat(np.arange(N),np.diff(off)))
# dendritic: do not climb out of the head of a minor divergence path
def up(seg,stop=None,force=False):
    seen={seg};st=[seg]
    while st:
        x=st.pop()
        if div[x]==2 and not(force and x==seg): continue
        for y in ul(x):
            if y in seen: continue
            if stop is not None and stop[y]: continue
            seen.add(y);st.append(y)
    return seen
mid=xy[(off[:-1]+off[1:])//2]
