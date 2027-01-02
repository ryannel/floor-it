"""Five Alarm. Vintage pumper with a split screen, twin hose reels and a walking beam."""
from tracing import *
from rival_garage import bronze
from thrum_pipeline.asset.fabrication.profile import bend

trace=Trace(12)
r=tool_red
gilt=sw('Honey brass',0xF9AA27,.29,.71)
blue=sw('Beacon lens',0x1459DA,.176,.346)
blue_high=sw('Beacon glint',0xB9F5FA,.166,.491)

def tyre(d):
    body=Assembly("Pumper balloon")
    def layer(colour,points,n=17):
        turn(body,colour,[0,0,0],[(d.h*x,d.r*y) for x,y in points],X,n)
    # Rounded shoulders, rolled zinc lip and small domed centre.
    # No triangles behind the metal cap or on the insides of the spokes.
    layer(tyre_paint(False),[(-.952,.44),(-.98,.762),(-.822,.932),
            (-.434,1.),(.414,1.),(.787,.949),(.967,.819),(1.,.648),(.932,.522)],22)
    layer(bronze,[(.912,.577),(1.067,.541),(1.039,.479),(.81,.359)],15)
    layer(chrome,[(.925,.431),(.888,.343),(1.116,.305)],15)
    layer(polished,[(1.116,.305),(1.307,.25),(1.4,.129),(1.408,.0)],15)
    ball=d.axle*.974
    turn(body,gun,[0]*3,[(ball,0.),(ball*.708,ball*.708),(0.,ball),
       (-d.h*.48,d.r*.271),(-d.h*.952,d.r*.44)],X,9)
    return body

def vent(a,x):
    p=np.array([x,1.411,-.467])
    turn(a,chrome,p,[(0,.119),(.029,.121),(.059,.098),(.066,0.)],Y,12)
    turn(a,blue,p,[(.056,.091),(.135,.089),(.164,.075),(.192,.054),
                   (.207,.022),(.211,.0)],Y,13)
    button(a,blue_high,p+Y*.151-Z*.058,-Z,.023,.028,7)
    a.bar(chrome,p+.072*Y-.083*Z,p+.136*Y-.085*Z,.004,4,False)

def cab(a,m):
    # The moving metal, window and handle share one side section.
    for s in (-1,1):
        leaf=a.leaf(side_key(s),"Cab "+side_key(s),(.544*s,.988,-.746),s*Y,1.13)
        for t in (-.014,.02):
            inset_hinge(a,leaf,s*t,Z*.021-s*X*.008,-Z*.026-s*X*.015,radius=.0021,half=.005)
        lower=[]
        for x,y,z,end in [(.542,.394,-.333,-.178),(.554,.484,-.343,-.178),
                           (.562,.625,-.39,-.164),(.566,.755,-.445,-.165),
                           (.563,.865,-.561,-.171),(.555,.937,-.713,-.172),
                           (.548,.974,-.742,-.172)]:
            lower.append([[s*(x-.022*u**4),y,z+u*(end-z)]for u in (0.,.29,.57,.81,1.)])
        q=np.array(lower)
        lock=np.zeros(q.shape[:2],dtype=bool)
        lock[[0,-1]]=True
        q=trace.form(q,"side",.016,lock=lock,fair=.4)
        skin(leaf,r,q,s>0)
        jamb(leaf,r,q if s<0 else q[:,::-1],s*X,.024)
        glass=[q[-1]]
        for x,y,z,end in [(.538,1.047,-.738,-.175),(.521,1.158,-.702,-.176),
                (.511,1.251,-.659,-.188),(.501,1.329,-.617,-.21)]:
            glass.append([[s*(x-.022*u**4),y,z+(end-z)*u] for u in (0.,.29,.57,.81,1.)])
        arc_glass(leaf,r,np.array(glass)[:,::-s],s*X,.044,.069,.029,bronze)
        handles(leaf,s,[s*.561,.884,-.246],.121)
        block(leaf.inside,caramel,(s*.506,.718,-.273),(.048,.363,.149),.019)
        block(leaf.inside,slate,(s*.478,.747,-.306),(.029,.031,.113))
        # Fixed door posts and scuttle return just inside the rolled lip.
        near=q[:,0,:]-.043*s*X
        post=near.copy()
        post[:,2]-=[.084,.093,.122,.152,.175,.094,.087]
        post[:,0]=s*.463
        skin(a,r,[near+.012*s*X-Y*.008,near-Y*.034,post],s>0)
        skin(a,base,[near,near+.021*Z-.028*s*X],s<0)
        block(a,r,(s*.464,.344,-.26),(.143,.082,.267),.021)
        a.box(soot,(s*.463,.391,-.251),(.046,.051,.23))
        block(a,r,(s*.471,.718,-.121),(.127,.726,.037))
        block(a,r,(s*.441,1.2,-.141),(.103,.322,.036))
        tube(a,r,[[s*.415,1.352,-.15],[s*.462,1.32,-.143],
                  [s*.495,1.222,-.119],[s*.503,.922,-.121],[s*.51,.399,-.122]],.035,7)
        tube(a,r,[[s*.524,.91,-.843],[s*.503,.998,-.816],
                        [s*.461,1.324,-.703],[s*.44,1.348,-.658]],.041,7)
        block(a,chrome,(s*.545,.307,-.191),(.318,.052,.418),.024)
        for x in [.609,.66]:
            a.bar(iron,(s*x,.334,-.343),(s*x,.334,-.023),.008,5,False)
        a.box(iron,(s*.201,.535,-.416),(.206,.07,.217))
        seat(a,(s*.201,.637,-.293),.306,.413,.252,side=False)
        vent(a,s*.317)
        # The split glazing sits in a single rolled metal aperture instead
        # of floating above the scuttle. The surround continues over the lip.
        wind=[]
        for w,y,z in [(.5,1.012,-.922),(.499,1.085,-.908),(.484,1.197,-.853),
                            (.465,1.286,-.816),(.45,1.361,-.78)]:
            wind.append([[s*u*w,y-.012*u*u,z+.077*u*u]for u in (.003,.32,.61,.855,1.)])
        wind=np.array(wind)
        arc_glass(a,r,wind[:,::-s],unit(.398*Y-Z),.042,.065,.028,bronze)
        skin(a,r,[wind[0],wind[0]+Y*.006+Z*.012,wind[0]-Y*.084+Z*.053],s<0)
        skin(a,r,[wind[-1],wind[-1]+Y*.024+Z*.024],s>0)
        front=wind[:,-1]
        jamb_edge=np.array(glass)[:,0]
        bend_at=front+.51*(jamb_edge-front)+s*X*.023
        fold=jamb_edge-Z*.009
        skin(a,r,[front,bend_at,fold],s<0)
        skin(a,r,[fold,fold-X*s*.047],s<0)
        skin(a,leather,[fold-X*s*.047,fold-X*s*.047+Z*.022],s<0)
        # Pad out the exposed heel of the front pillars beside the bonnet.
        toe=np.array([front[0],bend_at[0],fold[0]])
        skin(a,r,[toe,toe-Y*.062-Z*.013,toe-Y*.119-X*s*.043],s<0)
        skin(a,r,[front-X*s*.019+Z*.016,fold-X*s*.047],s>0)
        # Rolled rear cab pillar and the metal across the top of the door.
        back=np.array(glass)[:,-1]
        skin(a,r,[back+Z*.012,back+Z*.054+s*X*.001,back+Z*.101-s*X*.081],s>0)
        skin(a,r,[back+Z*.012-s*X*.049,back+Z*.012],s>0)
        header=np.array(glass)[-1]+Y*.009
        skin(a,r,[header-X*s*.055,header,header+Y*.025-X*s*.014],s>0)
    # The pump tank behind the cab leaves no space for a rear window.
    # A stamped bulkhead and a padded bench are visible through the two panes.
    block(a,r,(0,1.034,-.14),(.895,.641,.042))
    block(a,leather,(0,1.15,-.161),(.751,.278,.043),.02)
    cap(a,r,[(1.339,-.434,.492,.337,.137),(1.38,-.447,.472,.307,.136),
             (1.413,-.461,.428,.27,.15),(1.436,-.465,.336,.226,.139),
             (1.446,-.462,.221,.162,.109)],3)
    block(a,r,(0,.676,-.137),(.872,.622,.082))
    # Tuck the cab floor inside the back of a steered front tyre.
    block(a,slate,(0,.485,-.392),(.638,.073,.557))
    block(a,slate,(0,.818,-.75),(.862,.356,.119))
    gauges(a,m,.826,.105,.017)
    pedals(a,m,.52,-.601,.737)
    for s in [-1,1]:
        stencil=np.array([[.026,.091],[.164,.091],[.164,.795],[.026,.795]])
        Transfer(stencil[[[0,1,2],[0,2,3]]]*[s,1.],u=X,v=-Z,depth=(1.34,1.456)).apply(
            a,vanilla,where=lambda mat:mat==r,lift=.0023)
    tube(a,r,[[x,1.343-.032*x*x,-.779+.322*x*x]for x in np.linspace(-.448,.448,9)],.023,7)
    tube(a,chrome,[[0.,1.029,-.933],[0.,1.262,-.838],[0.,1.352,-.779]],.011,6)

def bumper(a,s):
    # Round ends, a shallow wrap and a pair of tall guard irons.
    q=[]
    for u in (-1.,-.975,-.932,-.769,-.554,-.297,0.,.297,.554,.769,.932,.975,1.):
        x=u*(.707 if s<0 else .664)
        h=1.-.415*np.clip((abs(u)-.937)/.067,0.,1.)
        z=(1.491-.224*x*x if s<0 else 1.551-.008*x*x)
        q.append(ring([x,.302 if s<0 else .332,s*z],Y,Z,.157*h,.134*h,.054*h,2))
    q=np.array(q)
    skin(a,chrome,q)
    for t,j in [(-1,0),(1,-1)]:
        fan(a,chrome,q[j],q[j].mean(0),X*t)
        x=.322*t
        z=s*(1.513 if s<0 else 1.587)
        block(a,polished,[x,.312 if s<0 else .344,z],(.085,.218,.105),.041)
        stud(a,chrome,[t*.419,.303,z+.011*s],s*Z,.014,.025,6)
    chip(a,q[:,3],467+s,11,.005,Z*s)

# Read the crown of the motor cover and the rolled edges from the press
# separately. The stations describe the bonnet, its recessed seat and
# the *inside* edge of each stationary wing. Never re-fit these independently.
def hood_skin():
    u=np.array([1.,.984,.94,.851,.724,.405,.071,-.071,-.405,-.724,-.851,-.94,-.984,-1.])
    q=[]
    for z,y,width,back,low in [
        (-1.447,.849,.328,-1.352,.704),
        (-1.435,.885,.341,-1.334,.761),
        (-1.403,.926,.362,-1.297,.804),
        (-1.353,.977,.388,-1.257,.824),
        (-1.293,1.013,.418,-1.214,.841),
        (-1.238,1.034,.437,-1.167,.863),
        (-1.153,1.048,.459,-1.104,.882),
        (-1.066,1.055,.474,-1.036,.898),
        (-.998,1.057,.487,-.983,.91),
        (-.949,1.051,.493,-.949,.922)]:
        q.append(np.c_[width*u,y-(y-low)*(.20*u*u+.34*u**4+.46*u**14),z+(back-z)*u**2])
    q=np.array(q)
    lock=np.zeros(q.shape[:2],dtype=bool)
    lock[[0,-1]]=True
    lock[:,[0,1,-1,-2]]=True
    return trace.form(q,"roof",.022,lock=lock,fair=.44)


def stripe(a,q):
    # The ivory follows the skinned panel. No second surface above the paint.
    for i,c in enumerate([r,r,r,r,r,vanilla,r,vanilla,r,r,r,r,r]):
        skin(a,c,q[:,i:i+2])


def bonnet(a,m):
    cover=a.leaf("bonnet","Bonnet",[0,1.046,-.9455],X,1.07)
    for s in (-1,1):
        inset_hinge(a,cover,s*.061,-Z*.008,Z*.008-Y*.009,radius=.0018)
    q=hood_skin()
    stripe(cover,q)
    # Rolled edge with a return inside the moving lid. Its depth tapers
    # towards the wings so the small closed seams follow the same press.
    inside=q.copy()
    inside[:,:,0]*=.998
    inside[:,:,1]-=.011
    inside[0,:,2]+=.001
    skin(cover,r,[edge(inside),edge(q)])
    skin(cover.inside,r,inside,True)
    chip(cover,q[:,0],805,12,.0037,Y)
    # Engine, manifold and oil cap below the opening.
    block(a,gun,(0,.534,-1.098),(.609,.519,.487),.042)
    block(a,polished,(0,.812,-1.084),(.478,.141,.327),.043)
    for j in range(5):
        a.bar(slate,[-.175,.881,-1.17+j*.055],[.175,.881,-1.17+j*.055],.012,6,False)
    stud(a,gilt,[.165,.88,-1.224],Y,.036,.019,9)
    for sign in (-1,1):
        for j in range(3):
            z=-1.173+j*.092
            tube(a,bronze,[[sign*.22,.849,z],[sign*.265,.831,z],[sign*.274,.763,z+.02]],.018,6)
    # The fixed scuttle overlaps the bottom of the windscreen. The centre
    # two stripes meet their mates on the bonnet either side of the pin.
    rear=q[-1]
    scuttle=[]
    for dz,dy in [(0.007,-.072),(.007,-.009),(.017,.002),(.034,.009),(.061,-.008),(.1,-.046)]:
        scuttle.append(rear+Z*dz+Y*dy)
    stripe(a,np.array(scuttle))
    block(a,r,(0,.888,-.857),(.895,.226,.103),.033)
    block(a,r,(0,.952,-.897),(.891,.127,.073),.033)
    # The crown, underside and grille share the same rolled front hem.
    # Measure the working joint from the bottom of the folded lid. Its
    # bearing seat is red enamel, with the gasket recessed below its step.
    hem=inside[0].copy()
    hem[:,1]-=.0028
    hem[:,2]-=.001
    face=hem.copy()
    face[:,1]=.288
    skin(a,r,[face,hem])
    step=hem+Z*.013-Y*.006
    skin(a,r,[hem,step],True)
    skin(a,base,[step,step+Z*.016-Y*.019],True)
    skin(a,r,[face,face+Z*.081],False)
    block(a,r,(0,.477,-1.319),(.625,.388,.152),.026)
    # Broad, crowned cast radiator grille with an arched chrome surround.
    g=np.linspace(0,pi,19)
    rad=Assembly("Bow front")
    xx=.331*np.sign(np.cos(g))*np.abs(np.cos(g))**.748
    rail=np.c_[xx,.302+.472*np.sin(g)**.698,g*0.]
    fan(rad,base,rail,[0,.385,0.],-Z)
    tube(rad,chrome,rail-Z*.021,.036,7)
    for t in np.linspace(-.286,.286,8):
        h=.304+.463*(1.-abs(t/.331)**(2./.748))**.349
        rad.bar(polished,[t,.316,-.015],[t,h,-.024],.027,8,False)
    a.join(bend(rad,Z,lambda p:-1.489+.905*p[:,0]**2+.081*(p[:,1]-.42)))
    stud(a,chrome,(0,.782,-1.487),-Z,.036,.019,13)
    stud(a,bronze,(0,.782,-1.506),-Z,.021,.005,11)
    for s,k in ((-1,-1),(1,0)):
        wing(a,m,s,q[:,k])
    bumper(a,-1)

def wing(a,m,s,edge):
    # From the grille, over the front wheel to the cab step. The pressing
    # rolls under the car just beyond the swept steering tyre. The outer
    # three profiles were measured separately, like the rolled double arch.
    def points(rows):
        return np.asarray(rows,dtype=float)*np.array([s,1.,1.])
    seal=edge+X*s*.003-Y*.007
    body=np.concatenate((points([(.324,.302,-1.381),(.336,.406,-1.369),
        (.343,.544,-1.351),(.345,.636,-1.349)]),seal,points([
        (.522,.928,-.836),(.543,.892,-.659),(.541,.781,-.491),
        (.54,.644,-.414),(.533,.484,-.373),(.528,.315,-.344)])))
    ridge=points([
        (.548,.302,-1.366),(.551,.426,-1.369),(.552,.552,-1.366),(.553,.682,-1.369),
        (.553,.778,-1.348),(.553,.813,-1.316),(.552,.825,-1.273),(.551,.832,-1.229),
        (.55,.848,-1.176),(.549,.865,-1.128),(.551,.882,-1.082),(.551,.895,-1.026),
        (.551,.901,-.977),(.551,.904,-.927),(.55,.903,-.827),(.546,.883,-.672),
        (.55,.776,-.491),(.551,.631,-.412),(.55,.481,-.366),(.559,.315,-.347)])
    contour=points([
        (.661,.301,-1.302),(.674,.43,-1.282),(.681,.555,-1.275),(.674,.661,-1.26),
        (.663,.725,-1.245),(.662,.757,-1.214),(.666,.779,-1.182),(.668,.797,-1.145),
        (.668,.811,-1.104),(.669,.828,-1.056),(.669,.843,-1.014),(.665,.852,-.973),
        (.662,.859,-.931),(.659,.864,-.88),(.653,.867,-.778),(.642,.837,-.657),
        (.639,.752,-.512),(.643,.641,-.439),(.646,.476,-.369),(.638,.314,-.345)])
    fillet=.435*body+.565*ridge
    fillet[:-1,0]-=.023*s
    fillet[:,1]+=.011
    fillet[:5,2]-=.008
    cheek=.46*ridge+.54*contour
    cheek[:6,2]-=.014
    cheek[4:16,1]+=.014
    q=np.array([body,fillet,ridge,cheek,contour])
    mask=np.zeros(q.shape[:2],dtype=bool)
    mask[0]=True
    mask[:,[0,-1]]=True
    mask[:,-5:]=True
    q=trace.form(q,"roof",.026,lock=mask,fair=.207)
    q=trace.form(q,"side",.022,lock=mask,fair=.36)
    # Columns climb from the bumper to the crown, then turn aft.
    # At the right headlamp +Y cross +X faces out towards the road.
    skin(a,r,q,s<0)
    # Amber marker below a warm enamel cheek with a fluted headlight.
    p=np.asarray(m.head)*[s,1.,1.]
    turn(a,r,p,[(-.092,.162),(-.059,.155),(-.029,.141),(.008,.124)],-Z,16)
    lamp_flute(a,p,-Z,.124,False,19)
    turn(a,gilt,p,[(.009,.126),(.021,.11),(.019,.099)],-Z,19)
    lamp(a,[s*.519,.443,-1.383],-Z,.071,amber,15)
    # Rolled edge of the front wheel house. A liner continues in to the
    # main frame rather than leaving a view out through the far wheel.
    theta=np.linspace(0,pi,len(body))
    def arc(radius,x,z=.0):
        return np.c_[np.full(len(theta),s*x),m.d.r+radius*np.sin(theta),
                     m.d.f-(radius+z)*np.cos(theta)]
    lip=arc(.382,.679,.0)
    rim=arc(.393,.699,-.002)
    outer=arc(.412,.709,-.002)
    inner=arc(.399,.245,-.003)
    skin(a,base,[inner,lip],s>0)
    skin(a,r,[lip,rim,outer],s>0)
    chip(a,rim,56+s,8,.004,s*X)
    mid=.462*outer+.538*q[-1]+X*s*.018
    skin(a,r,[outer,mid,q[-1]],s>0)
    for j,t in [(0,-1),(-1,1)]:
        path=np.array([inner[j],lip[j],rim[j],outer[j],mid[j],*q[::-1,j]])
        rolled=path-.043*Y
        skin(a,r,[path,rolled],(s*t)>0)
        fan(a,r,rolled,rolled.mean(axis=0),-Y)
    # Drop a flange behind the joint and fold the sheet over to form a seat.
    lower=seal-.034*Y
    lower[0]-=Y*.025
    skin(a,r,[seal,lower,lower-s*X*.072-Y*.024],s<0)
    skin(a,base,[lower-s*X*.072,lower-s*X*.088-Y*.03],s<0)
    # A stationary gasket closes the slit below the rolled bonnet lip
    # and turns across the last station under the windscreen.
    gasket=np.vstack([lower,lower[-1]-.035*Y+.112*Z])
    skin(a,soot,[gasket+.023*s*X,gasket-.086*s*X-.018*Y])
    root=body.copy()
    root[:,0]=s*.291
    root[:,1]=[.301,.409,.542,.632,.663,.67,.68,.682,.693,.714,
               .741,.749,.757,.758,.772,.673,.632,.561,.464,.32]
    seat=body.copy()
    seat[4:14]=lower
    skin(a,r,[seat,root],s>0)
    # Shorten the flange at both ends of the arch. A constant-depth
    # return would leave the last two corners hanging below the bumper.
    bottom=root.copy()
    bottom[:,1]=np.maximum(.277,bottom[:,1]-.194)
    skin(a,gun,[root,bottom],s>0)
    # Under-lamp fillet into the rolled guard irons.
    skin(a,r,[body[:4],body[:4]-X*s*.075+Z*.048],s>0)


def manifold(a,s):
    # A bronze axe in two nickel clips on the outside of the pump casing.
    # Its handle clears the rolled edge of the rear wing.
    v=np.array([[.907,.366],[.894,.213],[.873,.145],[.828,.088],
                [.889,.053],[1.028,.051],[1.068,.085],[1.02,.148],
                [.994,.226],[.98,.366],[.907,.366]])
    p=np.c_[np.full(len(v),s*.697),v]
    back=p-X*s*.129
    skin(a,gold,[p,back],s<0)
    fan(a,gilt,p,[s*.708,.951,.143],s*X)
    turn(a,gilt,[s*.698,.448,.152],[(0.,.019),(.017,.041),(.063,.036),
         (.153,.033),(.488,.039),(.55,.056),(.581,.027),(.588,.0)],Y,9)
    for y in (.591,.93):
        stud(a,bronze,[s*.658,y,.152],s*X,.055,.049,8)
        stud(a,polished,[s*.715,y,.152],s*X,.036,.026,8)
    # Twin valve wheels sit on the rectangular pump cabinet.
    for z in (.082,.334):
        x=s*.421
        turn(a,gold,[x,1.128,z],[(0,.069),(.039,.065),(.051,.031),
               (.136,.035),(.149,.061),(.156,.063),(.173,.025)],Y,8)
        turn(a,gilt,[x,1.305,z],[(0,.086),(.023,.081),(.023,.052),
                    (-.002,.049),(0.,.086)],Y,10)
        for t in (0.,pi/2):
            axis=(Z*cos(t)+X*sin(t))*.073
            p=np.array([x,1.318,z])
            a.bar(gold,p+axis,p-axis,.009,4,False)
        stud(a,chrome,[x,1.303,z],Y,.023,.021,7)

def pump(a,m):
    # Full depth centre casting, including a return behind the cab.
    # This leaves the running board visible below and closes the pass-through
    # between the pump and the cab even when either door swings out.
    cap(a,r,[(.314,-.027,.417,.094,.038),(.384,-.028,.544,.091,.073),
            (.57,-.028,.55,.09,.067),(1.136,-.034,.533,.085,.064),
            (1.284,-.055,.49,.065,.058),(1.321,-.074,.42,.045,.043)],3)
    for s in (-1,1):
        block(a,r,(s*.511,.732,-.055),(.091,.746,.122),.036)
        tube(a,r,[[s*.496,1.267,-.067],[s*.531,1.167,-.067],[s*.541,.618,-.067],
            [s*.518,.418,-.064]],.024,7)
        block(a,r,(s*.501,.498,-.035),(.122,.273,.214),.043)
        block(a,r,(s*.539,.494,-.029),(.069,.184,.215),.024)
        block(a,bronze,(s*.572,.513,-.077),(.013,.029,.072))
        # Under the wings there is a dark, continuous inner casting behind
        # the tyres. The spring, hub pins and equaliser all live outboard.
        for z,sz in [(m.d.f,.904),(m.d.b,1.425)]:
            block(a,leather,(s*.232,.481,z),(.031,.507,sz))
    block(a,r,(0,.689,.697),(.633,.872,1.306),.076)
    cap(a,r,[(.838,.69,.382,.67,.043),(1.282,.69,.369,.664,.076),
          (1.338,.7,.32,.636,.089),(1.355,.7,.284,.62,.086)])
    block(a,r,(0,1.339,.71),(.52,.087,1.297),.029)
    for s in (-1,1):
        block(a,r,(s*.41,.934,.174),(.326,.407,.409),.035)
        block(a,r,(s*.407,.493,.017),(.33,.344,.143),.021)
        block(a,r,(s*.467,.572,.085),(.182,.211,.137),.026)
        block(a,r,(s*.433,.819,.865),(.356,.136,1.105),.054)
        block(a,chrome,(s*.521,.895,.894),(.209,.037,.849),.016)
        # A pressed skirt on the outside of a deeper tandem wheel house.
        # The equaliser can lift either wheel under the outer rolled return.
        # Keep every inner surface clear at 13.3 degrees of axle articulation.
        d=m.d
        level=d.radius(3)
        def pair(x,depth,rise,bow=0.,height=0.):
            phi=np.linspace(0,pi-np.arccos(.319/depth),14)
            z=d.b-.319 - depth*np.cos(phi)
            z=np.r_[z,2*d.b-z[-2::-1]]
            # The rear axle swings back as the walking beam tips up.
            z-=.049*np.maximum(z-1.392,0.)
            u=np.r_[np.sin(phi),np.sin(phi[-2::-1])]
            return np.c_[s*(x+bow*u),level+height+u*rise,z]
        liner=pair(.248,.372,.433)
        reveal=pair(.659,.372,.433)
        hem=pair(.692,.361,.365)
        rim=pair(.702,.371,.378)
        line=pair(.705,.381,.408,-.004)
        flange=pair(.693,.391,.423,-.017,.009)
        skin(a,base,[liner,reveal,hem],s>0)
        skin(a,r,[hem,rim,line,flange],s>0)
        # Tight in plan at the shoulder, full and round low down.
        belt=flange.copy()
        belt[:,1]=.807
        belt[:,2]-=np.clip((belt[:,2]-1.267)*.39,0.,.079)
        belt[:,0]=s*.628
        mid=.586*flange+.414*belt+X*s*.009
        skirt=np.array([flange,mid,belt])
        mask=np.zeros(skirt.shape[:2],dtype=bool)
        mask[0]=True
        skirt=trace.form(skirt,"side",.024,fair=.39,lock=mask)
        skin(a,r,skirt,s>0)
        skin(a,r,[skirt[-1],skirt[-1]-.17*s*X+.04*Y],s>0)
        # Fascia returns at both ends, rolled over instead of folded paper.
        for j,t in [(0,-1),(-1,1)]:
            face=np.array([liner[j],reveal[j],hem[j],rim[j],line[j],flange[j],
                  skirt[1,j],skirt[2,j],skirt[2,j]-s*X*.347])
            fan(a,r,face,[s*.439,.377,d.b+t*.718],t*Z)
            skin(a,base, [face[:2],face[:2]-.042*Y])
        chip(a,rim,530+s,18,.0037,X*s)
        # A roll of canvas hose on a brass spindle with two cheek plates.
        # The outer roll returns to a full-width drum behind both cheeks.
        a.bar(gold,(s*.494,1.103,.38),(s*.494,1.103,1.382),.052,9,False)
        centre=np.array([s*.505,1.105,.897])
        roll=[(-.379,.119),(-.371,.17)]
        for z in np.linspace(-.307,.307,7):
            roll.extend([(z-.041,.181),(z,.19),(z+.038,.179),(z+.05,.163)])
        roll.append((.37,.125))
        turn(a,gum,centre,roll,Z,15)
        for t in (-1,1):
            p=centre+t*.382*Z
            block(a,gilt,p-Y*.106,(.08,.226,.069),.021)
            turn(a,bronze,p,[(-.028,.071),(-.024,.176),(-.004,.182),(.015,.171),(.017,.056)],Z*t,13)
            stud(a,gilt,p,Z*t,.069,.055,9)
        block(a,r,(s*.452,.712,.158),(.234,.097,.227),.021)
        manifold(a,s)
        for marker in ([s*.577,1.057,.37],[s*.577,.73,.021],[s*.607,.808,1.368]):
            stud(a,chrome,np.array(marker)-s*.024*X,s*X,.018,.036,6)
        # The tail lamps and pressed surrounds face the player in chase view.
        stop=np.asarray(m.stop)*[s,1.,1.]
        turn(a,r,stop,[(-.047,.134),(-.032,.133),(-.013,.111),(.009,.099)],Z,14)
        lamp(a,stop,Z,.086,scarlet,13)
    # Continuous rolled rump. A wider lower radius encloses the swept rear
    # tyre, the upper rail carries the four bolts that hold the hose rack.
    tail=rolled_end(a,trace,r,1,[(.319,1.503,.69,.021),
            (.393,1.502,.69,.023),(.458,1.494,.69,.026),
            (.531,1.477,.69,.031),(.648,1.45,.672,.083),
            (.751,1.448,.647,.126),(.832,1.445,.628,.122),
            (.882,1.429,.616,.111),(.91,1.405,.569,.125),
            (.922,1.363,.478,.094)],.014,9,.163)
    skin(a,r,[tail[-1],tail[-1]-Z*.145-Y*.02],True)
    for j in (0,-1):
        inside=tail[:,j].copy()
        inside[:,2]-=np.clip(1.7*(inside[:,1]-.54),.011,.053)
        skin(a,r,[tail[:,j],inside],j==0)
    # Louvered pump housing, held by four bright bolts.
    block(a,r,(0,.679,1.471),(.649,.453,.072),.03)
    block(a,base,(0,.647,1.509),(.445,.212,.017))
    for y in np.linspace(.564,.736,4):
        a.bar(r,[-.213,y,1.52],[.213,y,1.52],.018,6,False)
    for side in (-1,1):
        for y in (.491,.852):
            stud(a,chrome,[side*.278,y,1.512],Z,.016,.017,7)
        block(a,r,(side*.28,1.127,1.329),(.16,.405,.113),.039)
    block(a,leather,(0,1.124,1.337),(.538,.344,.036))
    block(a,r,(0,1.118,1.377),(.53,.323,.037),.017)
    stud(a,bronze,[-.207,1.145,1.391],Z,.041,.018,10)
    stud(a,r,[-.207,1.145,1.408],Z,.034,.012,9)
    bumper(a,1)
    # Rear hinge and bearing towers sit clear of the beacons.
    a.bar(chrome,[-.13,1.469,1.254],[.13,1.469,1.254],.018,10)
    for s in [-1,1]:
        block(a,bronze,(s*.087,1.386,1.254),(.071,.174,.103))
        block(a,bronze,(s*.121,1.412,.119),(.087,.132,.095))
    rail=a.leaf("ladder","Ladder",[0,1.469,1.254],X,1.015)
    for s in [-1,1]:
        for y in (1.51,1.664):
            rail.bar(chrome,[s*.169,y,-.217],[s*.169,y,1.348],.034,7)
        for j in range(10):
            rail.bar(polished,[s*.167,1.507+.158*(j%2),-.197+j*.154],
                        [s*.167,1.507+.158*((j+1)%2),-.043+j*.154],.023,5,False)
        # A blind bore captures the end of the cross-pin in each cheek.
        turn(rail,chrome,rail.hinge.pivot,
             [(.131,0),(.131,.0195),(.124,.0195),(.124,.053),
              (.191,.053),(.196,.048),(.196,0)],s*X,12)
    for j in range(8):
        x=.164 if j%2==0 else -.164
        z=-.186+j*.19
        rail.bar(chrome,(-x,1.626,z),(x,1.626,z+.19),.018,5,False)
        if j%2==0:
            rail.bar(polished,(-.169,1.524,z),(.169,1.524,z),.021,5,False)
    for s in (-1,1):
        for z0 in (-.193, .569,1.331):
            rail.bar(polished,(s*.169,1.51,z0),(s*.169,1.664,z0),.019,5,False)

def undercarriage(a,m):
    # Rolled splash aprons behind both bumpers and a dropped cab step.
    chassis.pan(a,[(-1.447,.202,.249,.278),(-1.404,.405,.252,.275),
                   (-1.341,.594,.238,.272),(-1.213,.603,.238,.263)],r)
    chassis.pan(a,[(-.43,.396,.251,.277),(-.353,.549,.239,.278),
                   (-.063,.582,.236,.273),(.151,.493,.241,.287)])
    a.box(base,[0,.262,-.64],[.401,.062,.509])
    chassis.pan(a,[(1.295,.246,.243,.29),(1.462,.271,.249,.293),
                   (1.494,.251,.266,.304)],r)
    # The motor drives the pump by a short shaft and a reduction box.
    # Each pipe turns up beside the tank ahead of the swinging bogie.
    chassis.sump(a,[0,.218,-.934],.291,.396,.046,fins=6)
    chassis.sump(a,[0,.216,.017],.34,.344,.063,iron,fins=3)
    chassis.backbone(a,m.d,.219,.144,rivets=.032)
    a.bar(gunlight,[0,.209,-.765],[0,.209,-.124],.026,7)
    for z in (-.696,-.177):
        a.bar(bronze,[0,.21,z-.027],[0,.21,z+.027],.043,7)
    for s in (-1,1):
        x=s*.175
        a.box(iron,[x,.242,.031],[.061,.043,2.658])
        tube(a,bronze,[[s*.113,.212,.025],[x,.196,.134],[x,.195,.972],
                       [x,.232,1.076],[s*.213,.341,1.163]],.023,7)
        tube(a,gun,[[s*.226,.297,-1.152],[s*.193,.238,-1.057],
                  [s*.191,.235,-.377],[s*.24,.235,-.164],
                  [s*.24,.215,.255],[s*.237,.219,1.355]],.032,7)
        for z in (.321,.827):
            a.box(gunlight,[x,.208,z],[.089,.075,.025])
        for z in (-1.237,-.487,1.184):
            chassis.bolt(a,x,.221,z,.024,s*.719)
        # A cast rib under each running board joins it to the frame.
        a.box(iron,[s*.407,.264,-.176],[.436,.048,.047])


def alarm(m):
    a=die(m)
    subframe(a,m,.249)
    cab(a,m)
    bonnet(a,m)
    pump(a,m)
    undercarriage(a,m)
    return a
