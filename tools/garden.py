"""Scale the GIS kits into boundary planting and windowsill pots."""
from shop import *
from dataclasses import replace
from thrum_pipeline.asset.fabrication.kit import kit_part

@memo(None)
def nursery(kind,variant,level):
    a=kit_part(KITS/'temperate'/kind,variant,level,coverage=.318)
    trunk=Assembly(kind)
    pts=[]
    for m,(v,n,t,f) in a.batches():
        if m.mask is not None:
            # Bounce from the green underneath and sunlight through the leaf.
            # Retain the kit's cut-out and full two-sided shading.
            m=replace(m,glow=(.073,.107,.026),emission=m.diffuse)
        trunk.mesh(m,v,n,t,f)
        pts.append(v)
    points=np.vstack(pts)
    return trunk,np.ptp(points[:,1]),np.max(np.linalg.norm(points[:,[0,2]],axis=1))

def border(a,p,kind,h,width,angle,seed,level=2):
    plant,height,radius=nursery(kind,seed%2+1,level)
    b=np.diag([width/radius,h/height,width/radius])@rot_y(angle)
    a.join(plant,np.asarray(p),b)
