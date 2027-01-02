"""Blue Streak, cut to the Tripo master at the sills, wings, decks and canopy."""
from tracing import *
from thrum_pipeline.asset.fabrication.profile import bend

blue=worn("Works cobalt","paint",0,0x09398A,.27)
golden=worn("Lightning","paint",1,0xFFC313,.299)
black=sw("Black chrome",0x1B1A22,.261,.622)
glass_rib=sw("Lens mould",0xDBC490,.28,.429)
inkline=sw("Seam",0x0C131C,.47)
plate=label("27",0x151219,0xF5DCAE,192,False,.054,.0,.032)
r=Trace(19)
A=-.396
B=.226
C=.841

def waist(z):
    return cubic([-1.38,-1.23,-.893,-.451,-.28,.404,.847,1.218,1.439],
                 [.64,.701,.758,.795,.795,.811,.825,.81,.765],z)

def roof(z):
    return cubic([-.115,-.026,.218,.534,.646,.787],[1.174,1.218,1.242,1.236,1.223,1.16],z)

def roofwidth(z):
    return cubic([-.128,-.06,.105,.485,.657,.791],[.324,.392,.413,.411,.398,.345],z)

def shoulder(z):
    return cubic([-1.38,-1.22,-.932,-.5,-.35,.526,.942,1.27,1.433],
                [.457,.536,.563,.569,.574,.57,.566,.544,.497],z)

def canopy(a):
    rows=np.array([-.112,-.071,-.034,.037,.14,.303,.485,.568,.651,.723,.78])
    q=[]
    for z in rows:
        dy=roof(z)
        q.append([[u*roofwidth(z),dy-.051*u*u-.016*u**8,z] for u in
                  (1.,.945,.84,.69,.452,.0,-.452,-.69,-.84,-.945,-1.)])
    q=r.form(q,"roof",.043,fair=1.33,tension=.35,confidence=.5)
    # The return of the roof spans the upper weatherstrips. The unpainted
    # edge under the rain gutter must stay above either door's swept arc.
    lower=cubic([-.112,-.071,.04,.32,.6,.709,.78],[1.14,1.165,1.178,1.18,1.178,1.168,1.139],rows)
    for i in [0,-1]:
        q[:,i,1]=lower
    for i in [1,-2]:
        q[:,i,1]=lower+.019
    for i in [2,-3]:
        q[:,i,1]=np.maximum(q[:,i,1],lower+.031)
    skin(a,blue,q)
    skin(a.inside,leather,q-.027*Y,True)
    skin(a,blue,[edge(q)-Y*.027,edge(q)])
    # No rectangular backing to the bolt. The enamel follows the pressed crown.
    stroke=np.array([[[-.099,-.078],[.084,.352],[-.054,.302]],
                    [[-.102,.235],[.034,.292],[.132,.689]]])
    Transfer(stroke*[1.,-1.],u=X,v=-Z,depth=(1.143,1.265)).apply(a,golden,where=lambda mat:mat==blue,lift=.0027)
    for s in (-1,1):
        rail=q[:,0 if s==1 else -1]
        drip=rail.copy()
        drip[:,0]+=s*.024
        drip[:,1]-=.022
        skin(a,blue,[rail,drip],s>0)
        skin(a,inkline,[drip,rail-Y*.027],s>0)
        bottom=rail[2:-2].copy()
        bottom[:,0]=s*.384
        bottom[:,1]=1.121
        skin(a,black,[bottom,drip[2:-2]],s<0)
        tube(a,blue,drip,.008,5)
    return q

def endglass(a,top,front):
    # The sloping windscreen and the smaller rear screen wrap around onto the A/C posts.
    s=-1 if front else 1
    edge0=[]
    for u in np.linspace(-1.,1.,11):
        z=(-.481+.072*u*u) if front else (1.117-.103*u*u)
        edge0.append([s*.505*u, (.858 if front else .896)-.027*u*u,z])
    q=np.array(edge0)
    if front:cap0=top[0]
    else:cap0=top[-1,::-1]
    uv=[0.,.39,.76,.95,1.]
    row=np.array([q*(1-t)+cap0*t+(s*Z+Y)*.011*sin(pi*t) for t in uv])
    arc_glass(a,blue,row,unit(s*Z+Y*1.27),.019,.05,.024,inkline)
    for sign,ix in [(-1,0),(1,-1)]:
        near=row[:,ix]
        # The pillar follows the swept edge of the glass, including the
        # radius along the top of the C-pillar. No glazing is bisected.
        zz=[-.419,-.274,-.141,-.063,.008] if front else [.87,.816,.735,.669,.631]
        far=np.array([[s*sign*(.552*(1-t)+.417*t+.006*sin(t*pi)),
                 (1.-t)*(.787 if front else .819)+t*1.14,z] for t,z in zip(uv,zz)])
        skin(a,blue,[near,far],sign>0)
        tube(a,blue,far,.011,5)
        tube(a,inkline,near+.003*Y,.008,4)
        skin(a,leather,[near-s*sign*.017*X,far-s*sign*.017*X],sign<0)
        # A flush window closes against the sloping return on the
        # A/C post. Keep the seal inboard of the door's swept corner.
        n=s*sign*X
        rebate=far-.085*n
        skin(a,soot,[far,rebate,rebate-s*.091*Z])
        high=top[:,0 if s*sign>0 else -1]
        seg=(high[:4] if front else high[-4:][::-1])
        fan(a,blue,np.array([*seg,far[-1],near[-1]]),.55*far[-1]+.45*near[-1],s*sign*X)
        base0=np.array([s*sign*(.58 if front else .568),.791 if front else .822,-.41 if front else .875])
        base1=np.array([s*sign*(.57 if front else .554),.792 if front else .816,-.49 if front else 1.073])
        skin(a,blue,[[base0,base1],[far[0],near[0]]],sign<0)
    return q

def windowed(part,s,panel,j):
    # Upper reveal rounds over onto a pressed roof. These are the outlines of
    # whole pieces of glass. Neither the number plate nor pillars bisect them.
    z0=panel[-1,0,2]
    z1=panel[-1,-1,2]
    values=([(.0,z0,z1),(.39,-.224,.209),(.76,-.092,.216),(.95,-.015,.222),(1.,.051,.223)] if j==0 else
        [(.0,z0,z1),(.39,.244,.78),(.76,.252,.699),(.95,.254,.633),(1.,.257,.567)])
    strip=[]
    for f,lo,hi in values:
        row=[]
        for t in [0.,.17,.529,.846,1.]:
            z=lo+(hi-lo)*t
            x=(1.-f)*shoulder(z)+f*.429+.009*sin(f*pi)
            level=(1.-f)*waist(z)+f*(1.136-.008*(2*t-1)**2)
            row.append([s*x,level,z])
        strip.append(row)
    q=np.array(strip)
    if s>0:q=q[:,::-1]
    arc_glass(part,black,q,unit(s*X+Y*.329),.022,.052,.021,inkline)
    tube(part,black,q[-1],.008,5)

def bodywidth(z,y):
    # A shallow feature line catches the sunlight just below the check number.
    base=cubic([-.416,-.21,.19,.624,.899,1.219,1.381],[.638,.639,.645,.657,.681,.651,.62],z)
    dx=np.interp(y,[.145,.254,.319,.483,.654,.725,.813],[.026,.018,.012,.0,.004,.021,.072])
    return base-dx

def panel(a,s,base,*,fixed=False):
    zs=np.array([p[2] for p in base])
    y0=np.array([p[1] for p in base])
    heights=waist(zs)
    q=[]
    for t in [0.,.242,.527,.741,.896,1.]:
        yy=y0+(heights-y0)*t
        if not fixed:
            yy=(1.-t)*y0+t*heights
        xs=bodywidth(zs,yy)
        x0=np.array([p[0] for p in base])*s
        xs=xs+(1.-t)**4*(x0-bodywidth(zs,y0))
        q.append(np.c_[s*xs,yy,zs])
    q=np.array(q)
    q[-1,:,0]=s*shoulder(zs)
    mask=np.zeros(q.shape[:2],dtype=bool)
    mask[[0,-1]]=True
    q=r.form(q,"side",.031,fair=.092,lock=mask)
    skin(a,blue,q,s>0)
    if not fixed:jamb(a,blue,q if s<0 else q[:,::-1],s*X,.017)
    return q

def arch_roll(a,m,s,z0):
    # Keep a generous real wheel opening under a relatively thin painted flare.
    t=np.linspace(0.,pi,17)
    direction=np.c_[t*0,np.sin(t),-np.cos(t)]
    def arc(radius,w):
        curve=[0.,m.d.r,z0]+radius*direction
        curve[:,0]=s*(w+.006*np.sin(t)+.008*np.cos(t)**2)
        return curve
    y0=m.d.r
    arc0=arc(.333,.628)
    arc1=arc(.333,.678 if z0>0 else .701)
    arc2=arc(.345,.683 if z0>0 else .707)
    arc3=arc(.366,.675 if z0>0 else .691)
    arc4=arc(.376,.656 if z0>0 else .672)
    for q in (arc1,arc2,arc3,arc4):
        # The flare rolls back into the waist at either end.
        q[:,0]-=s*.024*np.cos(t)**4
    q=r.form([arc1,arc2,arc3,arc4],"side",.024)
    arc1,arc2,arc3,arc4=q
    skin(a,blue,q,s>0)
    skin(a,black,[arc0,arc1],s>0)
    wheelhouse(a,m.d,s,z0,arc0,.201,depth=.237,top=.695,trim=carpet)
    for i,sign in [(0,-1),(-1,1)]:
        curved=q[:,i]
        tail=curved.copy()
        tail[:,1]=.196 if (z0>0)==(sign==1) else .18
        skin(a,blue,[curved,tail],s*sign<0)
        # Flexible red mudguard just behind the tread.
    flap_z=z0+.367
    block(a,wire,[s*.589,.212,flap_z],[.206,.291,.025],.013,rot_x(-.135))
    chip(a,arc2,428+s,14,.005,s*X)
    return arc4

def graphics(leaf,s,j):
    if j==0:
        u0,u1=sorted((-.242*-s,.104*-s))
        tag=Transfer([[[u0,.369],[u0,.691],[u1,.691]],[[u0,.369],[u1,.691],[u1,.369]]],
                 u=-s*Z,v=Y,depth=(.568,.698))
        tag.apply(leaf,plate,where=lambda mat:mat==blue,lift=.003,flip_v=True)
    # Three hooked tips. Their discontinuities line up on the shut doors.
    for tri in [[(.069,.307),(.362,.509),(.685,.524)],[(.356,.497),(.674,.535),(.841,.653)],
               [(.279,.539),(.626,.508),(.845,.633)],[(.37,.614),(.85,.76),(1.331,.803)],
               [(.395,.613),(.683,.6),(.953,.743)]]:
        strip_print(leaf,golden,blue,tri,[[0,1,2]],s,.0047,(.52,.724))

def doors(a,m,s):
    front=arch_roll(a,m,s,m.d.f)
    rear=arch_roll(a,m,s,m.d.b)
    # The gap behind each door remains dark as the adjoining panel opens.
    zf=front[-1,2]
    zr=rear[0,2]
    for z,lo in [(A-.016,.278),(B,.264),(C+.023,.681)]:
        a.box(black,[.505*s,(lo+.768)*.5,z],[.051,.755-lo,.018])
    tube(a,inkline,[[s*.504,.747,B],[s*.374,1.153,B+.01]],.023,6)
    for j in (0,1):
        near=(A if j==0 else B)+.009
        far=(B if j==0 else C)-.007
        bot=[[s*.618,.276,near],[s*.622,.271,near+.039]]
        if j==1:
            bot.append([s*.625,.271,zr-.027])
            for x,y,z in rear:
                if z>=far-.007:break
                bot.append([x,y+.018,z-.012])
            bot.append([s*.646,np.interp(far,rear[:,2],rear[:,1])+.015,far])
        else:
            bot.extend([[.626*s,.27,z] for z in (-.123,far-.038,far)])
        part=a.leaf(('rear_' if j else '')+side_key(s),('Rear ' if j else 'Front ')+side_key(s),
                    [s*.630,.519,near-.008],s*Y,np.deg2rad(63 if j==0 else 56))
        q=panel(part,s,bot)
        if j==1:
            shut=q[:,-1]-.108*s*X
            skin(a,soot,[shut-.029*Z,shut+.061*Z])
        graphics(part,s,j)
        windowed(part,s,q,j)
        # Recessed plastic handles, keyed on both doors.
        handle=(.135 if j==0 else .701)
        x=.628 if j==0 else .617
        p=[s*x,.709 if not j else .724,handle]
        badge(part,inkline,p,-s*Z,Y,.129,.048,.021,.015)
        block(part,blue,np.array(p)+s*X*.019+Y*.006,[.028,.026,.109],.012)
        if not j:
            # The blue mirror shell is attached to the front glazing.
            p=np.array([s*.699,.889,-.276])
            tube(part,black,[[s*.552,.8,-.321],[s*.587,.857,-.277],p],.023,7)
            block(part,blue,p,[.146,.118,.139],.051,rot_y(s*-.099))
            badge(part,inkline,p+Z*.061,X,Y,.118,.085,.023,.01)
        # Reach the recessed A/B post through the gap between the doors.
        for t in (-.069,.069):
            inset_hinge(a,part,t,Z*.012,-s*X*.116-(0 if j else .019)*Z)
        mid=-.082 if not j else .362
        door_card(part,q,s,black,[s*.574,.519,mid],[.05,.289,.426 if not j else .18],.021)
        block(part.inside,wire,[s*.541,.533,mid],[.023,.036,.154],.015)
    # A rolled sill and black return behind the lower seam.
    zs=[zf-.003,A-.004,B,zr-.001]
    q=np.array([[[s*x,y,z] for z in zs] for x,y in
               [(.533,.194),(.607,.18),(.649,.19),(.652,.217),(.641,.246),(.622,.259),(.553,.258)]])
    skin(a,blue,q,s>0)
    chip(a,q[3],294+s,13,.0045,s*X)
    fore=panel(a,s,[*front,[s*.648,.278,A-.005]],fixed=True)
    # The small crescent between the rolling rear arch and the moving door.
    sub=rear[rear[:,2]<C+.031]
    stop=sub-s*.092*X
    skin(a,soot,[sub,stop,stop+Y*.046-.036*Z])
    # Close the corner where the curved heel of the door meets the
    # straight pillar. Leave the wing return below it clear for the tyre.
    a.box(black,[.536*s,.683,C-.019],[.034,.058,.068])
    c=np.array([s*.656,np.interp(C+.006,rear[:,2],rear[:,1]),C+.006])
    back=panel(a,s,[c,*rear[rear[:,2]>C+.01]],fixed=True)
    # The rear quarter terminates on the same section used by the lamp pressing.
    for sign,arc in [(-1,front),(1,rear)]:
        end=arc[0 if sign<0 else -1]
        q=np.array([[end,end+sign*.012*Z],[end-.096*Y,end-.096*Y+sign*.013*Z]])
        skin(a,blue,q,s!=sign)
    # Amber indicator just ahead of the A post.
    lamp(a,[s*.621,.674,-.478],s*X,.031,amber,9)

    return (fore[-1],fore[:,0]), (back[-1],back[:,-1])

def join_deck(a,inside,outside,s,*,full=False):
    """Match the two polylines without duplicating any point on the moving skin."""
    spans=[]
    for p in inside:
        f=p[2]
        xp=s*np.interp(f,outside[:,2],s*outside[:,0])
        yp=np.interp(f,outside[:,2],outside[:,1])
        q=np.array([xp,yp,f])
        spans.append([q,q*.63+p*.37+Y*.018,p])
    q=np.array(spans)
    if full:
        q=r.form(q,"roof",.026,lock=np.tile([True,False,True],(len(q),1)))
    skin(a,blue,q,s<0)
    return q

def front_deck(a,feet,post):
    # The nose is quite low between the wings. Bow both the cut line and the press.
    q=[]
    ux=np.array([.468,.431,.365,.303,.201,0,-.201,-.303,-.365,-.431,-.468])
    levels=[(.659,-1.387),(.682,-1.361),(.708,-1.32),(.743,-1.23),
        (.766,-1.14),(.783,-1.05),(.795,-.96),(.807,-.87),(.832,-.642),
        (.844,-.527),(.851,-.48)]
    for y,z in levels:
        arc=(ux/.468)**2
        q.append(np.c_[ux,y-(.026-.018*(z+.75))*arc,z+.064*arc])
    q=r.form(q,"roof",.034)
    q[-1]=post
    skin(a,blue,q[:2])
    skin(a,blue,q[-2:])
    hole=q[1:-1]
    lid0=lid(a,blue,hole,(0,.845,-.529),X,61)
    for s in (-1,1):
        inset_hinge(a,lid0,s*.029,-Z*.008,radius=.0018)
    lip=edge(hole)
    p=lip-.039*Y
    lower=p.copy()
    lower[:,0]*=.586
    lower[:,1]=.548
    skin(a,inkline,[p,lip])
    skin(a,base,[p,lower])
    well(a.inside,lower,-.032*Y,.403,iron,.033)
    bay=a.inside
    motor(bay,[0,.714,-.918],.923,tool_red,True)
    # A finned top mount beneath the scoop, with its own rubber elbows.
    block(bay,iron,(0,.716,-.856),(.372,.053,.138),.019)
    for x in np.linspace(-.14,.14,13):
        bay.box(gunlight,[x,.747,-.856],[.008,.016,.116])
    for s in (-1,1):
        block(bay,ink,(s*.194,.574,-.946),(.101,.13,.281),.029)
        bay.box(iron,[s*.167,.537,-.931],[.222,.088,.276])
        tube(bay,ink,[[s*.155,.714,-.872],[s*.221,.701,-.88],
            [s*.242,.684,-.966],[s*.202,.627,-1.052],[s*.146,.604,-1.044]],.026,7)
        stud(bay,chrome,[s*.242,.66,-.943],Y,.03,.021,8)
    block(bay,gun,[0,.552,-1.226],[.468,.161,.076],.021)
    for s in (-1,1):
        bay.box(iron,[s*.157,.449,-1.221],[.041,.124,.047])
    tube(bay,ink,[[.146,.594,-1.053],[.166,.613,-1.127],
                  [.166,.613,-1.206]],.019,7)
    bay.box(iron,[0,.64,-1.22],[.413,.027,.059])
    stud(bay,brass,[.11,.651,-1.219],Y,.029,.024,8)
    # Curved inlet. The high spot of the scoop is behind the lip. The
    # sides are part of the bonnet and run back down to the pressed surface.
    scoop=[]
    for z,b,t,w in [(-1.082,.783,.8,.257),(-1.044,.777,.826,.269),
               (-.996,.783,.876,.269),(-.971,.781,.886,.273),(-.923,.783,.89,.276),
               (-.834,.788,.879,.278),(-.75,.802,.858,.266),(-.642,.82,.836,.229)]:
        row=[]
        for u in (1.,.945,.84,.725,.537,0.,-.537,-.725,-.84,-.945,-1.):
            row.append([w*u,b+(t-b)*np.sqrt(max(0.,1.-u**8)),z+.019*u*u])
        scoop.append(row)
    q0=np.array(scoop)
    skin(lid0,blue,q0[2:])
    q0[0,:,1]-=.028
    skin(lid0,blue,q0[:3,:2])
    skin(lid0,blue,q0[:3,-2:])
    mouth=q0[2,1:-1]
    lower=mouth.copy()
    lower[:,1]=.792
    lower[:,2]-=.037
    lower[:,0]*=1.006
    # Fold in the return rather than mounting a plate on the hood.
    skin(lid0,blue,[q0[0,1:-1],lower])
    skin(lid0,inkline,[lower,mouth])
    tube(lid0,blue,mouth,.008,5)
    lid0.box(slate,[0,.836,-1.009],[.017,.064,.006])
    borders={}
    for s,ix in [(1,0),(-1,-1)]:
        outside,endpoint=feet[s]
        side=q[:,ix]
        road=np.array([[s*.494,.622,-1.329],[s*.521,.668,-1.266],*outside])
        bridge=join_deck(a,side,road,s,full=True)
        borders[s]=(bridge,endpoint)
        for tri in [((.452,1.307),(.35,1.092),(.396,1.103)),
                    ((.387,1.144),(.462,.917),(.415,.979)),
                    ((.438,1.044),(.367,.694),(.393,1.008)),
                    ((.358,1.072),(.423,1.03),(.392,1.146))]:
            Transfer([np.array(tri)*[s,1]],u=X,v=-Z,depth=(.595,.924)).apply(
                lid0,golden,where=lambda mat:mat==blue,lift=.0034)
        stud(lid0,gunlight,[s*.279,.803,-.622],Y,.013,.024,7)
    return q[0],borders

def fascia(a,sign,levels,metal=blue):
    """A rolled bumper with short returns around the sides of each quarter."""
    u=np.array([1.,.992,.963,.908,.812,.689,.528,.314,0.,-.314,-.528,-.689,-.812,-.908,-.963,-.992,-1.])
    q=[]
    for y,z,w,t in levels:
        depths=np.interp(abs(u),[0,.314,.528,.689,.812,.908,.963,.992,1.],
                 [0.,.013,.051,.094,.156,.285,.454,.681,1.])
        q.append(np.c_[w*u,y+u*0,z-sign*t*depths])
    q=r.end(q,sign,.02)
    if sign<0:
        # Stop just ahead of the wheel arch so the side return faces out.
        q[:,[0,-1],2]=np.minimum(q[:,[0,-1],2],-1.196)
    skin(a,metal,q,sign>0)
    return q

def eyes(a,face):
    lip,borders=face
    q=fascia(a,-1,[(.129,-1.473,.614,.284),(.143,-1.518,.643,.335),
        (.178,-1.514,.652,.333),(.207,-1.454,.649,.269),(.232,-1.434,.649,.25),
        (.351,-1.436,.666,.251),(.384,-1.479,.679,.295),(.426,-1.49,.674,.305),
        (.451,-1.481,.658,.295),(.472,-1.411,.649,.23)])
    # Roll the lower edge back under the stone guard. The two outer
    # corners tuck in before the front tyres at full steering lock.
    fold=q[0].copy()
    fold[:,0]*=.884
    fold[:,1]=.159
    fold[:,2]+=.146-.137*(q[0,:,0]/.614)**4
    skin(a,blue,[q[0],fold],True)
    # The indicator lens rolls round the corner, into a pressed recess.
    def lens_return(grid):
        x=np.abs(grid[:,0])
        return -1.392+.119*x*x+3.68*np.maximum(0.,x-.472)**2+.147*(grid[:,1]-.552)
    lampwall=fascia(a,-1,[(.478,-1.381,.651,.196),
        (.549,-1.366,.649,.183),(.6,-1.353,.642,.171),(.62,-1.359,.632,.176),
        (.642,-1.373,.609,.191)])
    skin(a,blue,[q[-1],lampwall[0]])
    skin(a,blue,[lampwall[-1,3:-3],lip])
    for s in (-1,1):
        p=lampwall[-1,::-1] if s<0 else lampwall[-1]
        bridge,endpoint=borders[s]
        # Turn the lip all the way around the wing into the wheel opening.
        b=bridge[:4]
        q1=np.array([endpoint[-1],b[2,0],b[1,0],b[0,0],b[0,1],b[0,2]])
        q0=np.array([*p[:3],.333*p[3]+.667*p[2],.667*p[3]+.333*p[2],p[3]])
        h=(q0+q1)*.5
        h[:-1]+=Y*.012+s*X*.009
        skin(a,blue,[q0,h,q1],s<0)
        # Back the opening at the upper and lower leading edges.
        sidewall=np.vstack([q[:,0 if s>0 else -1],lampwall[:,0 if s>0 else -1],h[0]])
        heel=endpoint[0].copy()
        heel[1]=.18
        join_returns(a,blue,sidewall,np.vstack([heel,endpoint]),s<0)
        corner=np.array([sidewall[0],fold[0 if s>0 else -1],heel])
        fan(a,blue,corner,corner.mean(axis=0),unit(.37*s*X-Y+.41*Z))
    # Cast a mesh grille inside the lower lip.
    badge(a,inkline,[0,.297,-1.449],-X,Y,.616,.217,.048,.011)
    for k in range(-5,6):
        h=.069
        x=k*.046
        for sign in (-1,1):
            t=sign*.048
            a.bar(slate,[x+t,.295+h,-1.461],[x-t,.295-h,-1.461],.006,4,False)
    for s in (-1,1):
        bezel=Assembly("Optical block")
        p=np.array([s*.493,.553,.013])
        h=-X
        n=-Z
        badge(bezel,inkline,p,h,Y,.29,.164,.043,.027)
        badge(bezel,chrome,p+n*.026,h,Y,.27,.15,.036,.009)
        badge(bezel,glass_rib,p+n*.036+h*s*.037,h,Y,.181,.126,.017,.007)
        stud(bezel,gunlight,p+n*.043+h*s*.039,n,.051,.003,10)
        stud(bezel,clear,p+n*.047+h*s*.039,n,.044,.008,10)
        badge(bezel,amber,p+n*.041-h*s*.093,h,Y,.062,.123,.023,.009)
        a.join(bend(bezel,Z,lens_return))
        p=np.array([.489*s,.301,-1.424])
        h=unit(-X-s*.401*Z)
        n=unit(np.cross(h,Y))
        # Set the cup on the exact tangent of its bezel. Mirroring it like
        # a rear light rotates the outer corner right through the lens.
        block(a,inkline,p-n*.05,[.229,.136,.105],.019,np.array([h,Y,n]))
        badge(a,inkline,p,h,Y,.246,.142,.024,.021)
        badge(a,brass,p+n*.021+Y*.016,h,Y,.228,.088,.022,.011)
        badge(a,amber,p+n*.032+Y*.016,h,Y,.192,.07,.017,.009)
        for x in (.099,.297):
            p=np.array([s*x,.554,-1.508])
            turn(a,chrome,p,[(-.122,.087),(-.092,.106),(-.017,.107),(.001,.098),(.002,.093)],-Z,14)
            turn(a,gun,p,[(.001,.094),(-.007,.086),(.001,.082)],-Z,14)
            turn(a,glass_rib,p,[(.001,.082),(.011,.074),(.013,.066)],-Z,14)
            turn(a,clear,p,[(.013,.071),(.024,.051),(.028,0.)],-Z,14)
            a.box(gunlight,[s*x,.494,-1.451],[.04,.156,.058])
    chip(a,q[1],375,23,.006,-Z)
    chip(a,q[7],376,16,.005,-Z)
    block(a,iron,[0,.432,-1.484],[.65,.035,.068],.015)
    for side in (-1,1):
        pin(a,[side*.301,.433,-1.485],Z,.026,.097)

def tail(a,haunch,post):
    u=np.array([1.,.945,.794,.576,.329,0.,-.329,-.576,-.794,-.945,-1.])
    q=[post[::-1]]
    for y,z,w in [(.897,1.151,.462),(.89,1.197,.463),(.879,1.317,.464),
            (.872,1.383,.464),(.851,1.437,.466),(.827,1.468,.466),
            (.788,1.473,.433),(.77,1.478,.329),(.745,1.482,.282),(.687,1.49,.269),
            (.594,1.486,.261),(.578,1.475,.248),(.561,1.463,.244)]:
        q.append(np.c_[w*u,y-.014*u**2,z-.037*u**2])
    q=np.array(q)
    q[2:6]=r.form(q[2:6],"roof",.025)
    q[6:]=r.end(q[6:],1,.025)
    skin(a,blue,q[:2])
    boot=a.leaf("boot","Boot",[0,.891,1.154],-X,np.deg2rad(57))
    for s in (-1,1):
        inset_hinge(a,boot,s*.054,Z*.008,radius=.0018)
    # A single bent sheet, including the underside of the aerofoil.
    cover=inset_grid(q[1:],.009)
    # Bend the edge upwards for the top of each light cluster. A purely
    # lateral inset would run into the lip where the lid bends sharply.
    cover[6:9,:,0]*=.972
    cover[6:9,:,1]+=np.array([[.014],[.012],[.005]])
    skin(boot,blue,cover)
    inner=cover.copy()
    for j in range(len(inner)):
        inner[j]-=.016*unit(Y*max(.007,5.7-j)+Z*max(.007,j-2.7))
    skin(boot.inside,blue,inner,True)
    skin(boot,blue,[edge(inner),edge(cover)])
    tube(boot,blue,cover[6],.009,6)
    stud(boot,gunlight,[.211,.612,1.463],Z,.017,.024,8)
    decks={}
    for s,ix in [(1,0),(-1,-1)]:
        p=np.array([[[s*x,y,z] for z in span] for x,y,span in
                     [(.401,.856,(1.181,1.391)),(.438,.914,(1.215,1.431)),
                      (.461,1.063,(1.33,1.487)),(.457,1.091,(1.375,1.478))]])
        skin(boot,blue,p,s>0)
        jamb(boot,blue,p if s<0 else p[:,::-1],s*X,.057,False)
        skin(boot,blue,p-s*.057*X,s<0)
        tube(boot,blue,p[:,0]-s*.026*X,.027,6)
        outside,_=haunch[s]
        side=q[:,ix]
        road=np.array([*outside,[s*.554,.802,1.345],[s*.507,.761,1.437]])
        decks[s]=join_deck(a,side[:8],road,s,full=False)
    block(boot,blue,[0,1.086,1.403],[.923,.063,.186],.03,rot_x(-.157))
    # Retain a luggage well and the hydraulic latches on the car.
    lip=edge(q[1:])
    c=lip.copy()
    c[:,1]-=.041
    c[:,2]-=np.clip((lip[:,2]-1.313)*.415,0,.06)
    skin(a,soot,[c,lip])
    # Continuous boot seal under the acute corner above each lamp.
    inset=c.copy()
    inset[:,0]*=.871
    inset[:,1]=.669+.746*(inset[:,1]-.669)
    inset[:,2]-=.019
    skin(a,soot,[c,inset])
    low=c.copy()
    low[:,0]*=.58
    low[:,1]=.548
    low[:,2]=np.minimum(c[:,2],1.393)
    skin(a,base,[c,low])
    a.inside.box(carpet,[0,.469,1.286],[.566,.059,.376])
    surf=fascia(a,1,[(.204,1.435,.614,.161),(.247,1.478,.629,.203),
        (.284,1.493,.651,.214),(.33,1.485,.654,.208),(.434,1.534,.658,.256),
        (.475,1.528,.645,.251),(.493,1.511,.632,.241),(.531,1.466,.616,.196)])
    chip(a,surf[5],847,27,.005,Z)
    # Rolled landing under the opening. The fixed press joins the bumper
    # right across its crown, including the return beneath the boot seal.
    bottom = surf[-1]
    landing=bottom[7:10].copy()
    landing[:,1]=.548
    landing[:,2]=1.441
    skin(a,blue,[bottom[7:10],landing],True)
    skin(a,inkline,[landing,landing-.061*Z],True)
    for s,ix in [(1,0),(-1,-1)]:
        side=q[7:,ix]
        deck=decks[s]
        apron=surf[:,::s]
        # Trace from the edge of the lid to the outer corner. The outer
        # lip curls forward around the end of the cluster. Both edges of
        # the panel share the actual vertices of the surrounding metal.
        shelf=apron[-1,7::-1]
        top=deck[-1,::-1]
        crown=np.vstack([np.linspace(top[0],top[1],4),np.linspace(top[1],top[2],5)[1:]])
        rows=[crown]
        for j,p in enumerate(side[1:],1):
            t=np.clip((.774-p[1])/.227,0,1)
            end=np.array([s*(.569+.047*t),p[1],1.312-.027*t])
            u=np.array([0.,.157,.389,.591,.768,.923,.981,1.])
            row=p+(end-p)*u[:,None]
            row[:,2]+=(p[2]-end[2])*(u-u**4)
            row[:,2]-=.026*4*u*(1-u)
            rows.append(row)
        panel=np.array([*rows,shelf])
        skin(a,blue,panel,s>0)
        skin(a,inkline,panel-s*.017*X-.026*Z,s<0)
        # Match the return along the corner to the rear wheel flare.
        flank=haunch[s][1]
        outer=np.vstack([apron[:-1,0],panel[::-1,-1]])
        rail=deck[deck[:,0,2]>flank[-1,2],0]
        path=np.vstack([flank,rail])
        u=np.linspace(0,1,len(outer))
        front=np.stack([np.interp(u,np.linspace(0,1,len(flank)),c0) for c0 in flank.T],axis=1)
        mid=.57*front+.43*outer
        mid[:,0]+=.009*s
        # Roll the metal down the outside of the quarter before the lamp
        # recess. Its upper edge sits below the deck, clear of the boot.
        mid[-1]+=.02*s*X-.029*Y
        skin(a,blue,[front,mid,outer],s<0)
        if len(rail):
            cap=np.vstack([path[len(flank)-1:],mid[-1]])
            crown=rail[np.argmin(abs(rail[:,2]-mid[-1,2]))]
            fan(a,blue,cap,.6*mid[-1]+.4*crown,unit(s*X+.18*Y+.17*Z))
        # Under the rolled lip the rubber stop joins the pressed sill.
        foot=np.array([side[-1],landing[0 if s==1 else -1],shelf[0]])
        fan(a,blue,foot,foot.mean(axis=0),Z)
    block(a,blue,[0,.356,1.491],[.387,.143,.079],.024)
    badge(a,slate,[0,.356,1.523],X,Y,.385,.143,.024,.01)
    decal(a,label("BLUE 27",0x13182A,0xF5C22A),[0,.356,1.535],X*.35,Y*.108)
    for s in (-1,1):
        p=np.array([s*.439,.644,1.431])
        h=unit(X-s*.397*Z)
        n=unit(np.cross(h,Y))
        # A pressed back for the socket and its wiring under the boot
        # return. The curved gasket sits forward of the moving lip.
        block(a,inkline,[s*.349,.67,1.376],[.203,.19,.054],.021)
        block(a,inkline,p-n*.025,[.283,.19,.076],.033,rot_y(.378*s))
        badge(a,black,p,h,Y,.292,.205,.048,.029)
        badge(a,scarlet,p+n*.031+Y*.044,h,Y,.269,.094,.028,.014)
        badge(a,amber,p+n*.031-Y*.047+s*h*.047,h,Y,.165,.072,.013,.013)
        badge(a,clear,p+n*.031-Y*.047-s*h*.089,h,Y,.092,.072,.016,.009)

def roll_cage(a):
    for s in (-1,1):
        tube(a,golden,[[s*.411,.351,.315],[s*.411,.937,.315],
               [s*.372,1.079,.286],[s*.331,1.125,.286],[0.,1.126,.286]],.022,7)
        tube(a,golden,[[s*.36,1.093,.286],[s*.336,1.061,-.053],
                    [s*.454,.774,-.367],[s*.445,.298,-.367]],.021,6)
        a.bar(golden,[s*.363,1.082,.302],[s*.339,.681,.977],.021,7,False)
        a.bar(golden,[s*.342,1.084,.58],[-s*.321,.724,.884],.024,7,False)


def rally(m):
    a=die(m)
    subframe(a,m)
    top=canopy(a)
    k=endglass(a,top,True)
    l=endglass(a,top,False)
    front={}
    back={}
    for s in (-1,1):
        front[s],back[s]=doors(a,m,s)
    eyes(a,front_deck(a,front,k))
    tail(a,back,l)
    for s in (-1,1):
        graphics(a,s,2)
    a.box(base,[0,.218,.041],[1.142,.087,.85])
    a.box(base,[0,.202,.018],[.524,.083,2.638])
    # Blue Streak has a broad front stone guard and a louvred rear diffuser.
    chassis.pan(a,[(-1.378,.316,.163,.188),(-1.318,.481,.174,.206),
                   (-1.261,.574,.18,.196),(-1.135,.632,.174,.196)])
    chassis.pan(a,[(-.478,.622,.166,.181),(.572,.622,.166,.181)])
    chassis.pan(a,[(1.222,.63,.172,.201),(1.321,.622,.19,.207),
                   (1.395,.577,.207,.242),(1.449,.47,.216,.257)])
    chassis.touring(a,m.d,.1605,.266,.331,m.exhaust[0])
    # A vented alloy shield protects the radiator on landings. Fold the
    # outboard rails and tie the rear fins together under the differential.
    chassis.shield(a,.127,-1.385,-.942,.347,vents=4)
    chassis.flutes(a,.166,.043,.907,.364,count=2,step=.095,metal=iron)
    chassis.sump(a,[0,.162,1.129],.397,.297,.036,iron,fins=3)
    for s in (-1,1):
        for z in (-.324,.405):
            chassis.bolt(a,.541*s,.167,z,.024,s*.48)
    for x in [-.384,-.192,0.,.192,.384]:
        a.box(iron,[x,.175,1.321],[.019,.103,.19],rot_x(-.213))
    a.box(leather,[0,.506,-.385],[1.081,.508,.044])
    # The bulkhead dips between the tubs, with a full-width shoulder
    # carrying the parcel shelf above both spring seats.
    a.box(leather,[0,.605,.912],[.457,.197,.083])
    a.box(leather,[0,.762,.912],[.818,.131,.083])
    a.box(carpet,[0,.784,.935],[.923,.037,.348])
    roll_cage(a)
    gauges(a,m,.85,.153,.015)
    pedals(a,m,.348,-.29,1.04)
    for s in (-1,1):
        a.box(felt,[s*.229,.303,.002],[.391,.093,.691])
        seat(a,[s*.214,.422,.142],.347,.676,.34,leather,black,False)
        for t in (-1,1):
            block(a,wire,[s*.214+.058*t,.887,.189],[.036,.301,.023],.01,rot_x(.23))
    return a
