"""Static. Hand-formed Lexan over an RC space frame and four independent towers."""
from tracing import *
import rival_links as links
violet=worn("Plum rim","paint",3,0xAC28A8,.18)
candy=worn("RC pink","paint",2,0xEA1559,.301)
race=sw("Warm alloy",0xCDB69C,.349,.53)
mould=Trace(13)
yellow=links.COLOUR


def aerial_socket(a, hood):
    """Continue the rear canopy into a rubber eye for the aerial nut."""
    mask = np.ones((len(hood) - 1, hood.shape[1] - 1), dtype=bool)
    mask[:2, 6:8] = False
    a.grid(pane, hood, cells=mask)
    edge = hood[[0,0,0,1,2,2,2,1,0], [6,7,8,8,8,7,6,6,6]]
    centre = np.array([0., 1.224, .264])
    # Tilt the socket along the canopy slope. Keep the nut upright.
    spoke = edge - centre
    spoke[:, 1] = -0.074 * spoke[:, 2]
    spoke = unit(spoke)
    hole = centre + spoke * .084
    a.grid(pane, [edge, hole])
    a.grid(rim_black, [
        hole, centre + spoke * .078 + Y * .009,
        centre + spoke * .065 + Y * .009,
        centre + spoke * .064 - Y * .014, hole - Y * .012, hole,
    ])


def shell(a,m):
    lid=a.leaf("bubble","Lexan canopy",[0,.647,-1.037],-X,1.012)
    # The rear blister stays on the car, supporting the aerial independently
    # of the front canopy. The cockpit opens through a moulded transverse seam.
    rows=[(-.968,.608,.172,.661),(-.874,.632,.205,.728),
          (-.742,.65,.232,.808),(-.601,.664,.267,.918),
          (-.478,.685,.294,1.003),(-.335,.714,.336,1.096),
          (-.226,.746,.362,1.156),(-.136,.772,.381,1.185),
          (-.012,.797,.395,1.213),(.121,.815,.407,1.229),
          (.156,.818,.408,1.23),(.311,.851,.411,1.218),
          (.416,.872,.406,1.207),(.507,.884,.397,1.195),
          (.637,.909,.364,1.17),(.738,.919,.309,1.133),
          (.816,.92,.238,1.065),(.855,.926,.161,.972)]
    curve=[(1,0),(.96,.345),(.874,.591),(.75,.775),(.609,.914),(.422,.981),(.218,.996),(0.,1.)]
    stations=[*curve,*[(-x,t)for x,t in curve[-2::-1]]]
    q=np.array([[[x*w, y+t*(top-y), z] for x,t in stations] for z,y,w,top in rows])
    mask=np.zeros(q.shape[:2],dtype=bool)
    mask[:,[0,-1]]=True
    q=mould.form(q,"roof",.041,fair=.148,lock=mask)
    for part,surface in [(lid,q[:10]),(a,q[10:])]:
        if part is lid:
            skin(part,pane,surface)
        else:
            aerial_socket(part, surface)
        for j in [0,-1]:
            tube(part,violet,surface[:,j],.014,6)
        for j in [0,-1]:
            tube(part,violet,surface[j],.012,5)
    fan(a,violet,q[-1],[0.,.933,.855],Z)
    for s in (-1,1):
        a.bar(chrome,[s*.026,.647,-1.037],[s*.144,.647,-1.037],.014,6)
        a.bar(AL,[s*.128,.562,-1.076],[s*.128,.646,-1.038],.026,6)
        lid.bar(violet,[s*.067,.651,-1.004],[s*.067,.647,-.955],.019,7)
        # Match the rolled flanges to the exteriors of the two transparent parts.
        p=q[:,0 if s==1 else -1].copy()
        p[:,1]-=.028
        tongue=p+s*.055*X-Y*.008
        tongue[:4,0]=p[:4,0]+s*np.array([.019,.011,.019,.027])
        toe=tongue-Y*.076
        toe[:4,0]-=.036*s
        skin(a,race,[p-.032*s*X-Y*.019,p,tongue,toe],s>0)
        tube(a,chrome,tongue-Y*.006,.014,5)
        for j in [5,8,12]:
            stud(a,AL,tongue[j]-s*.023*X+Z*.013,Y,.018,.009,6)
    seat(a,[0,.64,.322],.418,.387,.413,slate,violet)
    gauges(a,m,.367,.115,.046)
    # Steering servo, receiver and selector switches.
    a.box(leather,(0,.539,-.003),(.582,.103,1.029))
    for s in (-1,1):
        block(a,slate,[s*.26,.58,.112],(.056,.118,.582))
        for j in range(3):
            block(a,[yellow,candy,sky][j],[s*.263,.65,.121*j],(.055,.027,.063))
        tube(a,wire,[[s*.212,.686,.41],[s*.16,.732,.498],[s*.13,.602,.613]],.015,5)


AL=links.ALLOY


def spoiler(a):
    rows=[(.937,1.287,.475,.043,.027),(.975,1.326,.514,.049,.036),
         (1.071,1.346,.515,.03,.021),(1.205,1.373,.519,.03,.022),
         (1.335,1.422,.522,.031,.023),(1.419,1.461,.526,.039,.028)]
    press(a,candy,rows,n=2)
    tube(a,candy,[[-.493,1.48,1.408],[.493,1.48,1.408]],.025,10)
    for s in (-1,1):
        for z in [1.052,1.277]:
            a.bar(iron,(s*.282,1.221,1.128),(s*.307,1.32+(z-1.07)*.216,z),.047,7)
        block(a,candy,(s*.519,1.351,1.207),(.073,.25,.562),.035,rot_x(-.241))
        stud(a,chrome,[s*.544,1.248,1.001],s*X,.024,.016,7)
        tube(a,candy,[[s*.512,1.411,.955],[s*.512,1.539,1.426]],.015,7)
    foot=np.array((0.,1.273,.264))
    turn(a,chrome,[0,1.206,.264],[(0,.063),(.039,.063),(.071,.058),(.077,.044),(.028,.039)],Y,12)
    aerial=a.leaf("aerial","Aerial",foot,-X,.178)
    curve=np.array([[.107*t**1.25,1.28+.948*t-.349*t*t,.264+.149*t+.342*t*t] for t in np.linspace(0,1,13)])
    tube(aerial,chrome,curve,.017,7)
    turn(aerial,gunlight,foot,[(-.026,0.),(-.014,.028),(.011,.031),(.065,.022),(.082,0)],Y,9)
    for y in (.027,.049,.071):
        stud(aerial,polished,foot+Y*y,Y,.046-y*.24,.012,7)
    oval(aerial,yellow,curve[-1],(.076,.076,.076),n=11,t=6)


def plate(a,s):
    # Tapered alloy side panel and a two-pass high visibility racing stripe.
    stations=[(-.493,.286,.462,.621),(-.398,.326,.436,.671),(-.309,.379,.341,.714),
              (-.243,.448,.271,.728),(-.121,.483,.241,.75),
              (.013,.502,.221,.785),(.237,.521,.221,.823),(.415,.517,.246,.856),
              (.484,.499,.305,.869),(.577,.462,.674,.89),(.695,.367,.723,.91)]
    q=[]
    for z,x,y,h in stations:
        q.append([[s*w,v,z] for w,v in [(.181,y+.016),(x-.066,y),(x-.016,y+.036),
                  (x,y+.071),(x,h-.068),(x-.018,h-.014),(x-.111,h-.012)]])
    q=np.array(q)
    q=mould.form(q,"side",.025,fair=.087)
    skin(a,race,q,s<0)
    for i,flip in [(0,s>0),(-1,s<0)]:
        row=q[i]
        skin(a,race,[row,row*[.647,1.,1.]+X*.015*s],flip)
    tube(a,AL,q[2:-1,1]+.014*Y,.021,5)
    # Lightning runs right up to the black mask under the canopy.
    def flash(ink,shift,gap):
        seq=[((-.277,.429),(-.277,.429)),((-.022,.472),(.072,.643)),
             ((-.049,.341),(.036,.533)),((.203,.527),(.335,.739)),
             ((.127,.356),(.239,.551)),((.463,.727),(.463,.727))]
        lines=[[(z,y+shift) for z,y in pair] for pair in seq]
        flourish(a,ink,race,s,lines,(.339,.549),gap)
    flash(yellow,.011,.003)
    flash(candy,.112,.0053)
    for i in [3,5,6,7]:
        z,x,y,h=stations[i]
        py=.351 if i!=3 else .401
        stud(a,gun,[s*(x-.034),py,z],s*X,.038,.045,10)
        stud(a,AL,[s*(x+.009),py,z],s*X,.022,.008,6)
    stud(a,gun,[s*.47,.697,-.057],s*X,.029,.03,8)


def towers(a,m):
    links.mounts(a,m.d)
    for s in [-1,1]:
        # Front bracket. The bridge sits behind the coils and follows
        # the narrow end of the windscreen, with a proper bolt on each eye.
        for j in (0,2):
            l=links.layout(m.d,j+(s>0))
            p=np.asarray(l.tower)
            normal=Z if j==0 else -Z
            attachment=p+.156*normal
            if j==0:
                elbow=np.array([s*.322,.591,-.742])
                a.bar(AL,attachment,elbow,.035,7)
                a.bar(gunlight,elbow,[s*.115,.55,-.77],.034,7)
                a.bar(AL,attachment,[s*.303,.606,-.604],.03,7)
            else:
                a.bar(AL,attachment,[s*.206,.69,.923],.037,7)
                # Anchor the bright brace under the lip of the shell. Its
                # former tip stopped in mid-air inside the transparent cab.
                toe = np.array([s*.206,.767,.832])
                a.bar(gunlight,attachment,toe,.037,7)
                a.bar(AL,toe,[s*.139,.624,.889],.034,7)
                stud(a,gun,toe - s*.046*X,s*X,.048,.095,9)
                stud(a,chrome,toe + s*.047*X,s*X,.028,.012,6)
            stud(a,race,p+.116*normal,normal,.047,.079,8)
        # Deep rear bridge also carries the two wing stays.
        tube(a,race,[[s*.244,1.158,1.031],[s*.209,.862,.932],[s*.136,.628,.896]],.047,7)
    a.bar(AL,[-.206,.767,.832],[.206,.767,.832],.026,7)
    a.bar(AL,[-.322,1.212,1.013],[.322,1.212,1.013],.05,8)
    block(a,race,[0,.671,1.111],[.352,.456,.291],.052)
    badge(a,gun,[0,.68,1.253],X,Y,.3,.239,.04,.027)
    for y in np.linspace(.59,.773,4):
        a.bar(chrome,[-.111,y,1.279],[.111,y,1.279],.012,6,False)
    for s in [-1,1]:
        p=np.array([s*m.stop[0],*m.stop[1:]])
        turn(a,AL,p,[(-.09,.058),(-.041,.101),(.0,.091)],Z,12)
        lamp(a,p,Z,.075,scarlet,11)
        a.bar(iron,(s*.153,.514,1.11),(s*.337,.465,1.318),.04,7)
        a.bar(AL,[s*.119,.648,1.194],p-.063*Z,.048,8)
        stud(a,race,[s*.277,.471,1.304],Z,.069,.061,9)
    a.bar(race,(-.394,.472,1.325),(.394,.472,1.325),.046,9)
    turn(a,race,[0,.421,1.18],[(-.09,.109),(-.009,.152),(.091,.146),(.12,.106),(.121,.0)],Z,12)
    for z in [1.207,1.257]:
        turn(a,iron,[0,.421,z],[(0.,.144),(.003,.158),(.019,.158),(.024,.144)],Z,12)
    pipe(a,m.exhaust[0],.059)


def nose(a,m):
    # The front skid follows the scan, with a real rolled tube behind its chrome end caps.
    line=[(-1.377,.369,.171),(-1.288,.429,.186),(-1.12,.545,.216),(-1.044,.573,.203),(-.942,.575,.201)]
    q=mould.form([[[x*w,y-.017*x*x,z] for x in [1.,.809,.0,-.809,-1.]] for z,y,w in line],"roof",.019)
    skin(a,candy,q)
    for s in [-1,1]:
        poly=[(.0,-1.263),(.083,-1.07),(.108,-1.144),(.202,-1.031),(.135,-1.278),(.085,-1.214)]
        vertices=np.array([[x*s,.431+.692*(z+1.288)-.32*x*x,z] for x,z in poly])
        for tri in ((0,1,5),(1,2,5),(2,3,4),(2,4,5)):
            pts=vertices[list(tri)]
            a.mesh(yellow,pts,[unit(Y-.692*Z)]*3,pts[:,:2],[[0,1,2]if s>0 else[2,1,0]])
        skin(a,race,[q[:,0 if s==1 else -1],q[:,0 if s==1 else -1]-Y*.087],s<0)
        p=np.array([s*m.head[0],*m.head[1:]])
        turn(a,race,p,[(-.126,.031),(-.098,.07),(-.069,.082),(-.017,.09)],-Z,11)
        lamp(a,p,-Z,.075,clear,10)
        tube(a,race,[[s*.154,.337,-1.276],[s*.194,.439,-1.134],[s*.115,.574,-.817]],.033,7)
        a.bar(iron,[s*.088,.366,-.789],[s*.217,.306,-1.347],.038,6)
        oval(a,chrome,[s*.531,.322,-1.365],(.062,.062,.063),n=8,t=4)
    tube(a,race,[[-.531,.319,-1.36],[-.273,.307,-1.401],[0,.301,-1.415],[.273,.307,-1.401],[.531,.319,-1.36]],.052,9)
    block(a,race,[0,.306,-1.431],[.582,.094,.084],.039)
    for s in [-1,1]:
        stud(a,AL,[s*.241,.307,-1.472],-Z,.018,.014,6)


def static(m):
    a=die(m)
    press(a,AL,[(-1.378,.304,.193,.056,.046),(-1.085,.408,.131,.104,.046),(-.921,.421,.111,.144,.034),
            (-.571,.421,.111,.144,.034),(-.33,.428,.216,.164,.043),
           (.29,.441,.263,.234,.046),(.686,.475,.104,.151,.044),
           (1.004,.475,.104,.151,.039),(1.267,.478,.16,.13,.048)],n=2)
    for s in [-1,1]:
        plate(a,s)
        a.bar(iron,[s*.111,.616,.869],[s*.22,.699,.535],.033,6)
    nose(a,m)
    towers(a,m)
    shell(a,m)
    spoiler(a)
    return a
