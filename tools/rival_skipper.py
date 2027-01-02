"""Skipper. Continuous, rolled dune buggy arches swept from the measured master."""
from tracing import *
from dataclasses import replace

r=Trace(6)
lagoon=worn("Surf blue","paint",0,0x2389AD,.299)
honey=sw("Honey vinyl",0xCE7629,.4)
wheat=sw("Seat piping",0xF5BA68,.495)


def fender(a,m,s,rear):
    axle=m.d.b if rear else m.d.f
    # z, crown y, outside width, depth inboard of the edge, inner edge x and y.
    stations=([
       (.182,.835,.759,.201,.557,.816),(.247,.917,.797,.239,.55,.845),
       (.326,1.022,.872,.288,.539,.946),(.414,1.102,.928,.313,.512,1.052),
       (.505,1.151,.976,.322,.492,1.082),(.616,1.18,.997,.311,.464,1.127),
       (.722,1.189,.996,.295,.441,1.121),(.827,1.178,.978,.295,.408,1.072),
       (.93,1.145,.932,.283,.364,1.038),(1.04,1.097,.888,.271,.348,.975),
       (1.13,1.023,.827,.259,.367,.89),(1.204,.967,.767,.235,.391,.842),
       (1.271,.87,.68,.197,.409,.79),(1.314,.792,.601,.142,.437,.756)]
        if rear else [
       (-1.271,.771,.616,.178,.234,.76),(-1.203,.853,.693,.222,.266,.86),
       (-1.142,.912,.78,.228,.292,.903),(-1.061,.958,.837,.264,.337,.942),
       (-.978,.994,.885,.286,.391,.996),(-.887,1.021,.916,.303,.419,1.021),
       (-.778,1.049,.942,.294,.441,1.035),(-.651,1.05,.945,.263,.479,1.07),
       (-.555,1.034,.936,.241,.518,1.069),(-.457,1.006,.921,.226,.544,1.066),
       (-.378,.965,.889,.224,.563,1.033),(-.322,.909,.863,.212,.585,.914),
       (-.239,.85,.82,.196,.579,.831),(-.186,.832,.777,.184,.582,.823)])
    rows=[]
    for z,peak,outer,h,start,inside in stations:
        w=outer-start
        # The tyre sweeps a cylinder wider at steering lock. Hold the lip
        # clear at maximum bump. The upper cheek can still follow the scan.
        radius=m.d.radius(2 if rear else 0)
        delta=(z-axle)/(.453 if rear else .484)
        floor=radius+m.d.up+radius*sqrt(max(0.,1.-delta*delta))+.024
        rim=max(.562 if rear else .54,floor)
        rim=max(rim,peak-.347)
        if rear:outer-=.028 if z<.97 else .009
        if not rear and z>-.552:outer+=.016
        w=outer-start
        pts=[(start,inside),(start+w*.163,inside*.38+peak*.62),
            (start+w*.387,peak-.015),(start+w*.572,peak),(start+w*.761,peak-.016),
            (start+w*.917,peak-.055),(outer-.014,peak*.47+rim*.53),
            (outer-.052,rim+.01),(outer-.099,rim+.017)]
        rows.append([[s*x,y,z] for x,y in pts])
    q=np.array(rows)
    mask=np.zeros(q.shape[:2],dtype=bool)
    mask[:,[0,-3,-2,-1]]=True
    q=r.form(q,"roof",.055,lock=mask,tension=.054,fair=.26)
    q[:,-4,1]=np.maximum(q[:,-4,1],q[:,-3,1]+.014)
    skin(a,lagoon,q,s>0)
    # Interior follows the crown into the body. Under the roll it is dark.
    inner=q[:,0,:].copy()
    inner[:,0]=s*.535
    inner[:,1]=q[:,-1,1]-.001
    inner[:,1]+=np.maximum(0.,(abs(inner[:,2])-.978)*.096)
    skin(a,base,[q[:,-1],inner],s<0)
    curtain=inner.copy()
    # Continue the rear tubs down behind the bucket sides to the floor.
    curtain[:,0]=s*(.533 if rear else .455)
    curtain[:,1]=.541
    skin(a,base,[curtain,inner],s>0)
    skin(a,base,[curtain,curtain-s*.163*X-Y*.06],s<0)
    inner[:,1]=np.minimum(inner[:,1],q[:,0,1]-.027)
    skin(a,lagoon,[inner,q[:,0]],s<0)
    cover=q[:,-3].copy()
    cover[:,0]=q[:,-2,0]+s*.005
    cover[:,1]=q[:,-2,1]+.007
    tube(a,lagoon,cover,.016,4)
    for i,sign in [(0,-1),(-1,1)]:
        row=q[i]
        end=row.copy()
        end[:,1]=np.linspace(.619,.562,len(row))
        end[:,2]+=sign*.024
        end[:,0]=s*np.linspace(.341,.584,len(row))
        if abs(row[0,2])<1.:
            end[:,0]=s*np.linspace(.522,.661,len(row))
            end[:,1]=np.linspace(.554,.498,len(row))
        skin(a,lagoon,[row,end],s!=sign)
    chip(a,q[:,5],499+s+43*int(rear),15,.006,Y)
    return q


def shell(a,m):
    for s in (-1,1):
        nose=fender(a,m,s,False)
        tail=fender(a,m,s,True)
        # A low step with a glint of worn chrome where feet scuff it.
        cut=nose[-1]
        bottom=tail[0]
        q=[cut]
        for z,peak,w in [(-.153,.81,.772),(-.076,.80,.752),(.044,.806,.749),
                         (.136,.814,.714)]:
            v=(z+.186)/.368
            line=(1.-v)*cut+v*bottom
            line[:,1]+=peak-line[:,1].max()
            line[:,0]*=w/max(s*line[:,0])
            q.append(line)
        q=np.array([*q,bottom])
        skin(a,lagoon,q,s>0)
        stations=[]
        for z,top,foot in [(-.289,-.204,.525),(-.19,-.16,.452),(-.05,-.05,.454),
                           (.128,.103,.461),(.21,.158,.481),(.289,.187,.546)]:
            row=[]
            for x,t in ((.581,0.),(.678,.087),(.702,.301),(.721,.741),(.736,.935),(.724,1.)):
                row.append([s*x,foot*(1-t)+(.782+.04*(z+.05)**2)*t,z*(1-t)+top*t])
            stations.append(row)
        wall=r.form(np.array(stations),"side",.024)
        # The folded sill faces out on the body and down under the step.
        skin(a,lagoon,wall,s<0)
        skin(a,base,[wall[:,0],wall[:,0]-.139*s*X+.038*Y],s<0)
        skin(a,lagoon,[wall[:,-1],q[:,-1]],s>0)
        for i,t in [(0,-1),(-1,1)]:
            # Keep the seam inside the chord between the sill and its lip.
            fan(a,lagoon,wall[i],wall[i].mean(axis=0)-s*.015*X,t*Z)
        tube(a,chrome,[[s*.694,y,z] for z,y in [(-.284,.555),(-.162,.491),(.115,.496),(.226,.556)]],.018,6)
        inner=q[:,0]
        base0=inner.copy()
        base0[:,1]=.521
        skin(a,saddle,[base0,inner],s<0)
    block(a,carpet,[0,.593,.033],[1.201,.092,.567],.044)
    block(a,base,[0,.493,.012],[1.036,.086,.467],.036)
    press(a,gun,[(-1.26,.46,.184,.071,.047),(-.88,.45,.369,.109,.066),
                 (-.37,.517,.433,.076,.048),(.359,.521,.431,.073,.041),
                 (.755,.466,.406,.112,.049),(1.21,.484,.359,.056,.043)],n=2)
    # Close the rear apron where the spare is mounted.
    oval(a,lagoon,[0,.807,1.109],[.616,.242,.208],n=10,t=4)
    # Curved rear apron blending back into the larger arches.
    press(a,lagoon,[(.487,.825,.44,.173,.086),(.618,.927,.503,.21,.115),
        (.819,.863,.542,.229,.105),(1.078,.795,.569,.203,.127),
        (1.216,.768,.555,.178,.107),(1.241,.743,.522,.136,.092),
        (1.259,.728,.456,.101,.094)],n=3)


def nose(a):
    rows=[(-1.318,.214,.716),(-1.299,.231,.797),(-1.225,.285,.875),
          (-1.161,.326,.939),(-1.073,.367,1.0),(-.959,.405,1.065),
          (-.833,.461,1.123),(-.701,.507,1.156),(-.572,.561,1.172),
          (-.52,.598,1.178),(-.443,.608,1.164)]
    u=np.array([1.,.876,.762,.682,.071,0.,-.071,-.682,-.762,-.876,-1.])
    q=np.array([np.c_[u*w,h-.075*u*u,z+.022*u*u] for z,w,h in rows])
    q=r.form(q,"roof",.043,confidence=.84)
    bay=q[3:-1,1:-1]
    mask=np.ones((len(q)-1,len(q[0])-1),bool)
    mask[3:-1,1:-1]=False
    a.grid(lagoon,q,paint_uv(q),cells=mask)
    # Fold in the tray below the opening to make room for the inner
    # shoulder at full lock and full bump. Keep the lid and seals intact.
    well(a,edge(bay),-Y*.034,.582,floor_width=.706)
    block(a.inside,carton,(0,.721,-.766),(.421,.212,.306),.062)
    for x in (-.123,.123):
        outline(a.inside,twine,(x,.721,-.766),Z,Y,.317,.231,.057,.014)
    block(a.inside,walnut,(0,.597,-.842),(.498,.042,.493))
    lid0=lid(a,lagoon,bay,(0,.9465,-1.1577),-X,61,striped=True)
    for s in (-1,1):
        inset_hinge(a,lid0,s*.025,Z*.008,radius=.0018)
        start=q[:4,3:5] if s==1 else q[:4,-5:-3]
        skin(a,porcelain,start-Z*.003+Y*.002)
        p=q[:,0 if s==1 else -1]
        sk=np.array([p,p+s*.041*X-.044*Y,p*[.837,1.,1.]+s*X*.033-.186*Y])
        skin(a,lagoon,sk,s>0)
        point=bay[-1,1 if s==1 else -2]
        stud(lid0,chrome,point-Y*.014-Z*.037,Y,.016,.031,7)
    press(a,lagoon,[(-1.285,.649,.262,.111,.074),(-1.181,.664,.343,.142,.092),
                (-.873,.738,.427,.226,.142),(-.442,.766,.496,.248,.084)],n=2)
    block(a,lagoon,[0,.835,-.459],[1.112,.557,.142],.078)

def occupants(a,m):
    gauges(a,m,1.024,.131,.066)
    pedals(a,m,.639,-.206,1.19)
    for s in (-1,1):
        p=np.array([.297*s,.759,.349])
        block(a,leather,p-.15*Y-.19*Z,[.29,.151,.366],.029)
        seat(a,p,.42,.611,.509,honey,wheat,False)
        # Rolled bolsters on both sides, the seat follows the hoop's rake.
        back=rot_x(.24)
        for t in (-1,1):
            v=p+t*.168*X
            rounded(a,honey,v-.202*Z+Y*.049,(.104,.154,.487),.049,None,1)
            rounded(a,honey,v+back[1]*.304,(.108,.589,.182),.05,back,1)
        block(a,ruby,[s*.058,.803,.132],[.061,.081,.088],.021)
    tube(a,iron,[[0,.608,-.119],[0,.741,-.095],[0,.803,-.047]],.019,7)
    button(a,walnut,[0,.788,-.047],Y,.041,.067,10)
    # Split safety windscreen, its own pressed surround and the twin glass panes.
    for s in (-1,1):
        p=np.array([[0,1.184,-.494],[s*.646,1.097,-.487],[s*.566,1.528,-.266],[0,1.576,-.258]])
        front_glass(a,chrome,p if s<0 else p[[1,0,3,2]],unit(-Z+Y*.52),.029,.05)
        tube(a,chrome,p[1:3],.035,8)
        stud(a,chrome,p[1]-.043*Y,Y,.05,.077,8)
        tube(a,chrome,[p[2],p[3]],.026,7)
    hoop(a,chrome,np.array([0,1.054,.593]),X,unit(Y+.153*Z),.31,.565,.757,.059,10)
    for s in (-1,1):
        tube(a,chrome,[[s*.558,1.49,.665],[s*.528,1.073,.82]],.034,7)
        stud(a,gunlight,[s*.561,1.092,.606],Y,.071,.047,10)


def skipper(m):
    a=die(m)
    shell(a,m)
    subframe(a,m,.428)
    # Corrugated skid under the nose, central floor and twin heat guards.
    chassis.sump(a,[0,.366,-.81],.462,.548,.051,chassis.zinc,fins=5)
    chassis.backbone(a,m.d,.377,.244)
    chassis.flutes(a,.38,0,.997,.068,count=3,metal=chassis.zinc)
    chassis.sump(a,[0,.364,.744],.426,.486,.054,iron,fins=4)
    chassis.pan(a,[(-1.322,.242,.446,.483),(-1.273,.329,.396,.437),
                   (-1.132,.368,.376,.423)])
    for s in (-1,1):
        a.bar(chrome,[s*.307,.406,-.77],[s*.282,.447,-.194],.028,7)
        tube(a,iron,[[s*.113,.352,.889],[s*.111,.34,1.061],
                     [s*.106,.362,1.232]],.042,8)
    nose(a)
    occupants(a,m)
    for s in (-1,1):
        p=np.array([s*m.head[0],*m.head[1:]])
        turn(a,lagoon,p,[(-.337,0.),(-.311,.092),(-.216,.143),(-.136,.174),
                         (-.055,.165),(-.012,.149)],-Z,16)
        lamp_flute(a,p,-Z,.146,False,15)
        turn(a,brass,p,[(.008,.124),(.013,.118),(.006,.111)],-Z,15)
        lamp_flute(a,[s*.194,.628,-1.36],-Z,.101,True,12)
        p=np.array([s*m.stop[0],*m.stop[1:]])
        turn(a,lagoon,p,[(-.218,.069),(-.102,.123),(-.048,.116),(-.018,.092)],Z,14)
        lamp(a,p,Z,.085,scarlet,13)
        for z in (-1,1):
            a.bar(iron,[s*.318,.446,z*1.092],[s*.343,.507,z*1.321],.04,7)
    for end,height,z,curve,radius in [(.499,.467,-1.371,.188,.064),(.556,.543,1.319,-.167,.061)]:
        path=[(x,height,z+curve*x*x) for x in np.linspace(-end,end,8)]
        tube(a,chrome,path,radius,9)
        for i,s in [(0,-1),(-1,1)]:
            turn(a,chrome,np.array(path[i]),[(-.013,.89*radius),(.002,radius),
                (.041,.806*radius),(.057,0.)],unit(X*s+Z*2*end*curve),9)
    hoop(a,chrome,np.array([0,.482,-1.325]),X,Y,.151,.395,.283,.031,7)
    # The spare is the same working wheel, even underneath its retaining cap.
    axis=rot_y(-pi*.5)@rot_x(-.102)
    mount=np.array([0,1.206,1.117])
    a.join(m.tyre(),mount,axis*1.065)
    for s in (-1,1):
        a.bar(chrome,[s*.293,.971,.702],mount-.245*axis[0],.033,7,False)
    a.bar(gun,mount-axis[0]*.354,mount+axis[0]*.21,.048,9)
    button(a,gunlight,mount+axis[0]*.209,axis[0],.078,.031,11)
    return a
