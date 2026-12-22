"""Step 6: apply the stopping rules, classify every stream, and pack the map data.
Classes: 0 no lowermost barrier downstream, 1 opens if barriers are lost, 2 still behind a barrier, 4 connecting channel, 9 not drawn."""
import project  # sets the working directory to the project root
from network import *
import zlib,base64,re
from shapely import simplify,get_coordinates,get_num_coordinates
from lakes import great_lakes
from match_dams import find
x,bseg,ds,U,V=pickle.load(open('data/work/t2.pkl','rb'));R=pd.read_pickle('data/work/R.pkl')
T_='Total upstream distance (km)';NX='Distance to next upstream barrier (km)'
# duplicate rows: same id, same point, river blank
drop=[i for i in x.index if pd.isna(x.MAINSTREAM[i]) and ((x.X==x.X[i])&(x.Y==x.Y[i])).sum()>1];print('drop',drop,x.BarrierName[drop].tolist())
# Two creeks whose nearest mapped line is the St. Marys River (row numbers count from 0, i.e. spreadsheet row - 2)
NOT_TRACED=(20,21)
stop=np.zeros(N,bool);stop[ds[ds>=0]]=1
bs=bseg.copy()
for i in x.index:
    t=x[T_][i]; cur=L[list(U[i])].sum() if i in U else np.nan
    if t==t and t>0 and not abs(cur-t)<.2*t:
        a=up(R.seg[i]);v=L[list(a)].sum()
        if abs(v-t)<.1*t and R.d[i]<200: bs[i]=R.seg[i]
    if i in drop or i in NOT_TRACED: bs[i]=-1
print('untraced',x.BarrierName[(bs<0)].tolist())
stop[bs[bs>=0]]=1
U={};V={}
for i in x.index:
    s=bs[i]
    if s<0: continue
    a=up(s);fo=False
    if div[s]==2:
        af=up(s,force=True);t=x[T_][i]
        if t==t and abs(L[list(af)].sum()-t)<abs(L[list(a)].sum()-t):a=af;fo=True
    U[i]=a;V[i]=up(s,stop,fo)
tl0=Transformer.from_crs(5070,4326,always_xy=True)
Al=[f for f in json.load(open('data/layers/all.json')) if 'geometry' in f]
tr_=STRtree(geo);pp=points([f['geometry']['x'] for f in Al],[f['geometry']['y'] for f in Al])
adm={}
# RULE: traces stop at Sea Lamprey Upstream Barriers (and other lowermost barriers). Only where the spreadsheet's
# next-barrier length matches a dam in the All Dams layer is that dam added as a stop. No inferred positions.
stop0_=stop.copy();fw_=Transformer.from_crs(4326,5070,always_xy=True)
own_={i:points(*fw_.transform(x.X[i],x.Y[i])) for i in U}
mt,selfd=find(U,bs,stop0_,x,NX,T_,L,div,geo,up,Al,tr_,list(pp),own_)
_n=lambda t:re.sub(r'[^a-z0-9]','',str(t or '').lower())
_D=json.load(open('data/layers/dams.json'))
for i in list(mt):
    k=mt[i]
    if _n(k[6]) and _n(k[6]) not in('unknown','none') and any(_n(d['attributes']['Name'])==_n(k[6]) and pp[k[4]].distance(points(d['geometry']['x'],d['geometry']['y']))<1500 for d in _D):
        print('already in Upstream Barriers, skipped:',x.BarrierName[i],k[6]);del mt[i]
for i,k in mt.items():
    q=k[5];below=1-geo[q].project(pp[k[4]])/max(geo[q].length,1e-9)
    n0=L[list(V[i])].sum();keepq=q==bs[i] or below>.5
    V[i]=(V[i]-up(q))|({q} if keepq else set());stop[q]=True;adm[i]=(int(k[4]),int(q),k[6],round(float(k[3])))
    print('ALLDAMS',x.BarrierName[i],'sheet',round(x[NX][i],1),'layer',round(n0,1),'drawn',round(L[list(V[i])].sum(),1),k[6],'off',round(k[3]))
print('matched',len(adm),'same structure ignored',[x.BarrierName[i] for i in selfd])
# Upstream Barriers dam on the barrier's own mapped segment, more than 500 m upstream: stop there
same=[];_bs={}
for j,k in enumerate(ds):
    if k>=0:_bs.setdefault(int(k),[]).append(j)
for i in V:
    q=int(bs[i]);m0=geo[q].project(own_[i])
    if any(m0-geo[q].project(points(_D[j]['geometry']['x'],_D[j]['geometry']['y']))>500 for j in _bs.get(q,())):
        n0=L[list(V[i])].sum();V[i]={q};same.append(i);print('SAMESEG',x.BarrierName[i],round(n0,1),'->',round(L[q],1))
# five hydropower dams missing from both layers, placed at published coordinates (added by hand)
FIVE={'Foote Dam':('Cooke Dam',44.472669,-83.571677),'Croton Dam':('Hardy Dam',43.48833,-85.63222),'Tippy Dam':('Hodenpyl Dam',44.36286,-85.81997),'9th St. Dam':('Four Mile Dam',45.0933,-83.5025),'Berrien Springs Dam':('Buchanan Dam',41.83957,-86.35105)}
add5={}
for bn,(dn_,la_,lo_) in FIVE.items():
    ii=[i for i in U if str(x.BarrierName[i]).strip().lower()==bn.lower()];assert len(ii)==1,(bn,ii);i=ii[0]
    p_=points(*fw_.transform(lo_,la_));c=[int(k) for k in tr_.query(p_,predicate='dwithin',distance=500) if k in V[i]];assert c,bn
    sz={k:L[list(up(k))].sum() for k in c};mx=max(sz.values());k=min((k for k in c if sz[k]>.9*mx),key=lambda k:geo[k].distance(p_))
    below=1-geo[k].project(p_)/max(geo[k].length,1e-9);n0=L[list(V[i])].sum()
    V[i]=(V[i]-up(k))|({k} if below>.5 else set());stop[k]=True;add5[i]=(dn_,k,la_,lo_)
    print('FIVE',bn,dn_,'m',round(geo[k].distance(p_)),'sheet',round(x[NX][i],1),'before',round(n0,1),'drawn',round(L[list(V[i])].sum(),1))
# Oswego (row 129): end at Lower Fulton Dam and three tributary dams from the All Dams layer
i=129;assert 'Oswego River Lock' in str(x.BarrierName[i])
for n_ in ('Lower Fulton Dam','Frask Dam','Sharps Pond Dam','Gates Dam'):
    f=[f for f in Al if n_ in (f['attributes']['Name'] or '')]
    c=[]
    for f_ in f:
        p_=points(f_['geometry']['x'],f_['geometry']['y'])
        c+=[(geo[k].distance(p_),int(k)) for k in tr_.query(p_,predicate='dwithin',distance=30) if k in U[i]]
    assert c,n_
    k=min(c)[1];V[i]=V[i]-up(k,force=True);stop[k]=True;adm.setdefault(i,(Al.index(f[0]),int(k),n_,0));print('oswego cut',n_,round(min(c)[0]),'left',round(L[list(V[i])].sum(),1))
pickle.dump(dict(x=x,bs=bs,U=U,V=V,ds=ds,stop=stop,adm=adm,add5=add5,same=same,drop=drop),open('data/work/st3.pkl','wb'))
# lakes
sh,isl,lake=great_lakes();e0=xy[off[:-1]];e1=xy[off[1:]-1]
lake&=~stop
# upstream length per segment
arb=L.copy();indeg=np.zeros(N,int)
for a in idx:
    indeg[a]=0 if div[a]==2 else pT[F[a]+1]-pT[F[a]]
q=[i for i in idx if indeg[i]==0]
while q:
    a=q.pop()
    for y in dl(a):
        if div[y]==2:continue
        arb[y]+=arb[a];indeg[y]-=1
        if indeg[y]==0:q.append(y)
# connecting channels: downstream of a lake segment
ch=lake.copy();st=list(np.where(lake)[0])
while st:
    for y in dl(st.pop()):
        if not ch[y]: ch[y]=True;st.append(y)
ch=lake|(ch&(arb>1e5));conn=ch&~lake;print('channel segs',conn.sum(),L[conn].sum())
open_=ch.copy()
W_=unary_union([P.simplify(50) for P in sh]).buffer(1500);prepare(W_)
term=valid&(pF[T+1]-pF[T]==0)&contains_xy(W_,e1[:,0],e1[:,1])&~stop
print('river-mouth seeds',(term&~ch).sum(),arb[term&~ch].sum());open_|=term
st=list(np.where(open_)[0])
while st:
    q=st.pop()
    if div[q]==2 and not ch[q]:continue
    for y in ul(q):
        if not open_[y] and not stop[y]: open_[y]=True;st.append(y)
cls=np.full(N,3,np.uint8);own=np.full(N,65535,np.uint16)
for i in sorted(U,key=lambda k:-len(U[k])):
    q=np.fromiter(U[i],int);own[q]=i;cls[q]=2
for i in V:
    q=np.fromiter(V[i],int);cls[q]=1;own[q]=i
o=open_&(cls==3);cls[o]=0;cls[conn]=4
clash=open_&((cls==1)|(cls==2));print('clash km',L[clash].sum())
dr=np.load('data/work/dr.npy');tp_=np.load('data/work/tp.npy');nz=pickle.load(open('data/work/names.pkl','rb'));og=[t for t in set(tp_[tp_>=0].tolist()) if nz[t]=='Ogoki River' and arb[t]>5000];assert len(og)==1
ogk=(tp_==og[0])&valid;dr=dr|ogk
print('Ogoki km',round(L[ogk].sum()),'classes',np.unique(cls[ogk],return_counts=True))
cls[ogk&(cls==3)]=2
nd=~dr&valid&~lake&(cls!=1)&(cls!=2);print('dropped, never reach a Great Lake km',round(L[nd].sum()),nd.sum());cls[nd]=9;cls[(cls==3)&valid]=0;cls[lake]=9;cls[(~valid)&(cls==3)]=9
km={c:round(L[cls==c].sum()) for c in range(5)};print('KM by class',km)
bk=np.digitize(arb,[1.5,4,12,40,150,600,3000])
# chains
key=cls.astype(int)*10**7+own.astype(int)*10+bk
done=np.zeros(N,bool);chains=[]
def nxt(a):
    d=[y for y in dl(a) if key[y]==key[a]]
    return d[0] if len(d)==1 and sum(key[z]==key[a] for z in ul(d[0]))==1 else None
def prv(a):
    d=[y for y in ul(a) if key[y]==key[a]]
    return d[0] if len(d)==1 and nxt(d[0])==a else None
keep=(cls<5)
for a in np.where(keep&valid)[0]:
    if done[a]:continue
    h=a;s={a}
    while (p:=prv(h)) is not None and p not in s and not done[p]: h=p;s.add(p)
    c=[h];done[h]=1
    while (n:=nxt(c[-1])) is not None and not done[n]: c.append(n);done[n]=1
    chains.append(c)
print('segs',keep.sum(),'chains',len(chains))
tm=Transformer.from_crs(5070,3857,always_xy=True)
mx,my=tm.transform(xy[:,0],xy[:,1]);M=np.c_[mx,my]
X0,Y1=M.min(0)[0]-2e4,M.max(0)[1]+2e4;Un=10.
parts=[];gi=[]
for k,c in enumerate(chains):
    for j,a in enumerate(c):
        p=M[off[a]+(1 if j else 0):off[a+1]];parts.append(p);gi.append(np.full(len(p),k))
P=np.concatenate(parts);gi=np.concatenate(gi)
g=simplify(linestrings(P,indices=gi),28.,preserve_topology=False)
nc=get_num_coordinates(g);C=np.round((get_coordinates(g)-[X0,0])/Un*[1,1]).astype(np.int64);C[:,1]=np.round((Y1-get_coordinates(g)[:,1])/Un)
co=np.r_[0,np.cumsum(nc)]
hd=np.array([c[0] for c in chains]);cb=bk[hd];m=C[co[:-1]]
G=12000
ti=(m[:,1]//G)*64+m[:,0]//G
od=np.lexsort((m[:,0]//600,m[:,1]//600,ti,-cb))
sel=np.concatenate([np.arange(co[i],co[i+1]) for i in od]);C2=C[sel];n2=nc[od]
print('verts',len(C2))
D=np.diff(np.vstack([[0,0],C2]),axis=0);zz=((D<<1)^(D>>63)).astype(np.uint64)
def vi(a):
    a=a.astype(np.uint64);o=np.zeros((len(a),4),np.uint8);l=np.ones(len(a),int);v=a.copy()
    for k in range(4):
        o[:,k]=(v&np.uint64(127)).astype(np.uint8);v=v>>np.uint64(7);mo=v>0
        if k<3:o[mo,k]|=128;l[mo]=np.maximum(l[mo],k+2)
    assert (v==0).all()
    return o[np.arange(4)[None,:]<l[:,None]].tobytes()
S=[vi(n2),bytes((cls[hd][od]|(cb[od]<<4)).astype(np.uint8)),own[hd][od].astype('<u2').tobytes(),vi(zz[:,0]),vi(zz[:,1])]
raw=b''.join(S);z=zlib.compress(raw,9);print('raw',len(raw),'z',len(z))
# ranges
rg=[];vs=np.r_[0,np.cumsum(n2)];k2=np.c_[cb[od],ti[od]];br=np.r_[0,np.where((np.diff(k2,axis=0)!=0).any(1))[0]+1,len(od)]
for a,b in zip(br[:-1],br[1:]):
    w=C2[vs[a]:vs[b]];rg.append([int(k2[a,0]),int(vs[a]),int(vs[b]),*map(int,w.min(0)),*map(int,w.max(0))])
# base
def ring(r,tol,mina=0):
    r=np.array(r);q=np.c_[tm.transform(r[:,0],r[:,1])];p=Polygon(q).simplify(tol)
    if p.is_empty or p.area<mina:return None
    c=np.c_[(np.array(p.exterior.coords)[:,0]-X0)/Un,(Y1-np.array(p.exterior.coords)[:,1])/Un].round().astype(int)
    d=np.vstack([c[:1],np.diff(c,axis=0)]);return d.ravel().tolist()
lk=[ring(g.exterior.coords,130) for p in sh for g in (p.geoms if hasattr(p,'geoms') else [p]) if g.area>1e6]
il=[r for q in (isl.geoms if hasattr(isl,'geoms') else [isl]) if (r:=ring(q.exterior.coords,130,4e5))]
bn=[r for q in json.load(open('data/layers/basin.json'))[0]['geometry']['rings'] if (r:=ring(q,400,2e8))]
stt=[r for f in json.load(open('data/layers/states.json')) for q in f['geometry']['rings'] if (r:=ring(q,400,2e8))]
print([sum(map(len,v)) for v in(lk,il,bn,stt)])
t84=Transformer.from_crs(4326,3857,always_xy=True)
def nm(s):
    if pd.isna(s):return ''
    s=re.sub(r'\s+',' ',str(s)).strip()
    if s.isupper():
        s=re.sub(r"[A-Za-z']+",lambda m:m[0].capitalize(),s);s=re.sub(r'\bSec\b','sec',s)
    s=re.sub(r'\bR\.$','River',s);return s.replace('Statoin','Station').replace("Trib ","Trib ").replace('  ',' ')
f=lambda v,d=1:None if pd.isna(v) else round(float(v),d)
par={i:[j for j in U if j!=i and bs[j] in U[i]] for i in U}
B=[];
for i in x.index:
    if i in drop:continue
    a,b=t84.transform(x.X[i],x.Y[i]);sp=x.SYSTEM_POSITIVE[i]
    B.append(dict(i=int(i),n=nm(x.BarrierName[i]),r=nm(x.MAINSTREAM[i]),s=x['Prov/State'][i],x=round((a-X0)/Un,1),y=round((Y1-b)/Un,1),
      nx=f(x[NX][i]),t=f(x[T_][i]),c=f(x.AnnualCost2SecondORder[i],0),p=None if pd.isna(sp) else (1 if str(sp).lower()=='yes' else 0),
      tn=f(L[list(V[i])].sum()) if i in V else None,**({'a':(nm(adm[i][2]) if adm[i][2] and str(adm[i][2]).strip().lower() not in('','unknown','none') else '')} if i in adm else {}),**({'h':add5[i][0]} if i in add5 else {}),tt=f(L[list(U[i])].sum()) if i in U else None,k=par.get(i,[])))
Bd=pd.DataFrame(B);print(len(B),Bd[['nx','t','c','tn','tt']].sum(),Bd.isna().sum().to_dict())
print('match total 5%',((Bd.tt-Bd.t).abs()<.05*Bd.t).sum(),'next within20',((Bd.tn-Bd.nx).abs()<.2*Bd.nx).sum(),'of',(Bd.tn.notna()&Bd.nx.notna()).sum())
meta=dict(X0=X0,Y1=Y1,U=Un,len=[len(s) for s in S],nch=len(od),nv=len(C2),raw=len(raw),rg=rg,km=km,B=B,lk=lk,il=il,bn=bn,st=stt,gen=[int(M[:,0].max()-X0)//10,int(Y1-M[:,1].min())//10])
json.dump(meta,open('data/processed/meta.json','w'),separators=(',',':'));open('data/processed/data.b64','w').write(base64.b64encode(z).decode())
print('meta',len(json.dumps(meta)))
