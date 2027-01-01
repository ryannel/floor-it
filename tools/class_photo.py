"""The complete toy collection. One physical scale and one window for every casting."""
from math import pi
import numpy as np
from atelier import Assembly,rounded,rot_y,rot_x,X,Y,Z,sw
import cardstock as card

# Slots are left to right, back to front. Asset IDs match the race programme.
ORDER=[0,12,15,7,11,13,1,6,9,18,8,14,5,17,2,3,4,19,16,10]
assert sorted(ORDER)==list(range(20))
NAMES=['Button','Special Delivery','Red Racer','Grape Stomper','Tangerine','Top Dog',
       'Skipper','Scoops','Orbit','Chomp','Cabbie','Whistle','Five Alarm','Static',
       'Matchstick','Kickflip','Dodgem','Sunset','Splinter','Blue Streak']
COLS=5
ROWS=4
W=4.088
D=4.158
SCALE=1.114
BOX=W*COLS*.5
REACH=D*ROWS*.5
ANGLES=[2.19,2.127,2.187,2.161,2.198,2.112,2.159,2.161,2.203,2.126,2.168,2.136,
        2.163,2.163,2.173,2.154,2.145,2.154,2.147,2.128]

def seat(index):
    i=ORDER.index(index)
    return ((i%COLS-2)*W+.028*np.cos(i*6.8),(i//COLS-1.5)*D-.077+.053*np.sin(4*i),ANGLES[index],SCALE)

def box(a,fine):
    from functools import partial
    edge=partial(card.folded,fine=fine)
    rounded(a,card.box_paper,[.0,-.068,.0],[BOX*2+.055,.136,REACH*2+.071],.054,rep=.389)
    edge(a,(.0,.0,REACH),BOX*2+.024,.795,.0,9,decor=True)
    edge(a,(.0,.0,-REACH),BOX*2+.024,.815,pi,11)
    for s in (-1,1):
        edge(a,(s*BOX,.0,.0),REACH*2,.815,s*pi*.5,14+s)
    for i in range(COLS-1):
        edge(a,((i+1)*W-BOX,0.,.0),REACH*2-.08,.37,pi*.5,42+i,.071)
    for i in range(COLS):
        for j in range(ROWS-1):
            edge(a,((i-2)*W,.0,(j-1)*D),W-.051,.373,.0,91+i*ROWS+j,.071)
    for x,z,d in [(BOX,REACH,.0),(BOX,-REACH,pi*.5),(-BOX,-REACH,pi),(-BOX,REACH,-pi*.5)]:
        card.corner(a,x,z,d)

def extras(a,fn,x,z,yaw,scale,*,lay=True):
    # Bring actual scenery meshes down off their track mounts as loose objects.
    item=Assembly("Bedroom prop")
    fn(item)
    b=(rot_x(-pi*.5) if lay else np.eye(3))@rot_y(yaw)*scale
    verts=np.concatenate([v for _,(v,*_) in item.batches()])@b
    low=verts.min(axis=0)
    centre=.5*(low+verts.max(axis=0))
    a.join(item,[x-centre[0],-.136-low[1],z-centre[2]],b)

def scenery(dense):
    from house import block,star
    import saturday
    floor=Assembly("The bedroom floor")
    card.dressing(floor,props=False)
    rug=Assembly("Tufts")
    card.plush(rug,dense)
    floor.join(rug,[-BOX+card.BOX,0.,-REACH+card.DEPTH])
    card.part(floor,card.crayon,(4.991,.058,REACH+.768),rot_y(1.924))
    for j,(xx,zz,r,col) in enumerate([(3.392,REACH+.83,.706,0x1E4581),(2.347,REACH+.65,.452,0xF3A716),
                                      (-BOX-.924,1.81,.541,0xB92919)]):
        star(floor,(xx,-.109,zz),r,1.03+j*.53,card.cream)
        star(floor,(xx,-.103,zz),r*.718,1.03+j*.53,sw("Crayon",col,.738))
    def tape(a):
        saturday.cassette(a)
        for side in (-1,1):
            a.join(saturday.spool(),[side*5.6,14.03,2.164])
    extras(floor,tape,-BOX-1.602,-2.066,1.228,.134)
    extras(floor,lambda q:saturday.controller(q,saturday.violet),8.09,-REACH-2.017,-.352,.183)
    block(floor,(BOX+1.299,.531,4.728),1.334,-.323,0,'A')
    block(floor,(BOX+1.106,.478,3.015),1.228,.154,2,'B')
    return floor

def gather(st,quick,reference=False):
    import castings
    import rival_garage
    from mechanical import rig
    from bench import NAMES as STARTERS
    st.collection("01   /   Saturday morning")
    st.place(scenery(not quick))
    st.collection("02   /   The toy box")
    tray=Assembly("The big box")
    box(tray,not quick)
    st.place(tray)
    for i,key in enumerate(NAMES):
        x,z,yaw,size=seat(i)
        print("Making",key,flush=True)
        st.collection(f"{i+3:02d}   /   {key}")
        root=st.empty(key,(x,0.,z),yaw,size)
        if reference:
            import bpy
            from pathlib import Path
            from bench import TAGS,LENGTH
            src=Path(__file__).resolve().parents[1]/"target"/"bench"/TAGS[i]/"expanded.glb"
            bpy.ops.import_scene.gltf(filepath=str(src))
            for o in bpy.context.selected_objects:
                if o.type=="MESH":
                    o.parent=root
                    o.rotation_mode="XYZ"
                    o.rotation_euler[2]+=pi*.5
                    o.scale*=LENGTH[i]
            continue
        if i<6:
            rig(st,i,root,getattr(castings,STARTERS[i])())
        else:
            rival_garage.mount(st,i-6,root)
