"""An empty moving carton, opened out behind the child's space pictures."""

from dataclasses import replace
from house import HOME, Finish, Image, relief, memo, np, X, Y, Z, tape
from box_ramp import cut_edge, PAPER, DARK
from scipy.ndimage import gaussian_filter


@memo(None)
def carton():
    file = HOME / "art/bedroom/carton.png"
    with Image.open(file) as im:
        value = np.asarray(im.convert("RGB"), np.float32).mean(axis=-1)
    # The fibres leave bumps in the liner while the wax stays slightly shiny.
    grain = np.tanh((value - gaussian_filter(value, 1.53)) * 0.075)
    rough = np.clip(0.959 - 0.044 * grain - 0.164 * (value < 113), 0.0, 1.0)
    return Finish(
        "Moving box", roughness=0.932, diffuse=file.read_bytes(),
        normal=relief(grain, 0.41),
        orm=np.stack([np.ones_like(rough),rough,0.0*rough],axis=-1)*255.0,
    )


MASK=replace(PAPER, name="Gummed paper", rgb=(220,221,222), roughness=0.582)
BLUE=replace(tape,name="Hinges",rgb=(209,222,239),roughness=0.669)


def joint(a, p, right, outside, seed):
    # The two pieces of tape are torn by hand, stuck down across the split.
    rng=np.random.default_rng(seed)
    for i,level in enumerate([4.315, 16.413]):
        level += rng.uniform(-0.88,0.88)
        angle=rng.uniform(-0.257,0.249)
        half=rng.uniform(1.75,2.38)
        u,v=np.meshgrid(np.linspace(-1.,1.,69),np.linspace(-1.,1.,16))
        x=(half*u + (rng.uniform(-.041,.081,u.shape)*np.sign(u))*(np.abs(u)>.99))
        y=0.85*v + (x*angle+level)
        end=np.maximum(0,(u-.82)/.18)**2
        thick=.047 - .035*np.cos(np.minimum(1,np.abs(x)*2.784)*np.pi*.5)**4
        thick+= (.132 if i else .068)*end*(1+v)*.5
        thick+= .009*np.sin(11*y-0.7*x)*np.sin(x*3.48)
        pts=p+x[...,None]*right+y[...,None]*Y+thick[...,None]*outside
        a.grid(BLUE if i==seed%3 else MASK,pts,np.stack([u*.28,v*.12],-1))


def screen(a, start, right, widths, prints, drawings, seed):
    # Start on the ground, at left as seen from outside the den. A shallow
    # bow between each pair of scores suggests why the card stands on its own.
    outward=np.cross(right,Y)
    p=np.asarray(start)
    rng=np.random.default_rng(seed)
    for j,(width,slot,picture) in enumerate(zip(widths,prints,drawings,strict=True)):
        arc=rng.uniform(.076,.263)
        h=rng.uniform(20.37,20.981)
        def panel(u,v,d):
            s=.5-.5*np.cos(2.*np.pi*u)
            height=v*(h+0.086*np.sin(13*u+.782))
            depth=arc*s*(.42+.58*v)+d
            return p+(width*u)[...,None]*right+height[...,None]*Y+depth[...,None]*outward

        u,v=np.meshgrid(np.linspace(.0014,.9986,41),np.linspace(0,1,16))
        skin=panel(u,v,.192)
        uv=np.stack([(slot%2+.012+.976*u)*.5,(slot//2+.012+.976*(1-v))*.5],-1)
        a.grid(carton(),skin,uv)
        a.grid(PAPER,panel(u,v,-.189),np.stack([u,v],-1),flip=True)
        a.grid(DARK,panel(u,v,.016))
        a.grid(DARK,panel(u,v,-.017),flip=True)
        # Glued pictures face the drivers inside. Curl a paper corner up.
        edge = rng.uniform(.063,.244)
        lift = edge*(np.maximum(0,u*1.42+v-2.22)/.2)**2
        vv=v*.976+.011 if width>20 else (v-.5)*.84+.5
        drawing=panel(u*.987+.006,vv,-.229-lift)
        a.grid(picture,drawing,np.stack([1-u,1-v],-1),flip=True)
        for side in (-1,1):
            idx=0 if side==-1 else -1
            base=skin[:,idx]-outward*.192
            bend=base-side*.031*right
            a.grid(DARK,np.stack([bend-.183*outward,bend+.183*outward]))
            if (j==0 and idx==0) or (j==len(widths)-1 and idx==-1):
                cut_edge(a,base,np.broadcast_to(outward,base.shape),.384,-side*right)
        top=skin[-1]-.192*outward
        cut_edge(a,top,np.broadcast_to(outward,top.shape),.384)
        if j: joint(a,p+.192*outward,right,outward,seed+j)
        p=p+width*right


def box_fort(a, school):
    # Different sides of the very same box. The rocket is visible from
    # the corner by the bear, the label and little heart on the way home.
    screen(a,(126.51,0,-37.24),-X,[20.43]*4,[0,1,0,0],[school(i) for i in [1,0,1,0]],152)
    screen(a,(45.0,0,-37.04),Z,[20.16,20.16],[3,2],[school(0),school(1)],215)
    screen(a,(73.,0,-5.62),X,[18.]*3,[1,0,0],[school(0),school(1),school(0)],225)
