"""Panel dies for Sunset. Measure the broad shoulders and rolled ends on its own master."""
from tracing import *
from thrum_pipeline.asset.fabrication.profile import bend

warm=worn("Custard","paint",1,0xF5DDAB,.319)
trim=sw("Maple edging",0xEEBF87,.35,.258)
bark=stock("Mahogany","trunk",1,.396,.124,gain=(.534,.517,.482))
seals=sw("Window rubber",0x171516,.54,.08)
r=Trace(17)
A=-.582
B=.054
C=.706

def height(z):
    return cubic([-1.446,-1.337,-1.14,-.83,-.61,-.3,.14,.819,1.255,1.373,1.454],
             [.697,.742,.771,.791,.807,.814,.809,.808,.808,.804,.747],z)

def half(y,z):
    # The wood-sided stamping rolls under quite strongly below the lower rail.
    side=cubic([.194,.229,.261,.306,.386,.455,.543,.615,.69,.746,.788,.818],
               [.564,.591,.619,.648,.669,.675,.679,.678,.67,.654,.634,.604],y)
    return side+cubic([-1.449,-1.347,-.936,-.683,.186,.775,1.284,1.365,1.451],
                   [-.052,-.026,-.008,-.002,0,.006,.003,-.007,-.035],z)

def archway(a,m,s,z0):
    # The top of this wheel opening is almost level, then the corners
    # roll tightly into vertical sides. Keep the circular running clearance.
    theta=np.linspace(0,pi,15)
    c=np.cos(theta)
    ux=-np.sign(c)*abs(c)**.776
    yy=np.sin(theta)**.724
    y0=.262 if z0<0 else .268
    def track(radius,h,bulge):
        y=y0+yy*h
        z=z0+ux*radius
        return np.c_[s*(half(y,z)+bulge),y,z]
    top=track(.334,.324+(.024 if z0>0 else .015),.004)
    relief=.024 if z0>0 else .015
    outer=np.array([track(.306,.313+relief,.008),track(.317,.322+relief,.016),top])
    outer=r.form(outer,"side",.019)
    # In a banked landing the rear shoulders sweep opposite ends of the
    # same arch. Carry the extra room into both the liner and the door cut.
    if z0>0:
        end=np.clip((outer[:,:,2]-z0)/.274,-1.,1.)
        outer[:,:,2]+=np.where(end<0,-.021,.038)*end**2
    else:
        # A long wheelbase and short travel put the shoulder farther
        # forward under compression and body roll. Carry that relief up
        # the leading edge and around the crown of the front opening.
        outer[:,:,2]-=.061*np.clip((z0-outer[:,:,2]+.051)/.298,0.,1.)
        outer[:,:,1]+=.024*yy[None,:]
    edge0=outer[0]
    wheelhouse(a,m.d,s,z0,edge0,.215,depth=.241,top=.67,trim=carpet)
    skin(a,trim,outer,s>0)
    chip(a,outer[1],43+s,8,.004,s*X)
    return outer[-1]

def flank(part,s,stations,*,door=False):
    # An upper and lower fillet bound every piece of veneer. The lower
    # fillet flows over each wheel. It is cut on the same line as the doors.
    points=np.array(stations)
    z=points[:,2]
    base0=points[:,1]
    crown=height(z)
    sill=np.maximum(.379+.037*np.clip((abs(z)-1.351)/.079,0.,1.4),base0+.024)
    belt=np.minimum(.674-.021*np.clip((abs(z)-1.36)/.086,0.,1.5),crown-.04)
    top=sill*.895+belt*.105
    by=sill*.093+belt*.907
    q=[]
    for y in [base0,(base0+sill)*.5,sill,top,(top+by)*.5,by,belt,belt*.42+crown*.58,crown]:
        q.append(np.c_[s*half(y,z),y,z])
    q=np.array(q)
    q[0]=points
    mask=np.zeros(q.shape[:2],dtype=bool)
    mask[[0,-1]]=True
    q=r.form(q,"side",.022,lock=mask,tension=.24,fair=.5)
    lower=top-sill
    upper=belt-by
    # Hold the veneer flat to the maple lip, even above the wheel cut.
    q[3,:,1]=sill+np.minimum(lower,.021)
    q[5,:,1]=belt-np.minimum(upper,.021)
    q[2:7,:,0]+=s*np.array([0.,.006,.003,.006,0.])[:,None]
    u=(z+1.482)/2.971
    uv=np.stack([np.broadcast_to(u,q.shape[:2]),(.71-q[:,:,1])/.396],-1)
    for start,stop,finish in [(0,2,denim),(2,3,trim),(3,5,bark),(5,6,trim),(6,8,denim)]:
        part.grid(finish,q[start:stop+1],uv[start:stop+1],flip=s>0)
    if door:
        jamb(part,denim,q if s<0 else q[:,::-1],s*X,.019)
    return q



def door_glass(part,s,bottom,z0,z1,top0,top1):
    q=[]
    for t in (0.,.45,.84,1.):
        x=(1.-t)*bottom[0]+t*.486+.006*sin(t*pi)
        y=(1.-t)*bottom[1]+t*1.109
        lo=z0+(top0-z0)*t
        hi=z1+(top1-z1)*t
        q.append([[s*x,y,lo+u*(hi-lo)] for u in (0.,.25,.5,.75,1.)])
    q=np.array(q)
    arc_glass(part,warm,q if s<0 else q[:,::-1],unit(s*X+.317*Y),.021,.031,.023,seals)
    return q

def sides(a,m,s):
    front=archway(a,m,s,m.d.f)
    rear=archway(a,m,s,m.d.b)
    def p(z,y):return np.array([s*half(y,z),y,z])
    k=np.interp(C+.009,rear[:,2],rear[:,1])
    fore=flank(a,s,[p(-1.418,.296),p(-1.398,.277),*front,p(A-.005,.259)])
    back=flank(a,s,[p(C+.009,k),*rear[rear[:,2]>C+.01],p(1.168,.259),
                          p(1.33,.262),p(1.397,.294),p(1.427,.358)])
    for sign,q in [(-1,fore),(1,back)]:
        i=0 if sign<0 else -1
        rail=q[2:7,i]
        skin(a,trim,[rail,rail+sign*Z*.016-s*X*.006],s==sign)
    for z,b in [(A-.018,.327),(B,.318),(C+.023,.593)]:
        a.box(base,[s*.563,(b+.79)*.5,z],[.034,.787-b,.029])
    # Continue the rebate round the rear door frame and under both doors.
    # The pillar alone finishes behind the seam when viewed square on.
    a.box(soot,[s*.553,.706,C],[.029,.232,.078])
    a.box(soot,[s*.509,.543,A],[.049,.541,.072])
    a.box(soot,[s*.529,.543,B],[.028,.542,.048])
    tube(a,leather,[[s*.541,.78,B],[s*.447,1.117,B]],.015,6)
    for z,b in ((B,B),(C,.6)):
        skin(a,soot,[[[s*.515,.793,z-.022],[s*.515,.793,z+.028]],
                     [[s*.426,1.127,b-.022],[s*.426,1.127,b+.028]]])
    # One sill under both openings. It tucks under the dark rock guard.
    lo=front[-1,2]
    hi=rear[0,2]
    q=np.array([[[s*x,y,z] for z in [lo,A+.009,B,hi]] for x,y in
               [(.42,.183),(.497,.205),(.615,.244),(.634,.268),(.646,.315),(.601,.32)]])
    skin(a,denim,q,s>0)
    die_stripe(a,chrome,q[3],s*X,.009,.006)
    a.box(soot,[s*.568,.309,(hi+lo)/2],[.035,.067,hi-lo])
    line=rear[rear[:,2]<C+.01].copy()
    line[:,0]-=.036*s
    skin(a,soot,[line,line-.051*s*X,line-.051*s*X+.046*Y-.026*Z])
    for j in (0,1):
        near=(A if not j else B)+.008
        far=(B if not j else C)-.008
        bottom=[p(near,.33),p(near+.042,.327)]
        if not j:
            bottom.extend([p(z,.327) for z in (-.286,far-.038,far)])
        else:
            bottom.append(p(hi-.018,.327))
            for x,y,z in rear[1:]:
                if z>=far-.003: break
                bottom.append([x,max(.327,y+.016),z-.01])
            bottom.append(p(far,np.interp(far,rear[:,2],rear[:,1])+.015))
        part=a.leaf(('rear_' if j else '')+side_key(s),('Rear ' if j else 'Front ')+side_key(s),
                    [s*.676,.534,near-.008],s*Y,np.deg2rad(63 if not j else 59))
        q=flank(part,s,bottom,door=True)
        door_glass(part,s,[.611,.812],near,far,B+.012 if j else -.248,.589 if j else B-.009)
        # Recessed chrome pulls with a shadow on the lacquer.
        handles(part,s,[s*.663,.728,far-.132],.131)
        if not j:
            v=np.array([s*.698,.864,-.407])
            tube(part,chrome,[[s*.623,.779,-.438],[s*.658,.799,-.421],v],.016,6)
            button(part,chrome,v,Z,.062,.047,12)
            stud(part,gunlight,v+Z*.038,Z,.051,.011,12)
        # Reach the recessed A/B post through the gap between the doors.
        for t in (-.069,.069):
            inset_hinge(a,part,t,Z*.012,-s*X*.116-(0 if j else .019)*Z)
        end=hi-.053 if j else far-.047
        c=.5*(end+near+.054)
        door_card(part,q,s,saddle,[s*.613,.511,c],[.033,.209,end-near-.054],.012)
        block(part.inside,chrome,[s*.59,.551,c],[.021,.032,.172],.011)
    door_glass(a,s,[.608,.813],C+.009,1.352,.611,1.124)
    for zf,zt,zg,zu,sg in [(A-.027,-.311,-.648,-.371,-1),(1.35,1.124,1.413,1.214,1)]:
        out=[[s*.604,.811,zf],[s*.486,1.111,zt]]
        inn=[[s*.548,.819,zg],[s*.432,1.112,zu]]
        strip=np.stack((out,inn),axis=1)
        skin(a,warm,strip,s==sg)
        skin(a,saddle,strip-s*X*.027,s!=sg)
        tube(a,warm,out,.012,6)
        strip0=np.array(out)-s*X*.033
        skin(a,seals,[strip0,strip0-Z*sg*.07],s!=sg)
    return fore,back

def cab(a,m):
    subframe(a,m)
    a.box(base,[0,.232,.003],[.552,.096,2.809])
    chassis.pan(a,[(-1.462,.526,.234,.271),(-1.411,.611,.216,.259),(-1.354,.632,.204,.248)])
    chassis.pan(a,[(-.689,.635,.204,.225),(-.641,.623,.204,.218),(-.621,.504,.204,.213),
                  (.361,.504,.204,.213),(.408,.622,.204,.224)])
    chassis.pan(a,[(1.071,.647,.205,.251),(1.36,.636,.218,.268),(1.454,.568,.243,.29)])
    chassis.touring(a,m.d,.184,.284,.421,m.exhaust[0])
    # Press the round spare-wheel well into the long rear overhang.
    # Offset it away from the silencer, with a central retaining bolt.
    spare=np.array([-.034,.184,1.141])
    turn(a,chassis.zinc,spare,[(-.008,.228),(.029,.213),(.047,.182),
         (.047,.135),(.031,.122),(.031,.049),(.054,.044),(.054,0)],-Y,16)
    chassis.bolt(a,spare[0],spare[1]-.054,spare[2],.032,-.71)
    chassis.shield(a,.163,-1.407,-1.117,.277)
    for s in (-1,1):
        a.box(iron,[s*.451,.205,-.128],[.055,.046,1.003])
        for z in (-.505,.254):
            chassis.bolt(a,s*.451,.182,z,.023,s*.69)
    a.box(felt,[0,.289,-.061],[1.16,.063,.882])
    a.box(leather,[0,.578,-.527],[1.059,.432,.06])
    # The centre pedestal fits between the inner arches. The seat cushions
    # step up to clear the wheel tubs and rest on top of the pedestal.
    a.box(carpet,[0,.472,.665],[.444,.365,.711])
    a.box(carpet,[0,.663,.846],[.444,.055,.363])
    front={}
    rear={}
    for s in (-1,1):
        front[s],rear[s]=sides(a,m,s)
        seat(a,[s*.222,.417,.047],.413,.51,.34,caramel,linen,False)
        for offset in (-.122,.122):
            a.box(iron,[s*.222+offset,.329,-.089],[.034,.046,.262])
        for z,y in [(.144,.939),(.649,.919),(1.087,.897)]:
            block(a,caramel,[s*.218,y-.008,z],[.201,.133,.107],.043,rot_x(.157))
    for z,low in [(.584,.638),(1.029,.685)]:
        block(a,caramel,[0,low+.033,z-.155],[.814,.081,.29],.042)
        block(a,caramel,[0,(low+.912)/2,z],[.816,.912-low,.126],.044,rot_x(.211))
    gauges(a,m,.935,.146,.006)
    pedals(a,m,.32,-.411,.98)
    # Cast one low curved roof. Stop the trace at the luggage, handled separately.
    u=np.array([1.,.945,.851,.63,.36,0.,-.36,-.63,-.851,-.945,-1.])
    q=[]
    for z,w,h in [(-.384,.43,1.131),(-.345,.461,1.175),(-.269,.479,1.199),
                  (-.075,.489,1.207),(.536,.49,1.211),(.993,.486,1.20),
                  (1.14,.466,1.19),(1.204,.442,1.166),(1.233,.417,1.136)]:
        q.append(np.c_[u*w,h-.04*u*u-.016*u**8,z+.027*u*u*(1 if z<0 else -1)])
    roof=r.form(q,"roof",.033,confidence=.64,fair=.32)
    roof[[0,-1],:,1]=1.131-.008*u*u
    skin(a,warm,roof)
    skin(a.inside,saddle,roof-Y*.018,True)
    skin(a,warm,[edge(roof)-Y*.018,edge(roof)])
    for s in (-1,1):
        gutter=roof[1:-1,0 if s>0 else -1]
        foot=gutter.copy()
        foot[:,1]=1.126
        foot[:,0]=s*.493
        skin(a,warm,[gutter,foot],s>0)
        seal=foot-.063*s*X
        skin(a,soot,[foot,seal,seal-.035*Y])
        tube(a,warm,foot,.01,6)
    base0=np.c_[u*.552,.846-.027*u**2,-.68+.043*u**2]
    strip=np.array([(1-t)*base0+t*roof[0]-.008*Z*sin(t*pi) for t in (0.,.35,.72,1.)])
    arc_glass(a,warm,strip,unit(-Z+Y*.897),.022,.028,.022,seals)
    return front,rear,base0
