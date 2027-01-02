"""Matchstick. The high-shouldered little chopped coupe. Y up and nose towards -Z."""
from tracing import *
from dataclasses import replace
from coachwork import inset_grid
trace=Trace(14)
coal=worn("Black cherry","paint",3,0x231D22,.299)
orange=sw("Tangerine flame",0xEB411A,.32)
amber_flame=sw("Honey flame",0xFFAB16,.32)
pale=sw("Stack lining",0x600C04,.35,.17)
cinnamon=sw("Saddlehide",0xB5793E,.48)


def flames(a,s):
    # The orange tongues continue onto the quarter when the doors close.
    strokes=[
        [(-.42,.552,.855),(-.32,.642,.899),(-.24,.663,.891),(-.162,.668,.921),
         (-.063,.754,.971),(.025,.809,1.016),(.107,.817,1.041),
         (.193,.918,1.033),(.267,.954,1.018),(.368,.970,1.023),
         (.463,1.029,1.06),(.586,1.081,1.081)],
        [(-.241,.677,.865),(-.173,.651,.827),(-.087,.624,.787),
         (.008,.641,.761),(.103,.696,.778),(.185,.712,.827),
         (.241,.714,.859),(.312,.77,.886),(.406,.867,.903),(.486,.936,.936)],
        [(-.392,.527,.549),(-.316,.556,.606),(-.217,.555,.651),
         (-.116,.499,.634),(-.04,.494,.586),(.048,.533,.59),
         (.126,.566,.61),(.209,.558,.575),(.266,.567,.567)],
        [(-.403,.884,.968),(-.326,.842,.926),(-.244,.875,.929),
         (-.139,.962,.982),(-.004,1.008,1.008)]]
    for j,path in enumerate(strokes):
        for i,col in enumerate((orange,amber_flame)):
            if i and j:continue
            if i:path=[(-.411+(z+.411)*.521,y,y+(v-y)*.921) for z,y,v in path]
            flourish(a,col,coal,s,[[(z,y+.139*(v-y)),(z,v-.057*(v-y))] for z,y,v in path],(.396,.653),.0025+.0018*i+.00032*j)


# Matched side and rump by horizontal slice. All dimensions in the registered
# frame. The cut under the arch uses the swept inner plane of the rear tyre.
# y, front z, front half width, door seam, sill w, rear wing x, rear y, rear z, rear shut x, rear centre Z.
slices=[
 (.338,-.411,.381,.267,.475,.492,.443,1.248,.259,1.349),
 (.404,-.456,.393,.259,.504,.527,.504,1.293,.279,1.421),
 (.481,-.471,.407,.257,.518,.536,.563,1.327,.292,1.443),
 (.57,-.472,.412,.259,.537,.542,.642,1.339,.304,1.462),
 (.724,-.478,.421,.281,.553,.546,.744,1.363,.312,1.467),
 (.873,-.479,.424,.317,.563,.549,.896,1.304,.316,1.438),
 (.972,-.461,.428,.369,.566,.554,1.019,1.25,.317,1.396),
 (1.048,-.445,.429,.417,.583,.579,1.117,1.148,.324,1.338),
 (1.105,-.416,.421,.464,.594,.605,1.202,1.017,.317,1.225),
 (1.153,-.397,.417,.503,.583,.595,1.269,.911,.31,1.068)]
sectors=np.array([0.,.122,.275,.446,.559,.739,.882,1.])


def lower(s):
    door=[]
    nose=[]
    rear=[]
    trunk=[]
    for i,(y,z0,x0,z1,x1,bulge,y2,z2,w,back) in enumerate(slices):
        # Front hinge line and swept back edge of each of the two doors
        near=-.315+.023*max(0.,y-.81)
        mid=y+max(.0,.066*(1.-(y-.336)/.819))
        y0=y+.007
        u=sectors
        zs=near+(z1-near)*u
        y1=mid+.041*u
        start=x0+(.031 if i<8 else .041)
        xs=start+(x1-start)*(1.-(1.-u)**1.39)
        door.append(np.c_[s*xs,y+(mid-y)*u,zs])
        nose.append([[s*x,v,z] for x,v,z in [(x0-.089,y0,z0-.031),(x0-.042,y0,z0-.021),
             (x0,y0,z0),(start-.016,y,z0+.05),(start,y,near)]])
        zb=back-.054*w/.322
        rb=[(x1,mid,z1)]
        for t in (.14,.33,.525,.725,.897):
            x=x1+(bulge-x1)*t**.5
            z=z1+(z2-z1)*t
            rb.append((x,mid+(y2-mid)*t*t,z))
        rb.extend([(.475 if i<8 else .492,y2,z2),
            (w+.069,y2,(z2+zb)*.5+.026),(w,y2,zb)])
        rear.append([[s*x,yy,z]for x,yy,z in rb])
        trunk.append([[w*u,y2,back+(zb-back)*u*u] for u in (-1.,-.66,-.333,0.,.333,.66,1.)])
    door,nose,rear,trunk=map(np.array,(door,nose,rear,trunk))
    for q,reach in [(door,.046),(nose,.028),(rear,.055)]:
        lock=np.zeros(q.shape[:2],dtype=bool)
        lock[:,[0,-1]]=True
        q[:]=trace.form(q,"side",reach,fair=.168,tension=.112,lock=lock)
    # Reserve room for the rotating inside sidewall when the spring hits the stop.
    for q in (door,rear):
        safe=np.sqrt(((q[...,2]-.889)/.56)**2+((q[...,1]-.539)/.579)**2)
        q[...,0]=s*np.minimum(s*q[...,0],.524+.209*np.clip(safe-.987,0.,1.))
    nose[:,-1]=door[:,0]
    rear[:,0]=door[:,-1]
    tap=np.zeros(trunk.shape[:2],dtype=bool)
    tap[:,[0,-1]]=True
    trunk=trace.end(trunk,1,.031,lock=tap)
    return door,nose,rear,trunk


def door(a,s,body):
    q=body.copy()
    q[:,0,2]+=.013
    q[:,-1,2]-=.015
    q[0,:,1]+=.054
    q[1,:,1]+=.025
    # The window surround and flame artwork travel with the stamping.
    leaf=a.leaf(side_key(s),"Cab "+side_key(s),(.449*s,.827,-.307),s*Y+.016*X,1.048)
    skin(leaf,coal,q,s>0)
    jamb(leaf,coal,q if s<0 else q[:,::-1],s*X,.022)
    flames(leaf,s)
    for t in (-.082,.082):
        inset_hinge(a,leaf,t*s,.012*Z,-.013*Z+s*.009*X)
    door_card(leaf,q,s,cinnamon,(s*.413,.784,-.024),(.041,.39,.395),.039)
    block(leaf.inside,iron,(s*.381,.819,.034),(.045,.052,.203),.013)
    handles(leaf,s,[s*.47,1.082,-.16],.165)
    t=sectors
    x=.465+.093*(1.-(1.-t)**1.46)
    head=np.c_[x*s,1.464+.043*t,-.093+t*.656]
    span=[]
    for f in (0.,.214,.47,.706,1.):
        v=q[-1]*(1.-f)+head*f
        v[:,0]-=s*.016*sin(f*pi)
        v[:,2]+=(-.033+.042*t)*sin(f*pi)
        span.append(v)
    pane0=np.array(span)
    arc_glass(leaf,coal,pane0 if s<0 else pane0[:,::-1],s*X,.041,.092,.026,chrome)
    tube(leaf,slate,q[-1,:-1]-.015*Y,.008,5)
    return pane0


def bootlid(a,tail):
    # Cross-sections continue across both cheeks and the centre of the decklid.
    skin(a,coal,tail[:4])
    q=tail[3:,:].copy()
    vector=.021*Y+.024*Z
    edge0=edge(q)
    skin(a,leather,[edge0-vector*1.7,edge0])
    lip=edge0-vector*1.7
    centre=lip[:-1].mean(axis=0)
    root=lip.copy()
    root[:,2]=.992
    root[:,1]=.883+(root[:,1]-.883)*.831
    root[:,0]*=.86
    skin(a,carpet,[root,lip])
    fan(a,slate,root,np.array([0,.951,.953]),Z)
    block(a.inside,walnut,[0,.771,1.214],[.446,.132,.24],.042)
    block(a.inside,carpet,[0,.689,1.169],[.512,.035,.438],.013)
    for j in (-1,1):
        outline(a.inside,gold,[j*.138,.772,1.214],Z,Y,.25,.145,.05,.009)
    part=a.leaf("boot","Decklid",[0.,1.2661,1.0855],-X,1.115)
    for s in (-1,1):
        inset_hinge(a,part,s*.043,Z*.006-Y*.01,-Z*.007+Y*.002,radius=.00175,half=.005)
    cover=inset_grid(q,.009)
    skin(part,coal,cover)
    skin(part,coal,[edge(cover)-.61*vector,edge(cover)])
    skin(part.inside,ebony,cover-.61*vector,True)
    tube(part.inside,iron,cover[3]-.78*vector,.013,6)
    stud(part,chrome,[0,.762,1.465],Z,.029,.021,11)

def cab(a,m):
    rim=np.array([-1.,-.875,-.73,-.544,-.27,0.,.27,.544,.73,.875,1.])
    # Separate split windscreen with a swept header and continuous cowl.
    wind=[];window=[]
    for f in (0.,.213,.47,.706,1.):
        x=.431-.017*f
        y=1.156+.325*f
        z=-.437+.271*f+.005*sin(f*pi)
        wind.append(np.c_[rim*x,y-.012*rim*rim,z+.028*rim*rim])
        yb=1.269+.26*f
        zb=1.068-.121*f-.036*sin(f*pi)
        window.append(np.c_[rim*.31,yb+0.*rim,zb-.052*rim*rim])
    wind=np.array(wind)
    window=np.array(window)
    for section in (wind[:,:6],wind[:,5:]):
        arc_glass(a,coal,section[:,::-1],unit(-Z+.754*Y),.031,.052,.022,chrome)
    arc_glass(a,coal,window,unit(Z+Y*.29),.036,.051,.029,ink)
    tube(a,chrome,wind[:,5]-.002*Z,.011,7)
    for s in (-1,1):
        col=0 if s<0 else -1
        q,hood,rear,tail=lower(s)
        if s<0:
            bootlid(a,tail)
            # Fixed toe board below the split windscreen.
            front=np.array([np.c_[-rim*x,y+rim*rim*.004,z0-.031*(1.-rim**2)] for x,y,z0 in hood[:,0]*[-1,1,1]])
            skin(a,coal,front)
            skin(a,coal,[front[-1],wind[0,::-1]])
        skin(a,coal,hood,s>0)
        skin(a,coal,rear,s>0)
        flames(a,s)
        side=door(a,s,q)
        edge_a=side[:,0,:]-.046*Z
        edge_b=side[:,-1,:]+.016*Z
        # The pillars belong to the stationary body.
        low=hood[-1].copy()
        low[-1]=edge_a[0]
        low[0]=wind[0,col]
        post=[]
        for j,t in enumerate((0.,.213,.47,.706,1.)):
            u=np.array([0.,.276,.539,.793,1.])
            p=wind[j,col]+(edge_a[j]-wind[j,col])*u[:,None]
            p[:,0]+=(.019-.01*t)*s*np.sin(pi*u)
            post.append(p)
        post=np.array(post)
        skin(a,coal,post,s>0)
        skin(a,coal,[hood[-1],post[0]],s>0)
        tube(a,slate,post[:,-1]-s*.012*X,.008,5)
        shoulder=rear[-1].copy()
        shoulder[0]=edge_b[0]
        shoulder[-1]=window[0,col]
        bent=np.array([[s*x,y,z] for x,y,z in [
           (.562,1.529,.581),(.556,1.534,.629),(.549,1.531,.706),
           (.524,1.528,.773),(.492,1.529,.811),(.451,1.53,.853),
           (.41,1.53,.878),(.366,1.53,.891),(.31,1.529,.895)]])
        corner=[]
        for j,t in enumerate((0.,.213,.47,.706,1.)):
            p=shoulder*(1.-t)+bent*t
            p[:,0]-=.0135*s*sin(t*pi)
            p[:,2]-=.017*sin(t*pi)
            p[0]=edge_b[j]
            p[-1]=window[j,col]
            corner.append(p)
        corner=np.array(corner)
        skin(a,coal,corner,s>0)
        tube(a,ink,corner[:,0]-.021*s*X,.014,6)
        chip(a,corner[:,-2],199+s,10,.0046,s*X)
        # Exposed, rolled rain-gutter above the door.
        rail=np.vstack([post[-1],side[-1]+.038*Y,corner[-1,:3]])
        tube(a,coal,rail+s*.003*X+Y*.029,.013,5)
        # A continuous window channel runs behind the door, around the
        # sloping pillar and under the roof roll. Give each jamb a return.
        n=s*X
        for line,lip,depth in ((edge_a,.073*Z,.045),(edge_b,-.053*Z,.063),
                               (side[-1]+.022*Y,-.046*Y,.063)):
            skin(a,soot,[line,line-n*depth])
            skin(a,soot,[line-n*depth,line-n*depth+lip])
        for line,lip in ((q[:,0],.053*Z),(q[:,-1],-.052*Z),(q[0],.093*Y)):
            skin(a,soot,[line-n*.036,line-n*.078,line-n*.078+lip])
        # Close off the little triangular mitres where the sash meets
        # the header and the rear quarter joins the boot.
        mitre=np.array([rear[-1,0],shoulder[0],shoulder[1]])
        fan(a,coal,mitre,mitre.mean(axis=0),n)
        # Close up the door aperture only at the fold. A real opening remains.
        edge0=np.vstack([q[:,0][::-1],q[0,1:],q[1:,-1]])
        skin(a,coal,[edge0,edge0-.038*s*X],s<0)
        tape=edge0-.059*s*X
        tube(a,ink,tape,.011,5)
        # Fold the lower body in over the pan. A shallow sill leaves
        # the moving door a clear arc even with the long side pipes.
        threshold=np.vstack([hood[0,:-1],q[0],rear[0,1:]])
        return0=threshold*[.764,.919,1.]
        return0[:,2]=np.minimum(return0[:,2],1.319)
        skin(a,coal,[threshold,return0],s<0)
        skin(a,base,[threshold,return0],s>0)
        seat(a,[s*.207,.616,.481],.367,.55,.473,cinnamon,mustard,False)
        # Tail lamps live on the cheeks, outside the opening.
        bulb=np.array([s*m.stop[0],*m.stop[1:]])
        direction=unit(Z+s*.308*X)
        stud(a,coal,bulb-.117*direction,direction,.078,.094,11)
        lamp(a,bulb,direction,.075,scarlet,11)
        a.bar(chrome,[s*.268,.462,1.23],[s*.279,.457,1.447],.035,7)
    block(a,leather,[0,.434,.084],[.743,.131,.817],.057)
    block(a,ebony,[0,.741,.735],[.973,.763,.493],.089)
    block(a,leather,[0,.826,-.365],[.674,.449,.154],.044)
    # Steel toes secure the firewall and instrument binnacle to the pan.
    for s in (-1,1):
        a.box(iron,[s*.251,.552,-.365],[.066,.242,.085])
    block(a,iron,[0,.406,1.098],[.633,.191,.48],.086)
    a.bar(chrome,[-.325,.461,1.442],[.325,.461,1.442],.038,10)
    for s in (-1,1):
        stud(a,chrome,[s*.274,.462,1.437],Z,.049,.029,8)
    a.box(iron,[0,.513,.268],[.682,.059,.37])
    block(a,ebony,[0,.857,-.29],[.669,.207,.142],.028)
    gauges(a,m,.718,.158,.044)
    pedals(a,m,.499,-.19,1.12)
    # The crown is a fair loft through continuous rings, bounded by the
    # actual header, rain gutters, rear window and C pillars.
    left=np.vstack([wind[-1,5:],post[-1,1:],side[-1]+Y*.022,corner[-1],window[-1,5:-1][::-1]])
    loop=np.vstack([left,left[-2::-1]*[-1,1,1]])
    v=loop.copy()
    rows=[loop]
    for h,fx,fz in [(1.572,.969,.974),(1.618,.908,.916),(1.654,.789,.823),(1.684,.62,.657),(1.699,.39,.472),(1.707,.22,.276)]:
        row=v.copy()
        row[:,0]*=fx
        row[:,2]=.431+(v[:,2]-.431)*fz
        row[:,1]=h-.008*row[:,0]**2-.059*(row[:,2]-.446)**2
        rows.append(row)
    q=np.array(rows)
    fix=np.zeros(q.shape[:2],dtype=bool)
    fix[0]=True
    q=trace.form(q,"roof",.053,fair=.187,tension=.15,lock=fix)
    q[:,-1]=q[:,0]
    skin(a,coal,q,True)
    fan(a,coal,q[-1],np.array([0.,1.714,.411]),Y)
    roof_lining=loop-[0,.002,0]
    inner=roof_lining+[0,.061,0]
    inner[:,0]*=.736
    inner[:,2]=.431+(inner[:,2]-.431)*.746
    skin(a,leather,[roof_lining,inner])
    fan(a,leather,inner,[0,1.607,.414],-Y)
    chip(a,q[1],112,39,.0048,Y)

def induction(a):
    # A single forward-facing bug catcher. Three rolled bores share one
    # throttle shaft. The sides sweep together over the blower inlet.
    centre=np.array([0.,1.263,-1.193])
    theta=np.linspace(0,tau,17)
    cos_t,sin_t=np.cos(theta),np.sin(theta)
    unit_circle=np.c_[cos_t,sin_t,theta*0]
    for j in (-1,0,1):
        p=centre+j*.158*X
        uv=unit_circle/np.maximum(abs(cos_t),abs(sin_t))[:,None]
        outer=p+uv*[.079,.089,0]
        outside=uv[:,0]*j>.99
        corners=outside & (np.abs(uv[:,1])>.99)
        outer[corners]-=uv[corners]*[.014,.016,0]
        rim=p+.071*unit_circle-.014*Z
        bore=p+.059*unit_circle-.012*Z
        back=p+.057*unit_circle+.101*Z
        skin(a,tool_red,[rim,outer])
        skin(a,polished,[bore,rim])
        skin(a,pale,[bore,back],True)
        fan(a,pale,back,p+.109*Z,-Z)
        # Omit the interior partitions. Neighbouring lips share an edge.
        omit=(abs(uv[:,0])>.99)&(uv[:,0]*j<.99)
        rows=[outer,outer+.131*Z]
        a.grid(tool_red,rows,paint_uv(np.array(rows)),cells=~(omit[:-1]&omit[1:])[None,:])
        # Tip the bright face up towards the observer. Each disc is
        # centred on the same shaft and clears the tapered throat.
        plate_dir=rot_x(.565)[2]
        stud(a,gold,p+.043*Z,-plate_dir,.055,.005,13)
    a.bar(gunlight,centre-.248*X+.043*Z,centre+.248*X+.043*Z,.008,7)
    for s in (-1,1):
        button(a,gold,centre+s*.232*X+.043*Z,s*X,.018,.02,6)
    press(a,tool_red,[(-1.081,1.263,.237,.089,.046),(-.923,1.252,.224,.098,.061),
             (-.768,1.242,.199,.085,.062),(-.713,1.224,.166,.064,.05),
             (-.684,1.209,.136,.038,.03)],n=2)
    block(a,iron,[0,1.148,-.926],[.329,.078,.404],.019)
    # Twin-lobe case, flange and shaft from the crank pulley to the blower.
    block(a,gun,[0,.928,-.882],[.385,.127,.588],.039)
    block(a,polished,[0,.973,-.906],[.416,.032,.569],.014)
    for s in (-1,1):
        turn(a,chrome,[s*.09,1.048,-.915],
             [(-.269,0.),(-.269,.075),(-.247,.097),(.239,.097),(.263,.072),(.263,0.)],Z,11)
        for k in range(4):
            a.bar(iron,[s*.174,1.066,-1.116+.132*k],
                  [s*.174,1.066,-1.077+.132*k],.016,6)
    a.box(polished,[0,1.131,-.925],[.389,.026,.478])
    # The crank runs down the centre. The drive is on the right-hand
    # rotor of the blower, so both tangent runs lean slightly to the side.
    crank=np.array([0.,.632,-1.166])
    rotor=np.array([.09,1.048,-1.166])
    for p in (crank,rotor):
        turn(a,iron,p,[(-.035,.051),(.028,.052),(.029,.069),(.068,.069),(.07,0.)],-Z,12)
        stud(a,gunlight,p-Z*.068,-Z,.029,.008,6)
    tangent=-np.arctan2(rotor[0]-crank[0],rotor[1]-crank[1])
    path=[]
    for p,start in [(rotor,tangent),(crank,tangent+pi)]:
        for t in np.linspace(start,start+pi,8):
            path.append(p+[.07*cos(t),.07*sin(t),-.029])
    path=np.array(path+path[:1])
    skin(a,ink,[path-.039*Z,path])


def engine(a,m):
    # Eight cylinders in two angled banks, feeding four branches per
    # collector. The crankcase is carried between the chassis rails.
    block(a,iron,[0,.65,-.865],[.403,.365,.601],.066)
    block(a,gun,[0,.466,-.865],[.314,.121,.557],.047)
    induction(a)
    # Distributor at the firewall, with a lead to every plug boot.
    turn(a,rim_black,[0,.854,-.552],[(0,.044),(.135,.046),(.151,.071),
         (.193,.071),(.208,.055),(.209,0.)],Y,10)
    for s in (-1,1):
        up=np.array([s*.544,.839,0.])
        out=np.array([s*.839,-.544,0.])
        angle=np.array([out*s,up,Z])
        head=np.array([s*.233,.841,-.87])
        block(a,gun,head-up*.166,[.237,.282,.648],.032,angle)
        block(a,chassis.zinc,head,[.257,.137,.663],.027,angle)
        block(a,polished,head+up*.096,[.249,.055,.695],.024,angle)
        lid=head+up*.155
        block(a,chrome,lid,[.204,.112,.664],.051,angle)
        for t in [-.043,0.,.043]:
            a.bar(iron,lid+up*.056+out*t-Z*.264,lid+up*.056+out*t+Z*.264,.008,5,False)
        for t in (-1,1):
            stud(a,brass,lid+up*.049+Z*t*.286,up,.016,.017,6)
        for i,z in enumerate([-1.112,-.951,-.789,-.628]):
            plug=head+out*.119+up*.088+Z*(z-head[2])
            stud(a,ink,plug,out,.021,.034,7)
            # Route the leads around the blower, through a four-way
            # separator on each bank and out to the individual boots.
            origin=np.array([s*(.021+.011*i),1.055,-.594+.023*i])
            x=.248+.029*i
            y=1.124-.005*i
            path=[origin,origin+[s*.024,.037,0],
                [s*.138,1.132,-.601+.024*i],[s*(x-.027),y+.009,-.604+.022*i],
                [s*x,y,-.619+.018*i]]
            # The last plug is beside the distributor. Go straight over
            # the end of the cover instead of doubling back to the clips.
            if i<3:
                path.append([s*x,y-.006,z+.086])
            path.extend([[s*(x+.035),y-.014,z+.036],[s*.39,1.078,z],
                         [s*.431,1.027,z],[s*.446,.954,z],
                         [s*.43,.896,z],plug+out*.029])
            wire_path=np.array(path)
            # Ease the bend over each valve cover.
            curve=np.stack([.75*wire_path[:-1]+.25*wire_path[1:],
                            .25*wire_path[:-1]+.75*wire_path[1:]],axis=1)
            curve[[0,-1],[0,1]]=wire_path[[0,-1]]
            tube(a,wire,curve.reshape(-1,3),.009,5)
            tube(a,chrome,[[s*.239,.789,z],[s*.318,.759,z],[s*.37,.691,z+.026],
                [s*.395,.616,z+.069],[s*.405,.566,z+.079]],.044,8)
        for i in [0,1]:
            hold=np.array([s*(.277-.014*i),1.104,-.666-.155*i])
            a.box(iron,hold,[.093-i*.029,.02,.026])
            a.bar(iron,hold-.059*Y,hold,.008,5)
        turn(a,chrome,[s*.407,.576,-1.091],[(0,.0),(.012,.065),(.346,.071),(.53,.068),(.566,.057),(.566,0.)],Z,11)
        tube(a,chrome,[[s*.408,.573,-.636],[s*.431,.525,-.563],[s*.45,.373,-.511],[s*.472,.33,-.461],
              [s*.515,.308,-.374],[s*.539,.303,-.227],[s*.539,.302,.066],
              [s*.493,.291,.154],[s*.361,.27,.25],[s*.228,.265,.368],
              [s*.213,.271,.617],[s*.19,.279,.984],[s*.139,.326,1.231]],.055,9)
        a.bar(chrome,[s*.539,.302,-.238],[s*.539,.302,.069],.067,10)
        p=np.array([s*m.head[0],*m.head[1:]])
        lamp_flute(a,p,-Z,.113,False,11)
        a.bar(chrome,[s*.197,.424,-1.308],p+.038*Z,.026,7)
    # Rounded, punched radiator cowl with a separate grille.
    rings=[]
    for z,w,h,r0 in [(-1.246,.44,.74,.074),(-1.329,.51,.846,.132),
                     (-1.39,.492,.851,.141),(-1.414,.455,.823,.139),
                     (-1.42,.403,.76,.116),(-1.379,.378,.746,.104)]:
        p=ring((0,.663,z),X,Y,w,h,r0,3)
        p[:,0]*=1.+.118*(p[:,1]-.621)
        rings.append(p)
    skin(a,chrome,rings,True)
    fan(a,ink,rings[-1],np.array([0.,.665,-1.379]),-Z)
    fan(a,gun,rings[0],[0.,.665,-1.246],Z)
    # Top and bottom water hoses pass to the left of the drive belt.
    for y,h in ((.927,.857),(.445,.567)):
        tube(a,ink,[[-.126,y,-1.264],[-.126,y,-1.214],[-.126,h,-1.172],
                    [-.126,h,-1.098]],.037,8)
    for x in np.linspace(-.172,.172,10):
        y=sqrt(max(0.,abs(x)-.096)*.051)
        a.bar(chrome,[x*.943,.262+y,-1.399],[x*1.04,1.06-y,-1.399],.009,6,False)
    stud(a,polished,[0,1.082,-1.363],Y,.034,.023,7)


def frame(a,m):
    # Pressed floor follows the widening body, the kick-up between the
    # big slicks, then the end of the chassis just above the bumper.
    chassis.pan(a,[(-.493,.32,.298,.324),(-.414,.386,.293,.314),
         (-.301,.397,.29,.318),(.038,.426,.292,.335),(.289,.439,.294,.347),
         (.594,.502,.302,.394),(.98,.492,.302,.413),(1.242,.474,.339,.418),
         (1.289,.427,.364,.417),(1.341,.278,.388,.429)],flange=.035)
    chassis.backbone(a,m.d,.249,.142,rivets=.035)
    chassis.sump(a,[0,.246,-.837],.249,.431,.058,fins=6)
    chassis.sump(a,[0,.243,.553],.219,.334,.036,iron,fins=3)
    chassis.flutes(a,.248,.007,.737,.055,count=1,metal=chassis.zinc)
    for s in (-1,1):
        x=s*.175
        # Box rails tie the shell, front spring seat and motor mounts
        # together. No visible shafts terminate in empty space.
        a.box(gun,[x,.336,-.676],[.073,.092,1.257])
        for z in (-1.096,-.655):
            a.bar(iron,[x,.363,z],[s*.119,.487,z],.05,7)
            chassis.bolt(a,x,.29,z,.026)
        a.bar(iron,[x,.362,-.932],[s*.214,.548,-.695],.041,7)
        a.box(iron,[s*.368,.304,.883],[.067,.044,.753])
        for z in (.551,1.135):
            chassis.bolt(a,s*.369,.281,z,.025)
        # Run the long side pipes into twin silencers and the rear tips.
        chassis.sump(a,[s*.209,.29,.594],.151,.411,.069)
        a.box(gun,[s*.209,.251,.63],[.155,.076,.031])
        a.box(gun,[s*.371,.338,.886],[.083,.076,.769])


def matchstick(m):
    a=die(m)
    subframe(a,m,.293)
    frame(a,m)
    engine(a,m)
    cab(a,m)
    return a
