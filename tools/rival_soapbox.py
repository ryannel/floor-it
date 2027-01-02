"""Splinter. A plank racer assembled on the kitchen table with two torch cells."""
from tracing import *

pine=stock("Honey pine","trunk",1,.381,.043,gain=(1.174,1.278,1.296))
oak=stock("Oiled oak","trunk",1,.382,.062,gain=(.792,.911,1.083))
twine=sw("Jute",0xCE9151,.495)
berry=sw("Tuck and roll",0xB61912,.378)
five=label("5",0xFFEBCA,None,256,False,.211,.0,.042)


trace=Trace(18)
gilt=sw('Dull brass',0xBE8B53,.31,.752)
bark=sw('Split endgrain',0x5C3016,.5)
backrest=sw('Oxide upholstery',0x912013,.467)


def pushchair(d):
    # Sparkly wire spokes on two separate flanges of a pressed hub.
    a=Assembly("Pram wheel")
    h,r=d.h,d.r
    tire=tyre_paint(False)
    def layer(colour,path,n=22):
        turn(a,colour,[0,0,0],[(h*x,r*y) for x,y in path],X,n)
    layer(tire,[(-.87,.727),(-.987,.785),(-1.,.839),(-.888,.912),(-.555,.979),
              (-.18,1.),(.181,1.),(.563,.98),(.913,.928),(1.,.868),(.99,.756),(.897,.718)],24)
    layer(gun,[(-.522,.987),(-.33,.984),(-.248,.996)])
    layer(gun,[(.248,.996),(.33,.984),(.522,.987)])
    layer(polished,[(-1.,.725),(-.941,.754),(.911,.754),(1.,.729),(.948,.696),
         (.812,.687),(-.813,.687),(-.991,.7),(-1.,.725)])
    layer(gilt,[(.911,.684),(1.04,.692),(1.045,.718),(.963,.753)])
    # Keep the inner steering knuckle in the centre of the hub.
    k=d.axle*.974
    turn(a,gun,[0,0,0],[(k,0.),(k*.72,k*.702),(0,k),
        (-.591*h,.176*r),(-.591*h,.212*r),(.898*h,.215*r),(.992*h,.15*r),(.991*h,0.)],X,10)
    for i in range(16):
        t=tau*i/16
        sign=(-1)**i
        n=unit([0.,cos(t),sin(t)])
        p=sign*.494*h*X+.202*r*n
        v=.164*h*X+.698*r*unit([0.,cos(t+.064*sign),sin(t+.064*sign)])
        a.bar(chrome,p,v,.014,4,False)
        a.bar(gilt,p,p+.033*n,.016,3,False)
    layer(polished,[(.683,.165),(.812,.242),(1.061,.235),(1.218,.191),(1.22,.13)],13)
    layer(gilt,[(1.16,.16),(1.37,.158),(1.51,.118),(1.51,0.)],10)
    stud(a,chrome,[1.507*h,0,0],X,.03,.021,7)
    return a


def plank(a,m,s,z0,z1,x0,x1,y0,y1,t0,t1):
    """The side rails follow the wedge-shaped kickboard. Mitre each end."""
    def board(offset):
        return np.array([[[s*(x-offset),lo,z] for x,z,lo in ((x0,z0,y0),(x1,z1,y1))],
                       [[s*(x-offset),hi,z] for x,z,hi in ((x0,z0,t0),(x1,z1,t1))]])
    q=board(.0)
    # Continuous horizontal grain across three separately cut planks.
    uv=np.stack([q[:,:,2]*s*.831,q[:,:,1]*1.111],axis=2)
    a.grid(m,q,uv,flip=s>0)
    inner=board(.051)
    a.grid(oak,inner,uv,flip=s<0)
    skin(a,pine,[edge(q if s<0 else q[:,::-1]),edge(inner if s<0 else inner[:,::-1])],True)

def bolt(a,s,p):
    p=np.asarray(p)
    stud(a,iron,p,s*X,.036,.009,9)
    button(a,polished,p+s*X*.009,s*X,.031,.012,8)
    a.box(gun,p+s*X*.021,[.004,.005,.033],rot_x(.37))


def sides(a,m,s):
    # The battery box narrows quickly towards the headlamps. Fit a new rail
    # to the master before cutting the long side into its three sawn boards.
    # Nose boards stop below the opening lid.
    stations=np.array([
         (-1.285,.346,.49),(-1.175,.372,.535),(-1.067,.392,.584),
         (-.89,.409,.679),(-.738,.428,.756),(-.517,.451,.862),
         (-.379,.471,.926),(-.286,.49,.98),(-.231,.497,.997),
         (-.159,.502,1.034),(-.052,.508,.993),(.212,.513,1.027),(.475,.521,1.056),
         (.734,.517,1.094),(.889,.516,1.113),(1.045,.512,1.135),(1.199,.507,1.157),
         (1.243,.485,1.153)])
    rail=np.array([[[s*w,y,z] for z,w,_ in stations] for y in (.478,.596,.707,.833)])
    widths=trace.form(rail,"side",.023,fair=.226,tension=.08)[:,:,0]*s
    stations[:,1]=.5*stations[:,1]+.5*np.median(widths,axis=0)
    # Three tapered rails. The upper one is cut to the slope of the bonnet.
    for (z0,x0,y0),(z1,x1,y1) in zip(stations,stations[1:]):
        for n in range(3):
            f=lambda h,t:.364+(min(h-.014,.884)-.364)*t/3.
            low0,low1=f(y0,n),f(y1,n)
            hi0,hi1=(f(y0,n+1),f(y1,n+1)) if n<2 else (y0,y1)
            plank(a,pine,s,z0,z1,x0,x1,low0+.002,low1+.002,hi0-.002,hi1-.002)
    end=np.array([[s*(x-.022),h-.004,z] for z,x,h in stations])
    tube(a,pine,end,.021,6)
    chip(a,end[8:],11783+s,11,.006,s*X)
    block(a,polished,[s*.493,.327,.4],[.056,.087,1.494],.021)
    for i in range(7):
        button(a,iron,[s*.517,.324,-.187+i*.189],s*X,.016,.009,6)
    # Side cleats sit proud of the boards. Brackets have slotted screws.
    for z,lo,hi in [(-.268,.376,.994),(.713,.37,1.056),(1.148,.399,1.097)]:
        x=np.interp(z,stations[:,0],stations[:,1])
        block(a,oak,[s*(x+.005),(hi+lo)/2,z],[.049,hi-lo,.102],.012)
        for t in (lo+.058,.689,hi-.054):
            bolt(a,s,[s*(x+.025),t,z])
    # Stencilled five printed over each actual board without joining its gap.
    u0,u1=sorted((-.006*-s,.469*-s))
    letters=Transfer([[[u0,.446],[u0,.9],[u1,.9]],[[u0,.446],[u1,.9],[u1,.446]]],
                 u=-s*Z,v=Y,depth=(.476,.57))
    letters.apply(a,five,where=lambda mat:mat==pine,lift=.0025,flip_v=True)
    for i in (-1,1):
        block(a,gun,[s*.338,.548,.566+i*.29],[.061,.292,.061],.014)

def box(a,m):
    subframe(a,m,.347)
    block(a,oak,(0,.352,-.034),(.657,.102,2.451),.018)
    # Two timber runners and U-bolted cross pieces under the planked floor.
    for s in (-1,1):
        a.box(pine,[s*.227,.296,.014],[.087,.049,2.297])
        a.box(iron,[s*.184,.294,.009],[.034,.051,2.275])
    for z in (m.d.f,-.29,.418,m.d.b):
        block(a,steel,[0,.274,z],[.653,.047,.088],.016)
        for s in (-1,1):
            chassis.bolt(a,.227*s,.25,z,.033,s*.582)
    chassis.sump(a,[0,.283,-.569],.262,.372,.03,iron,fins=2)
    block(a,pine,(0,.38,.42),(.947,.052,1.581),.018)
    for s in (-1,1):
        block(a,iron,[s*.311,.302,-.067],[.052,.085,2.382],.019)
        sides(a,m,s)
    # A sawn end before the sloped battery cover.
    block(a,pine,[0,.423,-1.272],[.687,.161,.062],.015)
    for i,y in enumerate([.469,.668,.867,1.065]):
        block(a,pine,[0.,y,1.215],[.955,.196 if i!=3 else .184,.084],.011)
    for s in (-1,1):
        block(a,oak,[s*.413,.694,1.26],[.082,.904,.048],.014)
        for y in (.491,.784,1.09):
            button(a,polished,[s*.413,y,1.284],Z,.027,.014,7)
        lamp(a,[s*m.stop[0],*m.stop[1:]],Z,.107,scarlet,12)
        # Torch heads held by a U bracket and cotter pin.
        p=np.array([s*m.head[0],*m.head[1:]])
        turn(a,steel,p,[(-.223,.012),(-.21,.087),(-.193,.116),(-.077,.147)],-Z,16)
        lamp_flute(a,p,-Z,.152,n=17)
        tube(a,iron,[[s*.317,.336,-1.286],[s*.317,.416,-1.347],[s*.317,.572,-1.314]],.034,7)
        turn(a,chrome,[s*.369,.35,-1.352],[(-.025,.069),(.039,.071),(.035,.0)],X,10)
        turn(a,iron,[s*.313,.354,-1.354],[(-.043,.089),(.037,.092)],X,12)
    a.bar(chrome,[-.541,.353,-1.351],[.541,.353,-1.351],.045,11)
    for s in (-1,1):
        a.bar(chrome,[s*.171,.355,-1.351],[s*.171,.335,-1.214],.026,7)
        turn(a,steel,[s*.17,.353,-1.351],[(-.019,.063),(.02,.064)],X,10)


def deck(a):
    rows=np.linspace(.0,1.,14)
    # Y values at the centre of the scarlet streaks. The wood is
    # slightly crowned at the exposed end, where it meets the cockpit.
    q=[]
    for t in rows:
        z=-1.291+1.141*t
        w=.351+.122*t+.024*t*t
        h=.557+.638*t-.051*t*t
        q.append([[u*w,h-.021*u*u,z] for u in (1.,.876,.531,.426,.106,-.106,-.426,-.531,-.876,-1.)])
    q=np.array(q)
    q=trace.form(q,"roof",.028,lock=np.abs(q[:,:,0])>.335,fair=.241,tension=.257)
    h=a.leaf('bonnet','Battery lid',(0,1.111,-.141),X,1.047)
    # The first board is bolted down under the two lamp brackets. Split
    # the stripes across it so only the unencumbered boards swing up.
    fixed=q[:4].copy()
    fixed[-1]+=np.array([0.,-.009,-.017])
    q=q[3:]
    def lid(part,q):
        stripes=np.zeros((len(q)-1,len(q[0])-1),bool)
        stripes[:,[3,-4]]=True
        uv=paint_uv(q)
        part.grid(tool_red,q,uv,cells=stripes)
        part.grid(pine,q,uv,cells=~stripes)
        outline=edge(q)
        skin(part,oak,[outline-.039*Y,outline])
        skin(part,pine,q-.039*Y,True)
    lid(a,fixed)
    lid(h,q)
    tube(h,pine,q[-1],.012,5)
    chip(h,q[-1],332,17,.005,Y)
    for s in (-1,1):
        for i in [1,-2]:
            v=q[i,1 if s>0 else -2]
            button(h,polished,v,Y,.028,.012,9)
        inset_hinge(a,h,s*.22,-Z*.015,-Y*.068+Z*.018,radius=.004)
        skin(a,tool_red,[[[s*x,y,-1.305] for x in (.037,.15)] for y in (.362,.501)],s>0)
    # A pocket for two high drain cells and nickel contact springs.
    p=a.inside
    block(p,gun,[0,.443,-.649],[.584,.077,.597],.023)
    for s in (-1,1):
        c=np.array([.15*s,.574,-.627])
        turn(p,midnight if s<0 else watermelon,c,[(-.268,0.),(-.269,.093),(-.258,.105),
             (.256,.105),(.273,.091),(.271,0.)],s*Z,14)
        turn(p,gold,c,[(.166,.109),(.265,.11),(.273,.093),(.278,.05),(.321,.047),(.321,0.)],s*Z,14)
        turn(p,gunlight,c,[(-.286,.0),(-.284,.093),(-.228,.114)],s*Z,14)
        tube(p,wire,[[s*.149,.574,-.356],[s*.218,.749,-.281],[s*.362,.557,-.451]],.014,6)
        block(p,gunlight,[.0,.534,-.633+s*.327],[.452,.147,.025],.013)
    block(a,oak,[.0,.731,-.115],[.884,.639,.061],.017)


def pennant(a):
    # A proper captive socket, spring ferrule and two-sided cloth pennant.
    c=np.array([.0,1.161,1.149])
    block(a,iron,[.0,1.094,1.146],[.123,.133,.125],.019)
    flag=a.leaf("flag","Pennant",c+Y*.047,X,.325)
    p=c+Y*.089
    b=c+Y*.493+.055*Z
    profile=[(-.078,.076),(.011,.059),(.019,.051)]
    a1=pennant_socket(a,flag,gold,profile,steel,b)
    button(flag,gold,p,a1,.037,.023,8)
    oval(flag,gold,b,[.061]*3,n=9)
    for t in (-1,1):
        q=[[[x+t*.004,y,z] for y in [lo,hi]] for x,z,lo,hi in
            [(0.,1.195,1.337,1.603),(.024,1.267,1.343,1.578),(.063,1.35,1.368,1.533),
             (.117,1.467,1.421,1.497),(.127,1.557,1.438,1.447)]]
        skin(flag,midnight,q,t<0)

def soapbox(m):
    a=die(m)
    box(a,m)
    deck(a)
    pennant(a)
    # Separate bolsters with full channel seams following the seat back.
    for z in (.394,.659):
        block(a,oak,[0,.495,z],[.714,.191,.081],.01)
    seat(a,[0,.666,.743],.762,.628,.52,backrest,berry,False)
    for i in range(-2,3):
        q=rot_x(.24)
        v=np.array([.135*i,.669,.773])
        rounded(a,berry,v+q[1]*.328-q[2]*.075,[.138,.613,.132],.064,q,1)
    for i in range(4):
        rounded(a,berry,[0,.713,.321+i*.116],[.69,.105,.116],.049,None,1)
    gauges(a,m,.641,.233,.025)
    pedals(a,m,.406,-.136,1.71)
    return a
