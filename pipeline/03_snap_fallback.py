"""Step 3: fallback snapping. Finds, for each barrier, the nearby segment whose upstream length best matches
the spreadsheet. Step 6 uses it only for barriers whose GLAHF segment does not match the spreadsheet's network length."""
import project  # sets the working directory to the project root
import numpy as np,pandas as pd,glob,pickle
from pyproj import Transformer
from shapely import linestrings,points,STRtree
Z=np.load('data/work/net.npz');xy,off,L,ft,fd=[Z[k] for k in('xy','off','L','ft','fd')]
N=len(L);s=xy[off[:-1]];e=xy[off[1:]-1]
k=lambda a:np.round(a*1).astype(np.int64)
allp=np.vstack([k(s),k(e)]);u,inv=np.unique(allp[:,0]*10**8+allp[:,1],return_inverse=True)
S,E_=inv[:N].copy(),inv[N:].copy()
ok=(ft!=566)&(ft!=428)
idx=np.where(ok)[0]; order=idx[np.argsort(E_[idx],kind='stable')]; ptr=np.searchsorted(E_[order],np.arange(len(u)+1))
def up(seg):
    seen={seg};st=[seg]
    while st:
        x=st.pop()
        for y in order[ptr[S[x]]:ptr[S[x]+1]].tolist():
            if y not in seen: seen.add(y);st.append(y)
    return seen
x=pd.read_excel('data/inputs/lowermost-barriers.xlsx',sheet_name=1)
T='Total upstream distance (km)';NX='Distance to next upstream barrier (km)'
tr=Transformer.from_crs(4326,5070,always_xy=True);bx,by=tr.transform(x.X.values,x.Y.values)
ii=idx; geo=linestrings(xy,indices=np.repeat(np.arange(N),np.diff(off)))
tree=STRtree(geo[ii]);res=[]
for i,r in x.iterrows():
    p=points(bx[i],by[i]);sd=r.snapDist if r.snapDist==r.snapDist else 100
    c=ii[tree.query(p,predicate='dwithin',distance=max(150,sd+60))]
    if len(c)==0: c=ii[tree.query_nearest(p)]
    d=np.array([geo[j].distance(p) for j in c]);c=c[np.argsort(d)][:12];d=np.sort(d)[:12]
    best=None;near=None
    for j,dd in zip(c.tolist(),d):
        q=up(j);tot=L[list(q)].sum()
        t=r[T]
        near=near or (j,tot,dd,q)
        if t==t and t>0:
            er=abs(tot-t)/max(t,1)
            if best is None or er<best[0]-.02: best=(er,(j,tot,dd,q))
    b=best[1] if best else near
    res.append(dict(i=i,seg=b[0],tr=b[1],d=b[2],near=near[1],table=r[T],nx=r[NX]))
R=pd.DataFrame(res);R.to_pickle('data/work/R.pkl')
