"""Hand-retopologised casting surfaces, guided by measured depths on the Tripo master."""
from bench import gauge
from rival_press import *
from thrum_pipeline.asset.fabrication.profile import conform
from scipy.interpolate import PchipInterpolator


class Trace:
    def __init__(self,id):
        self.ref=gauge(id)

    def form(self, points, view, reach=.055, **options):
        q=np.array(points,dtype=float)
        x,y,z=np.moveaxis(q,-1,0)
        if view=="side":
            sample=self.ref.widths(y,z)
            slot=np.abs(x)
        elif view=="roof":
            sample=self.ref.heights(x,z)
            slot=y
        elif view in ("nose","tail"):
            sample=getattr(self.ref,view)((y,np.abs(x)))
            slot=z
        else:raise ValueError(view)
        d=conform(slot,sample,reach=reach,**options)
        if view=="side":q[...,0]=np.copysign(d,x)
        elif view=="roof":q[...,1]=d
        else:q[...,2]=d
        return q

    def end(self,grid,side,reach=.048,**opt):
        return self.form(grid,"tail" if side>0 else "nose",reach,**opt)


def cubic(xs,vals,x):
    return PchipInterpolator(xs,vals)(np.clip(x,xs[0],xs[-1]))


def arc_glass(leaf,m,points,normal,margin=.023,rad=.039,thick=.018,trim=ink):
    """Curved frame grid. Four boundaries share the same continuous surface."""
    q=np.array(points)
    w=.5*sum(np.linalg.norm(row[-1]-row[0]) for row in [q[0],q[-1]])
    h=.5*sum(np.linalg.norm(q[-1,j]-q[0,j]) for j in (0,-1))
    normal=unit(normal)
    rows,cols=np.subtract(q.shape[:2],1)
    def sample(inset,d,r):
        uv=squircle(w-2*inset,h-2*inset,r,steps=2)/[w,h]+.5
        us=[]
        for a,b in zip(uv,uv[1:]):
            us.append(a)
            if len(us) % 5 == 3:
                us.extend(np.linspace(a,b,4)[1:-1])
        us.append(uv[-1])
        u,v=(np.array(us)*[cols,rows]).T
        x=np.clip(np.floor(u).astype(int),0,cols-1)
        y=np.clip(np.floor(v).astype(int),0,rows-1)
        dx,dy=(u-x)[:,None],(v-y)[:,None]
        return ((1.-dx)*((1.-dy)*q[y,x]+dy*q[y+1,x])+dx*((1.-dy)*q[y,x+1]+dy*q[y+1,x+1]))+normal*d
    outer=sample(0.,0.,.002)
    edge0=sample(margin,.003,rad+.014)
    shadow=sample(margin+.009,-.003,rad+.009)
    bead=sample(margin+.017,-.011,rad)
    skin(leaf,m,[outer,edge0])
    skin(leaf,trim,[edge0,shadow,bead])
    skin(leaf,leather,[bead,outer-thick*normal])
    skin(leaf,m,[outer-normal*thick,outer])
    fan(leaf,pane,bead,q.mean(axis=(0,1))-.012*normal,normal)
    return bead


def strip_print(target,mat,metal,pts,indices,s,d=.003,reach=(.46,.86)):
    verts=np.asarray(pts)*[-s,1.]
    return Transfer(verts[indices],u=-s*Z,v=Y,depth=reach).apply(
        target,mat,where=lambda m:m==metal,lift=d)


def lamp_flute(a,centre,wall,r,dim=False,n=13):
    """Buffed bezel, silver reflector and a moulded lens with fine vertical fluting."""
    p=np.asarray(centre)
    out=unit(wall)
    h=unit(np.cross(Y,out))
    v=unit(np.cross(out,h))
    turn(a,chrome,p,[(-.95,.678),(-.493,.993),(-.094,1.016),(.081,.954),
                    (.135,.853),(.05,.81),(-.048,.744)],out,n,r)
    turn(a,gunlight,p,[(.039,.829),(.083,.742),(-.25,.25),(-.259,.0)],out,n,r)
    turn(a,clear,p,[(.082,.785),(.163,.714),(.222,.52),(.266,.244),(.277,.0)],out,n,r)
    if not dim:
        for i in (-2,-1,1,2):
            pts=[]
            for j in [-.554,.0,.554]:
                u=i*.192
                depth=.286-.238*(j*j+u*u)
                pts.append(p+r*(depth*out+u*h+j*v))
            tube(a,clear,pts,r*.022,3)
def rolled_end(a,tool,finish,sign,levels,reach=.027,n=9,roundness=.085):
    """Press an end cap. The last station returns into the standing quarter.
    Each section is (height, absolute nose/tail depth, half width, run-back).
    """
    u=np.sin(np.linspace(-pi/2,pi/2,n*2+1))*(-sign)
    depth=roundness*u*u+(1-roundness)*(1.-np.sqrt(np.maximum(0.,1.-u**8)))
    q=np.array([np.c_[w*u,y+0.*u,sign*(z-depth*roll)] for y,z,w,roll in levels])
    if tool is not None:
        mask=np.zeros(q.shape[:2],dtype=bool)
        mask[:,[0,-1]]=True
        q=tool.end(q,sign,reach,lock=mask)
    # Column direction is -sign * X. The rows rise in +Y, so reverse
    # the winding to put the visible surface on the outside of the car.
    skin(a,finish,q,True)
    return q


def join_returns(a, finish, left, right, flip):
    """Keep every bend along both rising edges of a pressed corner."""
    def heights(edge):
        y = edge[:, 1]
        return (y - y[0]) / (y[-1] - y[0])
    u, v = heights(left), heights(right)
    stations = np.union1d(u, v)
    def sample(edge, t):
        return np.stack([np.interp(stations, t, p) for p in edge.T], axis=-1)
    skin(a, finish, [sample(left, u), sample(right, v)], flip)


def die_stripe(a,finish,rail,axis,half=.006,raise_by=.003):
    """A narrow chrome or rubber feature pressed into a moving panel."""
    rail=np.asarray(rail)
    crest=rail+raise_by*unit(axis)
    out=unit(np.cross(unit(axis),np.gradient(rail,axis=0)))*half
    skin(a,finish,[rail-out,crest,rail+out])
