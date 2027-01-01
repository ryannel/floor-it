"""Stamped toy aeroplanes and bath windups made with the six cars' enamel tools.

Motion happens in Thrum. Origin is the centre of lift or the waterline.
The separate crank, empennage and propeller share a fixture in each series.
"""
from rooms import *
from foundry import (finish,green_rim,gun,chrome,rouge,butter,porcelain,leather,ink,scarlet,
                     amber,turquoise,polished,plum,lilac,elastic,pane,rim_black)
from castings import biscuit,mustard
from deliver import split,data

lamp_green=sw("Wing light",0x58ff98,.23,.08,.92)
lamp_red=sw("Port light",0xff3514,.23,.12,.88)
brass=sw("Wind-up brass",0xd58d31,.273,.812)
accent=[porcelain,rouge,porcelain,green_rim,porcelain,mustard]
numbers=["8","1","3","4","5","6"]

def collar_press(a,m,z,r,w,y=.31):
    a.revolve(m,Y*y+Z*z,[(-w*.5,r*.95),(-w*.36,r),(w*.36,r),(w*.5,r*.95)],Z,21)

def stripes(a,k,y,zc,span,chord):
    # Contrast paint wraps over both rolled edges.
    for sign0 in (-1,1):
        for d in (0.,.131) if k in (0,4) else (.03,):
            rounded(a,accent[k],(sign0*(span*.717+d),y+.025,zc),(.078 if k in (0,4) else .183,.103,chord),.052,q=2)
        b=np.array([sign0*(span-.08),y+.018,zc])
        a.ball(lamp_green if sign0>0 else lamp_red,b,(.043,.053,.083),9,5)
    decal(a,label(numbers[k],0x181312,0xffefd7,roundel=True),np.array([-.922,y+.082,zc]),X*.36,-Z*.36)

def wing(a,k,h,z,span,chord,m):
    sections=[(-span,.052,-.009,.039),(-span+.067,chord*.381,-.021,.067),
              (-span+.181,chord*.453,-.031,.076),(-.49,chord*.5,-.047,.082),
              (.49,chord*.5,-.047,.082),(span-.181,chord*.453,-.031,.076),
              (span-.067,chord*.381,-.021,.067),(span,.052,-.009,.039)]
    w=Assembly("Leading edge")
    loft(w,m,sections,sides=16,power=2.57)
    a.join(w,Y*h+Z*z,rot_y(pi*.5))
    stripes(a,k,h,z,span,chord*.967)

def tail(a):
    loft(a,porcelain,[(-.1,.017,-.021,.154),(.032,.042,-.031,.384),(.133,.047,-.018,.513),
        (.217,.042,-.019,.539),(.282,.034,.011,.51),(.297,.023,.127,.445)],sides=10,power=3.)
    for sign0 in (-1,1):
        decal(a,label("8",0x92150c,roundel=False),np.array([.046*sign0,.376,.159]),-sign0*Z*.143,Y*.149)
    rounded(a,rouge,(0.,.214,.264),(.081,.389,.072),.03,rot_x(.034))

def prop(a):
    a.revolve(chrome,Y*0.,[(-.186,.002),(-.156,.057),(-.122,.086),(-.076,.103),(-.039,.109),(.018,.1),(.027,.009)],Z,20)
    for i in range(2):
        t=i*pi
        b=Assembly("Balsa")
        loft(b,rim_black,[(0.,.054,-.031,.024),(.24,.081,-.016,.031),(.538,.066,-.019,.023),(.621,.037,-.013,.018)],sides=12)
        loft(b,butter,[(.537,.066,-.021,.025),(.618,.051,-.017,.02),(.651,.022,-.007,.014)],sides=12)
        a.join(b,Y*0.,rot_z(.257)@rot_x(-pi*.5)@rot_z(t))

def wind(a):
    cyl(a,brass,Y*.159,.043,.366,Y,13)
    for i in (-1,1):
        hoop(a,brass,Y*.352+X*.161*i,.149,.046,Z,14,7)
    a.ball(brass,Y*.317,(.066,.084,.057),13,6)

def pilot(a,z,y,m):
    # Rolled gasket, open bucket, edge tape, old pilot helmet and two earpieces.
    c=Z*z+Y*y
    a.ball(ink,c,(.272,.049,.368),19,6)
    a.ball(leather,c+Z*.218+Y*.05,(.206,.16,.099),14,7)
    a.ball(m,c+Z*.083+Y*.094,(.171,.177,.181),16,10)
    for sign0 in (-1,1):
        cyl(a,gun,c+Z*.088+Y*.117+X*sign0*.151,.093,.069,X,13)
        cyl(a,chrome,c+Z*.088+Y*.117+X*sign0*.186,.061,.021,X,13)
        a.ball(ink,c+Y*.144+Z*(-.053)+X*sign0*.066,(.08,.055,.057),11,5)
    foil(a,c-Z*.182,.24,.221)
def foil(a,c,w,h):
    t=np.linspace(-1.36,1.36,14)
    y=np.linspace(0.,1.,6)
    u,v=np.meshgrid(t,y)
    taper=1.-.216*v
    p=c+np.stack([w*taper*np.sin(u),h*v*(1.-.202*u**2),-.149*taper*np.cos(u)+.092*v],-1)
    n=unit(np.stack([np.sin(u),np.cos(u)*.53,-np.cos(u)],-1))
    a.grid(pane,p,np.stack([u,v],-1),n)
    for row in [p[-1],p[:,0],p[:,-1]]:line(a,chrome,row,.013,6)
    
def snack(a,y,scale):
    b=Assembly("Sausage")
    a0=[(-1.246,.011,.144,.171),(-1.217,.107,.041,.262),(-1.126,.21,-.062,.364),(-.975,.26,-.093,.413),(-.38,.276,-.105,.451),(.619,.269,-.117,.423),(1.074,.243,-.094,.413),(1.188,.141,.04,.301),(1.247,.037,.089,.169)]
    loft(b,finish[5],a0,sides=16)
    for j in (-1,1):
        h=Assembly("Bun")
        loft(h,biscuit,[(-1.123,.042,.053,.117),(-1.051,.174,-.087,.272),(-.866,.229,-.113,.321),(.729,.234,-.113,.329),(.991,.196,-.072,.281),(1.099,.042,.051,.157)],sides=15)
        b.join(h,X*.315*j)
    t=np.linspace(-.997,.564,92)
    x=.113*np.sin((t+1.)*13.7)
    line(b,mustard,list(zip(x,.469-.056*t**2-x*x*1.65,t)),.057,8)
    a.join(b,Y*y,np.eye(3)*scale)

def plane(k):
    m=finish[k]
    trim=accent[k]
    a=Assembly("Wind Flyer "+numbers[k])
    # A pressed fuselage with separate nickel rings at the crankcase.
    loft(a,m if k!=5 else biscuit,[(-1.268,.252,.045,.576),(-1.181,.298,.012,.606),(-.99,.324,-.016,.641),
        (-.54,.332,-.043,.663),(-.071,.316,-.035,.652),(.33,.282,.027,.598),(.72,.179,.121,.511),
        (1.202,.101,.224,.438),(1.355,.087,.234,.424),(1.438,.028,.301,.357)],sides=20)
    collar_press(a,chrome,-1.23,.292,.093)
    collar_press(a,trim,-1.074,.331,.089)
    for i in range(12):
        t=i*tau/12.
        off=(X*cos(t)+Y*sin(t))*.25+Y*.311
        cyl(a,gun,off-Z*1.268,.043,.105,Z,9)
        cyl(a,polished,off-Z*1.326,.024,.021,Z,9)
    if k==5:
        snack(a,.392,.921)
    else:
        pilot(a,.143,.632,trim)
    if k==4:
        loft(a,m,[(-.947,.3,.19,.276),(-.776,.423,.172,.302),(.397,1.762,.16,.284),
                 (.562,1.89,.17,.28),(.697,1.861,.174,.256),(.822,.503,.163,.248)],sides=28,power=6.)
        for side in (-1,1):
            rounded(a,porcelain,(side*1.003,.279,.119),(.122,.04,1.424),.021,rot_y(side*.836))
            a.ball(lamp_green if side>0 else lamp_red,(side*1.797,.262,.567),(.051,.046,.091),9,5)
    else:
        wing(a,k,.125,-.337,1.864,.709,m if k!=5 else biscuit)
    if k in (0,1,5):
        h=1.044 if k==5 else .924
        wing(a,k,h,-.592,1.973,.634,m)
        for side in (-1,1):
            for dz in (-.188,.168):
                a.bar(chrome,[side*1.304,.185,-.337+dz],[side*1.407,h,-.592+dz],.035,9)
                a.bar(gun,[side*.354,.184,-.337+dz],[side*1.407,h,-.592+dz],.009,5)
                a.bar(gun,[side*1.304,.189,-.337+dz],[side*.253,h,-.592+dz],.009,5)
                a.bar(chrome,[side*.18,.501,-.34+dz],[side*.377,h,-.592+dz],.023,8)
    b=Assembly("Elevator")
    loft(b,m,[(-.772,.05,-.015,.009),(-.665,.148,-.025,.022),(0.,.191,-.038,.052),
              (.665,.148,-.025,.022),(.772,.05,-.015,.009)],sides=12,power=2.51)
    a.join(b,Y*.344+Z*1.16,rot_y(pi/2))
    for side in (-1,1):
        rounded(a,trim,(side*.554,.35,1.16),(.108,.077,.321),.034)
        if k==3:
            pontoon=Assembly("Float")
            loft(pontoon,m,[(-1.107,.023,-.01,.021),(-.891,.136,-.146,.089),(-.443,.171,-.166,.114),
                 (.719,.136,-.16,.093),(.988,.06,-.03,.024)],sides=14,power=3.)
            a.join(pontoon,[side*.58,-.406,0.])
            for z in (-.586,.392):a.bar(chrome,[side*.58,-.412,z],[side*.19,.156,z],.033,8)
            rounded(a,green_rim,(side*.58,-.389,.116),(.354,.096,.441),.044)
        elif k==1:
            a.revolve(rouge,np.array([side*.862,.074,-.134]),[(-.638,.008),(-.494,.106),(-.341,.14),(.502,.146),(.679,.097)],Z,13)
            for z in (-.343,.281):cyl(a,elastic,[side*.862,.074,-.127+z],.15,.049,Z,15)
        elif k!=4:
            for z in (-.749,-.091):
                a.bar(chrome,[side*.432,-.237,-.407],[side*.163,.185,z],.029,9)
            cyl(a,ink,[side*.441,-.255,-.416],.174,.116,X,16)
            cyl(a,trim,[side*.441,-.255,-.416],.112,.129,X,16)
    return a
def hull(a,m,trim,k):
    nose=.15 if k in (0,5) else .034
    pts=[(-1.436,nose,.087,.33),(-1.33,.291,-.08,.369),(-1.1,.513,-.207,.336),(-.643,.706,-.298,.327),
         (-.012,.749,-.333,.295),(.71,.731,-.304,.276),(1.142,.59,-.267,.257),(1.236,.523,-.196,.22)]
    loft(a,m,pts,power=3.639,sides=20)
    loft(a,trim,[(z,r+.018,y-.084,y+.012) for z,r,_,y in pts],sides=20,power=4.26)
    for i in (-1,1):
        a.ball(lamp_red if i<0 else lamp_green,(i*.745,.284,-.278),(.053,.081,.083),11,7)
        cyl(a,chrome,[i*.333,.062,1.235],.089,.157,Z,14)
        cyl(a,ink,[i*.333,.062,1.305],.061,.026,Z,14)
def bath(k):
    m=finish[k]
    trim=accent[k]
    a=Assembly("Soap Boat "+numbers[k])
    if k==1:
        part(a,duck,Y*.018,np.eye(3)*.948,butter)
        # A postal hat with a black peak and a gold pin.
        cyl(a,rouge,[0.,1.562,-.39],.385,.216,Y,21)
        cyl(a,gun,[0.,1.495,-.414],.397,.085,Y,21)
        a.ball(rim_black,(0.,1.456,-.712),(.376,.043,.236),16,6)
        a.ball(brass,(0.,1.594,-.767),(.075,.067,.039),10,6)
    elif k==3:
        # Grape becomes a real eight-legged bath toy.
        a.ball(plum,(0.,.516,-.14),(.805,.869,.812),25,13)
        for j in range(8):
            phi=tau*j/8
            limb=Assembly("Webbed foot")
            p=np.array([[0.,.279,.339],[.039,.176,.606],[.093,.146,.891],[.177,.209,1.071],[.189,.303,1.148]])
            line(limb,plum,p,.167,11)
            limb.ball(plum,p[-1],(.168,.164,.172),12,7)
            for i in range(3):limb.ball(lilac,p[1+i]-Y*.112,(.121,.089,.133),9,5)
            a.join(limb,-Z*.059,rot_y(phi))
        for i in (-1,1):
            c=X*.318*i+Y*.769-Z*.838
            a.ball(porcelain,c,(.18,.208,.153),15,9)
            a.ball(ink,c-Z*.116,(.107,.127,.089),13,7)
            a.ball(china,c+Y*.052-Z*.193,(.035,.037,.026),7,4)
        line(a,ink,[(-.196,.513,-.943),(-.096,.44,-.956),(0.,.411,-.961),(.096,.44,-.956),(.196,.513,-.943)],.024)
        a.ball(green_rim,[0.,1.261,-.223],(.56,.233,.557),18,10)
        rounded(a,green_rim,[0.,1.21,-.739],(.849,.091,.437),.042)
        a.ball(green_rim,[0.,1.488,-.223],(.071,.061,.071),9,6)
    else:
        hull(a,m,trim,k)
        if k==0:
            # Little harbour tug, rope bumper, windows and a candy-striped stack.
            rounded(a,porcelain,(0.,.457,-.251),(.974,.437,1.217),.094)
            for i in (-1,1):
                for z in (-.583,-.128):
                    c=X*.489*i+Y*.463+Z*z
                    cyl(a,brass,c,.134,.03,X,14)
                    cyl(a,ink,c+.023*X*i,.106,.019,X,14)
                for z in (-.317,.371):
                    c=X*.725*i+Y*.194+Z*z
                    hoop(a,ink,c,.171,.058,X,19)
                    a.bar(elastic,c+Y*.164,c+Y*.26-X*.219*i,.021,7)
                rounded(a,turquoise,[.357*i,.821,-.43],(.076,.48,.573),.029)
                rounded(a,turquoise,[.366*i,.821,-.121],(.076,.469,.074),.029)
            rounded(a,rouge,(0.,1.047,-.413),(.935,.102,.824),.047)
            rounded(a,gun,(0.,.751,-.486),(.491,.286,.188),.042)
            for sign0 in (-1,1):
                h=Y*.926-Z*(.765 if sign0<0 else .094)
                decal(a,pane,h,X*.646*sign0,Y*.217)
            cyl(a,rouge,(0.,.808,.305),.222,.879,Y,18)
            cyl(a,porcelain,(0.,1.025,.305),.23,.139,Y,18)
            cyl(a,ink,(0.,1.212,.305),.276,.116,Y,18)
            decal(a,label("8",0x211c11,0xffefcb,roundel=True),np.array([0.,.383,-1.126]),X*.334,-Z*.334)
        elif k in (2,4):
            pilot(a,-.117,.414,trim)
            for sign0 in (-1,1):
                rounded(a,trim,(sign0*.157,.342,-.861),(.112,.036,.979),.021,rot_x(.059))
                if k==4:
                    rounded(a,m,(sign0*.543,.531,.542),(.083,.651,.248),.04,rot_x(-.232))
                    rail=Assembly("Sponson")
                    loft(rail,m,[(-1.467,.036,.076,.217),(-1.17,.179,-.119,.281),(-.373,.218,-.163,.308),(.316,.19,-.144,.31),(.987,.112,-.127,.211)],sides=14,power=3.11)
                    a.join(rail,X*.788*sign0)
                else:
                    for z in (.156,.369,.582):
                        cyl(a,chrome,[sign0*.504,.393,z],.081,.343,Y-Z*.36,11)
                        cyl(a,ink,[sign0*.504,.56,z-.063],.059,.024,Y-Z*.36,11)
            if k==4:rounded(a,m,(0.,.864,.613),(1.676,.084,.359),.041,rot_x(-.115))
        elif k==5:
            snack(a,.316,1.)
            for i in (-1,1):
                hoop(a,porcelain,[.729*i,.296,-.156],.236,.082,X,21)
                for j in range(4):
                    v=np.array([0.,cos(j*pi/2)*.236,sin(j*pi/2)*.236])
                    cyl(a,rouge,X*.729*i+Y*.296-Z*.156+v,.087,.112,np.cross(X,v),9)
    # A clockwork mechanism. Same receiver for all six keys, including the duck.
    cyl(a,gun,(0.,.392,.966),.13,.683,Y,13)
    cyl(a,brass,(0.,.736,.966),.106,.094,Y,15)
    return a

def export():
    for m,fn in [("spinner",prop),("rudder",tail),("clockwork",wind)]:
        a=Assembly(m)
        fn(a)
        save(pack(a),"flight",m)
    start=0
    code="// Transparent inserts in aircraft and bath toys, generated by tools/floaters.py.\npub const PORTS:[(usize,usize);12]=[\n"
    buf=bytearray()
    for prefix,factory in (("wing",plane),("boat",bath)):
        for k in range(6):
            a=factory(k)
            buf.extend(data(split(a,pane,"Clear celluloid")))
            code+=f"    ({start},{len(buf)}),\n"
            start=len(buf)
            save(pack(a),"flight",prefix+str(k))
    (HOME/"src/ports.bin").write_bytes(buf)
    (HOME/"src/ports.rs").write_text(code+"];\n")

if __name__=="__main__":
    export()
