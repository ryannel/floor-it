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
    q[:,0,2]+=.009
    q[:,-1,2]-=.015
    q[0,:,1]+=.054
    q[1,:,1]+=.025
    # True external strap hinge. The light, handle and entire window surround
    # share the stamping. The hinges sit forward of the flame artwork.
    leaf=a.leaf(side_key(s),"Cab "+side_key(s),(.485*s,.827,-.318),s*Y,1.048)
    skin(leaf,coal,q,s>0)
    jamb(leaf,coal,q if s<0 else q[:,::-1],s*X,.022)
    flames(leaf,s)
    for y in (.505,.993):
        p=np.array([s*.485,y,-.318])
        pin(a,p,Y,.011,.078)
        a.bar(chrome,[s*.434,y,-.39],p,.014,6,False)
        leaf.bar(chrome,p+s*.006*X+.023*Z,[s*.499,y,-.227],.012,6,False)
    block(leaf.inside,cinnamon,(s*.413,.784,-.024),(.041,.39,.395),.039)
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
    part=a.leaf("boot","Decklid",[0.,1.287,1.124],-X,1.115)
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
        # Close up the door aperture only at the fold. A real opening remains.
        edge0=np.vstack([q[:,0][::-1],q[0,1:],q[1:,-1]])
        skin(a,coal,[edge0,edge0-.038*s*X],s<0)
        tape=edge0-.059*s*X
        tube(a,ink,tape,.011,5)
        skin(a,slate,[rear[0],rear[0]*[.762,.911,1.]],s>0)
        seat(a,[s*.207,.616,.481],.367,.55,.473,cinnamon,mustard,False)
        # Tail lamps live on the cheeks, outside the opening.
        lamp(a,[s*m.stop[0],*m.stop[1:]],unit(Z+s*.308*X),.075,scarlet,11)
        tube(a,iron,[[s*.139,.325,1.277],[s*.159,.306,.919],
             [s*.214,.387,.479],[s*.233,.331,-.469]],.052,7)
        a.bar(chrome,[s*.268,.462,1.23],[s*.279,.457,1.447],.035,7)
    block(a,leather,[0,.434,.084],[.743,.131,.817],.057)
    block(a,ebony,[0,.741,.735],[.973,.763,.493],.089)
    block(a,leather,[0,.826,-.381],[.674,.449,.082],.044)
    block(a,iron,[0,.406,1.098],[.633,.191,.48],.086)
    a.bar(chrome,[-.325,.461,1.442],[.325,.461,1.442],.038,10)
    for s in (-1,1):
        stud(a,chrome,[s*.274,.462,1.437],Z,.049,.029,8)
    gauges(a,m,.718,.113,.044)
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
    chip(a,q[1],112,39,.0048,Y)

def engine(a,m):
    # Three ranks front-to-back, three forward mouths visible abreast.
    block(a,iron,[0,.702,-.897],[.505,.417,.712],.055)
    block(a,gunlight,[0,.944,-.912],[.465,.234,.612],.055)
    block(a,polished,[0,1.06,-.929],[.451,.087,.626],.034)
    for z in (-1.077,-.868,-.656):
        for i in (-1,0,1):
            p=np.array([.151*i,1.099,z])
            turn(a,chrome,p,[(0.,.061),(.04,.071),(.064,.056),(.096,.056),(.128,.067),(.16,.064)],Y,8 if z<-1 else 5)
            p+=Y*(.171+.023*abs(i)+.016*(z>-.95))
            turn(a,tool_red,p,[(.095,.0),(.061,.076),(-.057,.071),
                 (-.114,.078),(-.129,.077),(-.129,.063)],Z,12 if z<-1 else 8)
            if z>=-1: continue
            turn(a,pale,p,[(-.129,.063),(-.074,.042),(-.071,0.)],Z,12)
            stud(a,ink,p-.092*Z,-Z,.041,.004,9)
    for s in (-1,1):
        block(a,polished,[s*.287,.898,-.874],[.224,.246,.664],.092,rot_z(-.327*s))
        block(a,chrome,[s*.397,.918,-.861],[.059,.146,.576],.029,rot_z(-.188*s))
        tube(a,gunlight,[[s*.432,.882,-1.092],[s*.432,.886,-.621]],.011,4)
        for z in [-1.124,-.961,-.801,-.638]:
            button(a,polished,[s*.435,.93,z],s*X,.023,.013,5)
            tube(a,chrome,[[s*.199,.792,z],[s*.318,.762,z+.017],[s*.37,.691,z+.066],
                [s*.395,.616,z+.095],[s*.402,.566,z+.112]],.049,7)
            tube(a,iron,[[s*.235,1.089,z],[s*.32,1.092,z+.04],[s*.351,.97,z+.068]],.013,5)
        turn(a,chrome,[s*.407,.576,-1.051],[(0,.0),(.012,.065),(.346,.071),(.481,.068),(.524,.057)],Z,10)
        tube(a,chrome,[[s*.408,.573,-.636],[s*.431,.525,-.563],[s*.45,.373,-.511],[s*.472,.33,-.461],
              [s*.515,.324,-.374],[s*.539,.324,.081]],.059,9)
        pipe(a,[s*.539,.324,.147],.072)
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
    for x in np.linspace(-.172,.172,10):
        y=sqrt(max(0.,abs(x)-.096)*.051)
        a.bar(chrome,[x*.943,.274+y,-1.399],[x*1.04,1.047-y,-1.399],.009,6,False)
    stud(a,polished,[0,1.082,-1.363],Y,.034,.023,7)


def matchstick(m):
    a=die(m)
    subframe(a,m,.293)
    engine(a,m)
    cab(a,m)
    return a
