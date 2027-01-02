"""Whistle. Cast steam engine, sprung trolley and geared winding bow."""
from tracing import *

coal = worn("Firebox", "paint", 3, 0x231F20, 0.412)
oldgold = sw("Baked brass", 0xB97521, 0.334, 0.722)
pin_red = sw("Brake lacquer", 0x970D0B, 0.243, 0.441)
red=worn("Signal red","paint",2,0xC2200E,.307)
edge_red=sw("Baked oxide",0xAB1B0E,.342,.417)
measure=Trace(11)


def balloon(d):
    body=Assembly("Locomotive balloon")
    def layer(colour,points,n=17):
        turn(body,colour,[0,0,0],[(d.h*x,d.r*y) for x,y in points],X,n)
    layer(tyre_paint(True),[(-.952,.44),(-.993,.768),(-.839,.904),(-.56,.954),
                    (.0,.969),(.565,.953),(.861,.904),(.991,.774),(.996,.539)],25)
    # Short rounded blocks moulded into the rubber give the train
    # a distinct cross tread. Preserve the rolling diameter at the crown.
    for j in range(18):
        t=tau*j/18
        for row in (-1,0,1):
            skew=.041 if row else 0.
            length=d.r*sin(pi/18)*.856
            height=d.r*(.032 if row==0 else .047)
            y=sqrt((d.r*(1.-abs(row)*.017))**2-length**2)-height
            ang=t+skew
            frame=np.diag([1.,height/.031,length/(.062*.898)])@rot_x(ang)
            tread_block(body,tyre_paint(True),[row*.616*d.h,y*cos(ang),y*sin(ang)],frame,d.h*.301)
    layer(oldgold,[(.961,.563),(1.022,.558),(1.051,.514),(.987,.436),(.881,.341)])
    layer(chrome,[(1.025,.527),(1.067,.501),(1.078,.454),(.985,.435),(.954,.367),(1.013,.304)])
    layer(gun,[(1.014,.31),(1.04,.278),(1.012,.219)])
    layer(polished,[(1.037,.272),(1.15,.235),(1.211,.144),(1.216,.0)])
    ball=d.axle*.974
    turn(body,gun,[0]*3,[(ball,0.),(ball*.708,ball*.708),(0.,ball),
       (-d.h*.48,d.r*.271),(-d.h*.952,d.r*.44)],X,9)
    return body


def drum(a, model):
    # The cylinder is pressed in rings over the sampled outer jacket.
    # Leave an uninterrupted seat for each of the four brass bands.
    c=1.057
    theta=np.linspace(0,tau,26)
    rings=[]
    for z,b in [(-.861,.342),(-.799,.351),(-.695,.356),(-.543,.352),
               (-.381,.352),(-.251,.351),(-.123,.351),(.061,.35),
               (.168,.344),(.289,.346),(.368,.363)]:
        rings.append(np.c_[b*np.cos(theta),c+b*np.sin(theta),theta*0.+z])
    rings=measure.form(rings,"side",.022,fair=.226,tension=.179)
    mask=rings[:,:,1]<c
    rings=measure.form(rings,"roof",.017,lock=mask,fair=.317)
    skin(a,engine_green,rings)
    for z in (-.782,-.381,.028,.314):
        turn(a,gold,[0,c,z],[(-.038,.344),(-.033,.365),(-.028,.374),
              (.023,.374),(.036,.361),(.038,.344)],Z,21)
    # A domed brass end plate with a hatch below the bulb.
    front=np.array([0.,c,-.904])
    turn(a,oldgold,front,[(-.133,.344),(-.086,.375),(-.031,.382),
                           (.007,.365),(.016,.338),(.007,.31),(-.038,.293),(-.043,0.)],-Z,24)
    turn(a,gold,front,[(-.022,.363),(.008,.354),(.03,.318),(.024,.282),(.009,.25),
                       (.021,.073),(.017,0.)],-Z,23)
    for i in range(10):
        az=tau*i/10
        p=front-Z*.024+(.307*X*sin(az)+.307*Y*cos(az))
        button(a,gold,p,-Z,.018,.023,7)
    inner=front-Y*.085-Z*.032
    turn(a,oldgold,inner,[(-.032,.201),(.021,.198),(.036,.175),(.037,.155),(.021,.127),(.01,.121)],-Z,19)
    stud(a,slate,inner,-Z,.123,.012,16)
    for j in (-1,0,1):
        block(a.inside,coils,inner + [0,.061*j,-.025],(.194,.017,.031))
    cover=a.leaf('firebox','Boiler door',[-.17,.972,-.98],Y,np.deg2rad(77.))
    inset_hinge(a,cover,0.,-Z*.014,Z*.016,radius=.003,half=.012)
    turn(cover,oldgold,inner,[(.048,0.),(.048,.15),(.056,.179),(.078,.132),
                            (.073,.103),(.081,.082),(.083,.0)],-Z,19)
    turn(cover,gold,inner,[(.082,.079),(.099,.075),(.106,.06),(.103,.032),(.094,.0)],-Z,13)
    for j in range(6):
        p=inner+X*.137*sin(j*tau/6)+Y*.137*cos(j*tau/6)-Z*.072
        button(cover,gold,p,-Z,.012,.008,6)
    p=np.asarray(model.head)
    turn(a,oldgold,p,[(-.219,.118),(-.183,.156),(-.058,.175),(-.016,.181),(.001,.161)],-Z,18)
    lamp(a,p,-Z,.14,n=17)
    turn(a,gold,p,[(-.032,.164),(.023,.16),(.025,.131),(.017,.116)],-Z,18)
    stack=np.array([.0,1.44,-.632])
    turn(a,coal,stack,[(-.056,.139),(.097,.136),(.126,.159)],Y,19)
    turn(a,gold,stack,[(.106,.138),(.115,.148),(.146,.139),(.283,.154),(.391,.19),
                       (.419,.228),(.455,.237),(.476,.209),(.472,.176),
                       (.366,.154),(.192,.126)],Y,20)
    turn(a,oldgold,stack,[(.423,.219),(.442,.241),(.455,.236)],Y,21)
    turn(a,slate,stack,[(.341,.153),(.171,.121),(.125,.0)],Y,18)
    dome=np.array([0.,1.379,.123])
    turn(a,coal,dome,[(-.048,.154),(.044,.159),(.073,.123)],Y,16)
    turn(a,gold,dome,[(.022,.127),(.06,.168),(.103,.157),(.128,.138),(.212,.126),
                      (.247,.109),(.267,.069),(.276,0.)],Y,18)
    stud(a,oldgold,dome+.272*Y,Y,.046,.039,9)
    for s in (-1,1):
        # The chrome brake cylinders are mounted just above the front wheels.
        cyl0=np.array([s*.361,.829,-.721])
        turn(a,chrome,cyl0,[(-.023,.0),(-.023,.072),(-.007,.086),(.026,.086),
                 (.04,.065),(.544,.065),(.592,.076),(.663,.071)],Z,12)
        block(a,red,(s*.346,.768,.119),(.142,.347,.533),.043)
        badge(a,edge_red,(s*.421,.773,.128),-s*Z,Y,.497,.279,.016,.009)
        for z in (-.064,.324):
            for y in (.675,.871):
                button(a,gold,[s*.428,y,z],s*X,.016,.015,7)

def key(a):
    # Two real punched holes with turned inner surfaces. The winding bow
    # must pass between the rear cheek and the inboard edge of the tyre.
    p = np.array([-0.485, 1.141, 0.815])
    stud(a, slate, p + X * 0.111, -X, 0.091, 0.074, 12)
    turn(
        a,
        gold,
        p,
        [
            (-0.05, 0.072),
            (-0.031, 0.057),
            (-0.024, 0.033),
            (-0.025, 0.026),
            (-0.05, 0.026),
        ],
        -X,
        14,
    )
    b = a.spindle("wind", "Winding bow", p, -X, -0.385)
    turn(
        b,
        brass,
        p,
        [
            (-0.032, 0.019),
            (-0.014, 0.017),
            (-0.013, 0.051),
            (0.017, 0.054),
            (0.024, 0.043),
            (0.024, 0),
        ],
        -X,
        13,
    )
    block(b, gold, p + Z * 0.139, (0.04, 0.094, 0.279), 0.013)
    for s in (-1, 1):
        c = p + Y * s * 0.102 + Z * 0.355
        turn(
            b,
            gold,
            c,
            [
                (-0.017, 0.063),
                (-0.02, 0.108),
                (-0.013, 0.122),
                (0.013, 0.122),
                (0.02, 0.109),
                (0.017, 0.066),
                (0.011, 0.058),
                (-0.012, 0.058),
                (-0.017, 0.063),
            ],
            X,
            17,
        )
        block(
            b,
            gold,
            p + Z * 0.244 + s * Y * 0.047,
            (0.041, 0.104, 0.116),
            0.021,
            rot_x(-s * 0.532),
        )


def pilot(a):
    # The photographed skirt sweeps well back round the boiler. Use the
    # lateral profile at the two cast rims, then connect corresponding ribs.
    def edge_at(x,upper):
        u=abs(x)
        if upper:
            return [x*.319,.603,-1.053+.166*u**1.69]
        return [x*.464,.205-.015*u,-1.382+.424*u**1.589]
    for upper,r in ((False,.046),(True,.063)):
        line=np.array([edge_at(u,upper) for u in np.linspace(-1.,1.,15)])
        tube(a,red,line,r,8)
        tube(a,oldgold,line+Y*r*.515-Z*r*.653,.007,4)
        for s in (-1,1):
            a.bar(iron,edge_at(s,upper),[s*.253,.482,-.852],.026,7)
    for u in np.linspace(-.987,.987,9):
        a.bar(red,edge_at(u,False),edge_at(u,True),.043,7)
    block(a,red,[.0,.608,-.88],(.593,.15,.273),.046)
    for s in (-1,1):
        button(a,brass,[s*.255,.613,-.992],-Z,.023,.014,8)


def cab(a,model):
    # Open back. Curved stiles and a shallow barrel roof above the driver's bench.
    cap(a,red,[(.486,.757,.353,.389,.074),(.561,.759,.395,.439,.053),
          (.907,.763,.402,.433,.064),(.936,.76,.383,.409,.059)],n=3)
    a.box(walnut,[0.,.951,.746],(.738,.048,.783))
    for s in (-1,1):
        block(a,red,[s*.368,.985,.752],(.095,.592,.798),.041)
        block(a,red,[s*.398,1.423,1.083],(.082,.633,.147),.028)
        block(a,red,[s*.388,1.405,.398],(.096,.715,.142),.036)
        q=np.array([[[s*(x-.007*(u-.5)**2),y,.423+.664*u] for u in (0.,.219,.5,.821,1.)]
                    for x,y in [(.427,1.246),(.433,1.373),(.441,1.554),(.439,1.718)]])
        arc_glass(a,red,q[:,::-s],s*X,.086,.055,.043,edge_red)
        line=np.array([[s*.422,.814,.385],[s*.425,1.206,.379],[s*.427,1.733,.39]])
        tube(a,edge_red,line,.013,6)
        for z in (.421,1.091):
            for y in (1.17,1.698):button(a,oldgold,[s*.435,y,z],s*X,.012,.021,6)
    block(a,red,[0.,1.183,.403],(.782,.461,.131),.046)
    front_seal(a,red,lambda u: [u*.376,1.399,.336],lambda u: [u*.39,1.748,.346],True)
    block(a,red,[0.,1.723,1.083],(.765,.13,.117),.025)
    seat(a,[0.,1.055,.938],.447,.461,.288,saddle,caramel)
    gauges(a,model,.626,.135,-.04)
    pedals(a,model,.975,.552,.815)
    a.bar(brass,(.236,.968,.533),(.236,1.337,.65),.022,7)
    oval(a,edge_red,(.236,1.334,.649),(.047,.046,.047),n=8,t=4)
    rows=[]
    for z,b,t in [(1.238,.48,1.884),(1.205,.513,1.883),(1.128,.532,1.899),
               (.938,.534,1.931),(.741,.534,1.937),(.549,.524,1.926),
               (.409,.516,1.899),(.316,.516,1.87),(.291,.485,1.884)]:
        u=np.linspace(-1.,1.,15)
        rows.append(np.c_[u*b,t-.144*u*u,z+(.024 if z<.626 else -.024)*u**6])
    sheet=measure.form(rows,"roof",.034,fair=.292,tension=.18)
    line=edge(sheet)
    inner=sheet.copy()
    inner[:,:,1]-=.072
    skin(a,leather,inner,True)
    lip=edge(inner)
    skin(a,red,[lip,lip+.031*Y])
    tube(a,red,lip+.017*Y,.021,6)
    rolled=line.copy()
    rolled[:,1]-=.018
    skin(a,coal,sheet)
    skin(a,coal,[lip+.03*Y,rolled,line])
    tube(a,oldgold,rolled-Y*.015,.006,5)
    chip(a,line,214,21,.005)
    badge(a,red,[0.,.682,1.193],X,Y,.764,.309,.047,.019)
    for s in (-1,1):
        lamp(a,[s*.254,.705,1.213],Z,.106,scarlet,12)
        for y in (.591,.802):
            stud(a,oldgold,[s*.166,y,1.216],Z,.014,.012,7)
    key(a)


def whistle(model):
    a = die(model)
    subframe(a, model, 0.438)
    # Riveted boiler cradle, two brass bands and a stepped gearbox
    # between the axles, under the drive for the key.
    chassis.backbone(a,model.d,.252,.283,frame=iron)
    chassis.sump(a,[0,.252,.455],.323,.386,.046,chassis.zinc,fins=4)
    for z in (-.234,.175):
        a.box(oldgold,[0,.251,z],[.496,.034,.057])
        for s in (-1,1):
            chassis.bolt(a,.178*s,.234,z,.023,s*.717)
    chassis.flutes(a,.252,.0,.78,.062,count=1,metal=iron)
    for s in (-1, 1):
        block(a, gun, [s * 0.204, 0.433, 0.072], (0.171, 0.243, 1.741), 0.061)
        # A pair of pipes curves down from the frame, under the cab floor.
        tube(a,iron,[[s*.21,.422,.813],[s*.227,.371,.923],
                     [s*.247,.353,.988],[s*.247,.353,1.045]],.042,8)
        stud(a,gun,[s*.247,.353,1.003],Z,.052,.025,9)
        # A cast axle box and bosses left and right of the frame.
        for j in (0,2):
            d=model.d
            h=d.radius(j)
            z=d.hub(j)[2]
            stud(a,gun,[s*.193,h,z],s*X,.113,.148,11)
            stud(a,iron,[s*.268,h+.037,z],s*X,.065,.117,10)
        bar0 = np.array([s * 0.315, 0.421, -0.456])
        bar1 = np.array([s * 0.332, 0.436, 0.634])
        a.bar(chrome, bar0, bar1, 0.045, 7)
        stud(a, iron, bar0, s * X, 0.086, 0.049, 11)
        stud(a, iron, bar1, s * X, 0.086, 0.049, 11)
    press(
        a,
        base,
        [
            (-0.962, 0.574, 0.306, 0.133, 0.067),
            (-0.694, 0.607, 0.309, 0.173, 0.066),
            (0.903, 0.604, 0.312, 0.17, 0.052),
        ],
    )
    drum(a, model)
    pilot(a)
    cab(a, model)
    return a
