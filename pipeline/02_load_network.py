"""Step 2: combine the downloaded stream batches into one compact network file."""
import project  # sets the working directory to the project root
import json,glob,numpy as np,pickle
xy=[];off=[0];ida=[];L=[];ft=[];fd=[];inn=[];name=[];oid=[];mp=0;n=0
for f in sorted(glob.glob('data/raw/*.json'),key=lambda s:int(s.split('/')[-1][:-5])):
    for q in json.load(open(f))['features']:
        g=q.get('geometry')
        if not g or not g['paths']: continue
        P=g['paths']; a=q['attributes']
        if len(P)>1: mp+=1
        c=[p for s in P for p in s]
        xy.append(np.array([p[:2] for p in c],dtype=np.float64)); n+=len(c); off.append(n)
        ida.append(int(a['NHDPlusID'] or 0));L.append(a['LengthKM'] or 0);ft.append(a['FType']);fd.append(a['FlowDir']);inn.append(a['InNetwork']);name.append(a['GNIS_Name']);oid.append(a['OBJECTID'])
np.savez('data/work/net.npz',xy=np.concatenate(xy),off=np.array(off),id=np.array(ida),L=np.array(L),ft=np.array(ft),fd=np.array([x if x is not None else -9 for x in fd]),inn=np.array([x if x is not None else -9 for x in inn]),oid=np.array(oid))
pickle.dump(name,open('data/work/names.pkl','wb'))
print(len(L),n,'multipart',mp,'km',sum(L),'dup ids',len(ida)-len(set(ida)))
for v in (ft,fd,inn):print(np.unique([x if x is not None else -9 for x in v],return_counts=True))
