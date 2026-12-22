"""Great Lakes outlines, islands, and which stream segments lie in or along a lake."""
from network import *
def great_lakes():
    tl0=Transformer.from_crs(5070,4326,always_xy=True)
    sh=[];holes=[]
    for f in json.load(open('data/layers/shore.json')):
        rs=sorted([Polygon(r) for r in f['geometry']['rings'] if len(r)>3],key=lambda p:-p.area)
        P=rs[0].buffer(0);hs=[h.buffer(0) for h in rs[1:]];ins=[h for h in hs if P.contains(h.representative_point())]
        holes+=[h for h in ins if h.area>1.5e5];P=P.difference(unary_union(ins)) if ins else P
        for h in ins:
            if h.area>3e7:print('HOLE',f['attributes']['GNIS_Name'],round(h.area/1e6),'km2',[round(float(v),2) for v in tl0.transform(*h.representative_point().coords[0])])
        sh.append(P)
    lake=np.zeros(N,bool);e0=xy[off[:-1]];e1=xy[off[1:]-1]
    for P in sh:
        Q=P.simplify(20).buffer(100);prepare(Q)
        lake|=contains_xy(Q,mid[:,0],mid[:,1])&contains_xy(Q,e0[:,0],e0[:,1])&contains_xy(Q,e1[:,0],e1[:,1])
    print('lake segs',lake.sum(),L[lake].sum())
    isl=unary_union([Polygon(f['geometry']['rings'][0]).buffer(0) for f in json.load(open('data/layers/isl.json')) if len(f['geometry']['rings'][0])>3])
    print('holes not in island layer km2',[round(h.area/1e6,1) for h in holes if h.intersection(isl).area<.5*h.area and h.area>5e6])
    isl=unary_union([isl]+holes)
    isl2=isl.buffer(-100);prepare(isl2);lake&=~contains_xy(isl2,mid[:,0],mid[:,1])
    return sh,isl,lake
