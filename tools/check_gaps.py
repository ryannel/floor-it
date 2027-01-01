"""Find source feature of a clearance failure before rebuilding."""
from inspect_toys import *
from collections import defaultdict

def detail(k):
    _,part=rigged(k)
    d=DESIGNS[k]
    ty,tf,_=geom(wheel(k))
    p,f,keys=geom(part)
    boxes=[]
    source=getattr(shop,NAMES[k])()
    indices=[]
    for mat,(pos,n,t,faces) in part.batches():
        if mat in source.parts:
            for v,nn,uv,ff in source.parts[mat]:
                a,b,c=v[ff[:,0]],v[ff[:,1]],v[ff[:,2]]
                valid=np.sum(np.cross(b-a,c-a)**2,axis=1)>1.e-18
                indices.extend([len(boxes)]*int(valid.sum()))
                boxes.append((mat.name,v.min(axis=0),v.max(axis=0)))
            if k==4 and mat in popup().parts:
                for v,nn,uv,ff in popup().parts[mat]:
                    a,b,c=v[ff[:,0]],v[ff[:,1]],v[ff[:,2]]
                    indices.extend([len(boxes)]*int((np.sum(np.cross(b-a,c-a)**2,axis=1)>1.e-18).sum()))
                    boxes.append((mat.name,v.min(axis=0)+PIVOT,v.max(axis=0)+PIVOT))
        elif k==4 and mat in popup().parts:
            indices.extend([len(boxes)]*triangle_count_for(popup(),mat))
            boxes.append((mat.name+' bucket',pos.min(axis=0),pos.max(axis=0)))
        sample=steering(DRIVER[k][-1])
        if mat in sample.parts:
            indices.extend([len(boxes)]*triangle_count_for(sample,mat))
            boxes.append((mat.name+' steering',pos.min(axis=0),pos.max(axis=0)))

    assert len(indices)==len(f),(len(indices),len(f))
    tree=Clearance(p,f).tree
    hits=defaultdict(set)
    for j in [1,3]:
        for travel,rack in product([-d.drop,.0,d.up],[-1.,0.,1.] if j<2 else [0.]):
            turn=np.tan(rack*d.steer)
            angle=np.arctan2(turn,1+d.x*turn/(d.b-d.f))
            cur=ty@rot_y(angle)+d.hub(j)+Y*travel
            moving=Clearance(cur,tf).tree
            for i,_ in tree.overlap(moving):
                hits[indices[i]].add(['F','R'][j//2]+('L' if rack>0 else 'R' if rack<0 else '|')+('v' if travel<0 else '^' if travel>0 else '-'))
    print(TITLES[k],flush=True)
    for id in hits:
        m,lo,hi=boxes[id]
        print(id,m,lo.round(2),hi.round(2),' '.join(sorted(hits[id])),flush=True)
def triangle_count_for(part,mat):
    return sum(len(f[-1]) for m,f in part.batches() if m==mat)
if __name__=='__main__':
    for i in sys.argv[1:]:detail(int(i))
