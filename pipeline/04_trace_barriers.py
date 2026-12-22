"""Step 4: place every barrier and dam on its stream segment, and trace upstream of each lowermost barrier."""
import project  # sets the working directory to the project root
from network import *
tr=Transformer.from_crs(4326,5070,always_xy=True)
x=pd.read_excel('data/inputs/lowermost-barriers.xlsx',sheet_name=1)
low=[f['attributes'] for f in json.load(open('data/layers/low.json'))]
tree=STRtree(geo)
# lowermost: match
bx,by=tr.transform(x.X.values,x.Y.values)
lx,ly=tr.transform(np.array([a['X'] for a in low]),np.array([a['Y'] for a in low]))
T_='Total upstream distance (km)';NX='Distance to next upstream barrier (km)'
bseg=np.full(len(x),-1);unm=[]
for i,r in x.iterrows():
    d=np.hypot(lx-bx[i],ly-by[i]);c=[j for j in np.where(d<5)[0]]
    nm=[j for j in c if low[j]['BarrierName']==r.BarrierName] or c
    if nm:
        a=low[nm[0]]
        if a.get('NHDPlusID') and int(a['NHDPlusID']) in pos: bseg[i]=pos[int(a['NHDPlusID'])]
    if bseg[i]<0: unm.append((i,r.MAINSTREAM,r.BarrierName,len(nm)))
print('unmatched',unm)
xn={(a['X'],a['Y']) for a in low}
print('layer-only',[(a['BarrierName'],a['MAINSTREAM']) for j,a in enumerate(low) if np.hypot(bx-lx[j],by-ly[j]).min()>5])
for i in [u_[0] for u_ in unm]:
    p=points(bx[i],by[i]);c=tree.query_nearest(p);d=geo[c[0]].distance(p)
    if d<200:bseg[i]=c[0]
    print(i,x.BarrierName[i],d)
# dams
dams=json.load(open('data/layers/dams.json'));ds=np.full(len(dams),-1);dd=[]
for k,f in enumerate(dams):
    p=(f['attributes']['Permanent_Identifier'] or '').strip('{}').upper()
    g=f['geometry']; pt=points(g['x'],g['y'])
    if p in pid: ds[k]=pid[p];dd.append(geo[ds[k]].distance(pt))
    else:
        c=tree.query_nearest(pt)
        if geo[c[0]].distance(pt)<150: ds[k]=c[0]
print('dams on net',(ds>=0).sum(),'pid match',len(dd),np.percentile(dd,[50,90,99,100]) if dd else '')
stop=np.zeros(N,bool);stop[ds[ds>=0]]=1;stop[bseg[bseg>=0]]=1
rows=[];U={};V={}
for i in range(len(x)):
    s=bseg[i]
    if s<0: rows.append((np.nan,)*2);continue
    a=up(s);af=up(s,force=True) if div[s]==2 else a
    t=x[T_][i]
    if af is not a and t==t and abs(L[list(af)].sum()-t)<abs(L[list(a)].sum()-t):a=af;fo=True
    else:fo=False
    b=up(s,stop,fo);U[i]=a;V[i]=b;rows.append((L[list(a)].sum(),L[list(b)].sum()))
x['tt'],x['tn']=zip(*rows)
pickle.dump((x,bseg,ds,U,V),open('data/work/t2.pkl','wb'))
