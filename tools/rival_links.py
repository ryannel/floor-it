"""Static's aluminium towers, paired A-arms and oil dampers in the local rig."""
from thrum_pipeline.asset.fabrication.parallel_arm import ParallelLinks
from rival_press import *

# Neutral projected pin centres. Z stagger keeps the springs completely clear of the upper arm.
INNER=.133
HALF=.078
FRACTION=.69
FOOT=(-.228,.216)
ANCHOR=((.342,.803,-.921),(.318,1.22,1.168))
SLEEVE=.663
COLOUR=sw("Tennis yellow",0xDEEE0F,.287,.138)
ALLOY=sw("Hard anodised",0x3D3945,.322,.721)


def layout(d,j):
    side=1 if j%2 else -1
    x,y,z=ANCHOR[j//2]
    return ParallelLinks(tuple(d.hub(j)),d.pin,INNER,HALF,FRACTION,FOOT[j//2],(x*side,y,z))


def rc_tyre(d):
    """Round rolling envelope with staggered knobs and a dished button rim."""
    part=Assembly("Pin tyre")
    rubber=tyre_paint(True)
    r,h=d.r,d.h
    def sweep(material,profile,n=20):
        turn(part,material,[0.,0.,0.],[(h*x,r*y) for x,y in profile],X,n)
    sweep(rubber, [(-.921,.553),(-.981,.788),(-.895,.859),(-.667,.895),
              (-.353,.918),(.38,.918),(.722,.891),(.94,.849),(1.,.748),(.979,.509)])
    for i in range(16):
        for flank in (-1,0,1):
            t=tau*(i+.219*(flank==0))/16
            rot=rot_x(t)
            width=.293*h
            slope=-flank*.131
            size=np.diag([1.,.062*r/.031,r*sin(pi/16)*.752/(.062*.898)])
            frame=size@rot_z(slope)@rot
            high=(.057*r+width*.873*abs(sin(slope)))
            sag=r*sqrt(1.-(sin(pi/16)*.752)**2)
            centre=[.641*h*flank,(sag-high-(.017*r if flank else .005*r)),.0]
            tread_block(part,rubber,np.array(centre)@rot,frame,width)
    sweep(ink,[(.998,.57),(1.016,.516),(.961,.468)])
    sweep(COLOUR,[(.923,.519),(1.036,.501),(1.052,.459),(.97,.432),
         (.739,.405),(.686,.31),(.712,.169),(.806,.148),(.936,.114),(.936,0.)])
    stud(part,COLOUR,[h*.955,0.,0.],X,r*.071,.025,6)
    stud(part,iron,[h*.925,r*.456,0.],X,r*.021,.021,5)
    # The upright does not yaw. Flare the recess behind the bearing so
    # steering can take up the full travel at either end of the spring.
    b=.041
    turn(part,ALLOY,[0.]*3,[(b,0.),(.719*b,.72*b),(.0,b),
         (-.323*h,.074),(-.671*h,.173),(-.921*h,.554*r)],X,15)
    return part


def upright(d):
    a=Assembly("Steering upright")
    # The spindle ends at the centre of the hub. Its socket is cut into the rim.
    a.bar(ALLOY,[-d.pin,0,0],[0.,0.,0.],.025,8,False)
    a.bar(iron,[-d.pin,-HALF,0],[-d.pin,HALF,0],.033,7,False)
    for sign in (-1,1):
        p=-X*d.pin+Y*HALF*sign
        stud(a,ALLOY,p-.045*Z,Z,.04,.09,7)
        stud(a,chrome,p-.056*Z,Z,.023,.112,6)
    return a


def link(d,upper):
    a=Assembly("Upper wishbone" if upper else "Lower wishbone")
    span=d.x-d.pin-INNER
    y=0.
    # This link is rigid. Two trunnions share the inboard shaft.
    for sign in (-1,1):
        inner=np.array([0.,y,sign*.096])
        elbow=np.array([span*.69,y,sign*(.056 if upper else .109)])
        a.bar(ALLOY,inner,elbow,.02 if upper else .029,6,False)
        a.bar(ALLOY,elbow,[span,0.,sign*.03],.021 if upper else .03,6,False)
        stud(a,iron,inner-.026*Z,Z,.031,.052,6)
        if not upper:
            # Both ends use the same mould, with one eye in service.
            a.bar(iron,elbow-sign*.018*Z,elbow+sign*.137*Z,.026,7,False)
    a.bar(ALLOY,[span*FRACTION,0.,-.055],[span*FRACTION,0.,.055],.016,6,False)
    if not upper:
        a.bar(gun,[span*.225,0.,-.103],[span*.225,0.,.103],.014,6,False)
    return a


def shock():
    """Only the live helix changes pitch. The sleeve and piston slide over each other."""
    coil=Assembly("Big bore spring")
    t=np.linspace(0.,1.,56)
    p=.505*np.c_[.155*np.cos(t*tau*5.35),.087+.826*t,.155*np.sin(t*tau*5.35)]
    spring=Assembly("Winding")
    tube(spring,COLOUR,p,.0193,5)
    coil.join(spring,basis=np.diag([1.,1./.505,1.]))
    # Retaining cups are part of the spring, and slide over the inner tube.
    # This keeps the end turn seated through the entire bump and droop stroke.
    for height,axis,slot in ((0.,Y,.038),(1.,-Y,.054)):
        turn(coil,gun,height*Y,[(.023,slot),(.05,.094),(.083,.094),(.085,slot)],axis,10)
    return coil


def slider(upper):
    a=Assembly("Shock barrel" if upper else "Piston rod")
    # Authored at unit length. The scale is fixed for the axle, even on landing.
    if upper:
        turn(a,ALLOY,[0.,0.,0.],[(.0,.044),(.09,.048),(.128,.047),
            (.909,.048),(.919,.052),(1.,.051),(1.,.027)],-Y,11)
        turn(a,COLOUR,[0.,0.,0.],[(.13,.052),(.168,.052)],-Y,10)
    else:
        turn(a,chrome,[0.,0.,0.],[(0.,.033),(.082,.032),(.1,.022),(.997,.022)],Y,9)
    turn(a,gun,[0.,0.,0.],[(-.052,0.),(-.041,.033),(.009,.034)],-Y if upper else Y,8)
    return a


def parts(d):
    return {"upper":link(d,True),"sleeve":slider(True),"rod":slider(False)}


def mechanism(d,j,delta):
    """Body-space poses used for sweeps and the workshop turnarounds."""
    l=layout(d,j)
    p=l.eye(delta)
    v=np.asarray(l.tower)-p
    length=np.linalg.norm(v)
    e=unit(v)
    q=unit(np.cross(X,e))
    b=np.array([np.cross(e,q),e,q])
    mirror=rot_y(0. if l.side>0 else pi)
    arm=mirror@rot_z(l.angle(delta)*l.side)
    rigid=np.diag([1.,l.rest_length*SLEEVE,1.])@b
    return {
        "hub":(np.asarray(l.centre)+delta,mirror),
        "arm":(l.anchor(),arm),"upper":(l.anchor(True),arm),
        "coil":(p,np.diag([1.,length,1.])@b),
        "sleeve":(np.asarray(l.tower),rigid),"rod":(p,rigid),
    }


def mounts(a,d):
    for j in range(4):
        l=layout(d,j)
        for upper in (False,True):
            pin=l.anchor(upper)
            stud(a,gunlight,pin-Z*.141,Z,.017,.282,7)
        # Clamp bosses and hinge bracket connect the two shafts to the spine.
        block(a,ALLOY,[l.side*INNER,l.centre[1],l.centre[2]],(.066,.205,.113),.031)
        p=np.asarray(l.tower)
        axis=-Z if j<2 else Z
        stud(a,chrome,p-axis*.158,axis,.022,.283,7)
        stud(a,COLOUR,p+axis*.107,axis,.036,.018,6)
