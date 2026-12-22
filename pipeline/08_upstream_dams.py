"""Step 8: list every dam above each lowermost barrier, with distances and stream lengths."""
import project  # sets the working directory to the project root
import re,base64
from network import *
import heapq
Q=pickle.load(open('data/work/st3.pkl','rb'));x,bs,U,V,ds,stop=[Q[k] for k in('x','bs','U','V','ds','stop')]
M={b['i']:b for b in json.load(open('data/processed/meta.json'))['B']}
tl=Transformer.from_crs(5070,4326,always_xy=True);f584=Transformer.from_crs(4326,5070,always_xy=True)
D=json.load(open('data/layers/dams.json'));A=[f for f in json.load(open('data/layers/all.json')) if 'geometry' in f]
S=[]
OFFENSIVE=re.compile(base64.b64decode('bmlnZ2VyfHNxdWF3').decode(),re.I)  # slurs found in a few source names
def cl(s):
    s=re.sub(r'\s+',' ',str(s or '')).strip()
    if OFFENSIVE.search(s):return '(offensive name in source, omitted)'
    if s.isupper():s=re.sub(r"[A-Za-z']+",lambda m:m[0].capitalize(),s)
    return s
pt=lambda f:points(f['geometry']['x'],f['geometry']['y'])
fr=lambda k,p:geo[k].project(p)/max(geo[k].length,1e-9)
for j,f in enumerate(D):
    if ds[j]<0:continue
    a=f['attributes'];p=pt(f);k=int(ds[j])
    S.append(dict(n=cl(a['Name']) or 'Unnamed',r=cl(a['River_stream']),st=a['State_Prov'],yr=a['Year_built'],pu=cl(a['Purpose']),seg=k,fr=fr(k,p),p=p,src='Sea Lamprey Upstream Barriers',note=cl(' / '.join(str(v) for v in(a['Notes'],a['Notes_ARC']) if v)),did=a['Dam_ID']))
up_t=STRtree([s['p'] for s in S]);n0=len(S)
tr_=STRtree(geo)
norm=lambda s:re.sub(r'[^a-z]','',s.lower().replace('dam',''))
adm=Q['adm'];use={v[0]:(i,v[1]) for i,v in adm.items()}
for ai,f in enumerate(A):
    if ai in use:
        a=f['attributes'];p=pt(f);k=use[ai][1]
        S.append(dict(n=cl(a['Name']) if str(a['Name'] or '').strip() else 'Unnamed',r=cl(a['River']),st=a['State'],yr=a['YearComplete'],pu=cl(a['Purposes']),seg=k,fr=fr(k,p),p=p,src='Great Lakes All Dams Public',note='Used as the next barrier: its location matches the spreadsheet length. '+str(round(geo[k].distance(p)))+' m from the mapped stream',did=None,adm=use[ai][0]));continue
    p=pt(f);nb=up_t.query(p,predicate='dwithin',distance=1000);a=f['attributes'];nme=cl(a['Name'])
    if any(p.distance(S[m]['p'])<100 or norm(S[m]['n'])==norm(nme) for m in nb):continue
    c=tr_.query(p,predicate='dwithin',distance=30)
    if not len(c):continue
    k=int(min(c,key=lambda k:geo[k].distance(p)))
    S.append(dict(n=nme or 'Unnamed',r=cl(a['River']),st=a['State'],yr=a['YearComplete'],pu=cl(a['Purposes']),seg=k,fr=fr(k,p),p=p,src='Great Lakes All Dams Public',note='',did=None))
adm=dict(adm)
for i,(n_,k,la_,lo_) in Q['add5'].items():
    p=points(*f584.transform(lo_,la_));adm[i]=(None,k)
    S.append(dict(n=n_,r=M[i]['r'],st='Michigan',yr=None,pu='Hydroelectric',seg=int(k),fr=fr(k,p),p=p,src='Added by hand (in neither layer)',note='Used as the next barrier. Placed at published coordinates',did=None,adm=i))
for i in x.index:
    if bs[i]>=0 and i in M:
        p=points(*f584.transform(x.X[i],x.Y[i]));k=int(bs[i])
        S.append(dict(n=M[i]['n'],r=M[i]['r'],st=x['Prov/State'][i],yr=None,pu='',seg=k,fr=fr(k,p),p=p,src='Lowermost barriers list',note='Also on the lowermost barriers list',did=None,low=i))
# drop inventory points that duplicate a lowermost barrier (within 150 m, same segment)
lowp=[(s['p'],s['seg']) for s in S if 'low' in s];lt=STRtree([a for a,_ in lowp])
S=[s for s in S if 'low' in s or 'adm' in s or not len(lt.query(s['p'],predicate='dwithin',distance=150))]
from collections import defaultdict,Counter
by=defaultdict(list)
for k,s in enumerate(S):by[s['seg']].append(k)
print(Counter(s['src'] for s in S))
stop0=np.zeros(N,bool);stop0[ds[ds>=0]]=1;stop0[bs[bs>=0]]=1
cache={}
def blk(k):
    if k in cache:return cache[k]
    s=S[k];q=s['seg'];below=L[q]*(1-s['fr'])
    a=L[list(up(q))].sum()-below;b=L[list(up(q,stop))].sum()-below
    cache[k]=(max(a,0),max(b,0));return cache[k]
def dist(i):
    s=int(bs[i]);d={s:0.};h=[(0.,s)];Us=U[i]
    while h:
        a,q=heapq.heappop(h)
        if a>d[q]:continue
        for y in ul(q):
            if y in Us:
                nd=a+(L[q] if q!=s else L[q]*lowfr[i])
                if nd<d.get(y,1e18):d[y]=nd;heapq.heappush(h,(nd,y))
    return d
lowfr={s['low']:s['fr'] for s in S if 'low' in s}
nxt={};upl=[];inv={}
for i in M:
    if i not in U:continue
    fo=len(U[i])>len(up(bs[i]));inv[i]=L[list(up(bs[i],stop0,fo))].sum()
    d=dist(i);v=V[i]
    segs=[q for q in U[i] if q in by]
    front={q for q in U[i] if q not in v and stop[q] and any(z in v for z in dl(q))}
    me=[s for s in S if s.get('low')==i][0]
    rows=[]
    for q in segs:
        for k in by[q]:
            s=S[k]
            if s.get('low')==i:continue
            if q==bs[i]:
                if s.get('adm')!=i and (s['fr']>=me['fr'] or s['p'].distance(me['p'])<300):continue
                dd=max(0,L[q]*(me['fr']-s['fr']))
            else:dd=d[q]+L[q]*(1-s['fr'])
            a,b=blk(k);rows.append((k,dd,a,b,q in front or s.get('adm')==i or (i in Q['same'] and q==bs[i])))
    rows.sort(key=lambda r:r[1]);upl+=[(i,*r) for r in rows]
    fr_=[r for r in rows if r[4]]
    # one structure per frontier segment: the nearest
    seen=set();f2=[]
    for r in fr_:
        if S[r[0]]['seg'] in seen:continue
        seen.add(S[r[0]]['seg']);f2.append(r)
    nxt[i]=(f2,len(front)+(1 if (i in adm and adm[i][1] in v) or i in Q['same'] else 0),len(rows))
for s in S:
    lo,la=tl.transform(s['p'].x,s['p'].y);s['lat'],s['lon']=round(la,5),round(lo,5);del s['p']
pickle.dump((x,M,S,nxt,upl,inv,[i for i in M if i not in U],{i:('hand' if v[0] is None else 'all') for i,v in adm.items()}),open('data/work/sd.pkl','wb'))
print('upstream rows',len(upl),'front w/o structure',sum(n[1]>len(n[0]) for n in nxt.values()),'none',sum(n[1]==0 for n in nxt.values()))
