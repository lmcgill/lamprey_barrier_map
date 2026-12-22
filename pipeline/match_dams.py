# match spreadsheet "to next barrier" lengths to dams in the All Dams layer
import re
from collections import defaultdict
def find(U,bs,stop0,x,NX,T_,L,div,geo,up,A,tree,pts,own_pts):
    at=defaultdict(list)
    for a,b in zip(*tree.query(pts,predicate='dwithin',distance=400)):at[int(b)].append(int(a))
    norm=lambda s:re.sub(r'[^a-z]','',str(s or '').lower().replace('dam',''))
    out={};selfd={}
    for i in U:
        t=x[NX][i]
        if not t==t or t<0:continue
        fo=len(U[i])>len(up(bs[i]));v=up(bs[i],stop0,fo);t0=L[list(v)].sum();tt=L[list(U[i])].sum()
        if t0-t<=max(1,.05*t):continue
        P=own_pts[i];c=[]
        for q in v:
            for a in at.get(q,()):
                off=geo[q].distance(pts[a]);below=L[q]*(1-geo[q].project(pts[a])/max(geo[q].length,1e-9))
                uq=up(q);rA=t0-L[list(uq&v)].sum();rB=tt-L[list(uq)].sum()
                e=min(abs(r-t) for r in(rA,rA+below,rA+L[q],rB,rB+below,rB+L[q]))
                tol=max(.5,(.02 if off<=60 else .01)*t)
                if e<=tol:
                    nmA=A[a]['attributes']['Name'];d=P.distance(pts[a])
                    dg=lambda s:re.findall(r'\d+',str(s or ''))
                    same=d<150 or (d<1500 and dg(nmA)==dg(x.BarrierName[i]) and norm(nmA) and (norm(nmA)==norm(x.BarrierName[i]) or norm(nmA) in norm(x.BarrierName[i])))
                    c.append((same,off>60,round(float(e),2),off,a,int(q),nmA,d))
        if not c:continue
        g=[k for k in c if not k[0]]
        if g:out[i]=min(g,key=lambda k:k[1:4])
        else:selfd[i]=min(c,key=lambda k:k[2])
    return out,selfd
