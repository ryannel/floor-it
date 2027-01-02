"""Rivals from the second and third trays. Captured silhouettes guide a new set of sprung castings.

A Model is shared between the garage, illustration, interactive race parts,
portable animated glTF, and inspection. The ID selects running gear tuning.
No reference mesh enters this module.
"""

from bench import GUESTS
from rival_press import *
from dataclasses import dataclass

NOTES = """FLOOR IT!   /   The visitors

Select the empty at the root of a toy's collection and open Custom Properties.
Distance rolls the wheels and drives any wound mechanism. Rack steers
the front wheels and both trucks under the skate. The fire engine's rear
axles rock on two walking beams. Travel_FL, FR, RL and RR articulate each corner. Pitch, roll
and ride act on the body. Lamps and brake control separate light circuits.
Controls beginning open_ go from zero to one. The glass and trim follow
each panel as it swings on its recessed pivots.

These toys are challengers in Pillow Fort. Your toy box still has six places.
"""


def spokes(d):
    """Blue Streak’s stamped spokes, hollow rim and hub nut."""
    a=Assembly("Spoked wheel")
    r,h=d.r,d.h
    r0=.676
    profile=[(-.921,r0),(-.987,.837),(-.773,.944),(-.429,1.),(.39,1.),
             (.762,.973),(.969,.889),(.931,r0)]
    turn(a,tyre_paint(False),[0]*3,[(x*h,y*r) for x,y in profile],X,24)
    mat=gold
    rim=[(-.917,r0-.026),(-.829,r0+.043),(.837,r0+.043),(.982,r0),
         (.923,r0-.046),(.635,r0-.077),(-.728,r0-.077),(-.917,r0-.026)]
    # The tyre closes the two outside faces of the rim channel.
    rim=rim[2:]+[rim[1]]
    turn(a,mat,[0]*3,[(x*h,y*r) for x,y in rim],X,20)
    # Deep hollow on the axle side leaves space for the turning upright.
    ball=d.axle*.974
    turn(a,gold,[0]*3,[(ball,0.),(ball*.716,ball*.716),(.0,ball),
         (.0,.144*r),(-.51*h,.19*r),(-.51*h,.219*r),(.512*h,.229*r),(.781*h,.18*r),(.782*h,.0)],X,10)
    for i in range(12):
        q=rot_x(tau*i/12)
        # The casting widens at both ends where each spoke joins its
        # hub and rolls over into the polished lip, like the art master.
        a0=np.array([[.78*h,.193*r,-.014],[.78*h,.193*r,.014],
           [.859*h,.631*r,.012],[.859*h,.631*r,-.012]])
        outer=np.vstack((a0,a0[:1]))@q
        inner=outer-X*.046
        skin(a,gold,[inner,outer],True)
        a.mesh(gold,outer[:4],np.tile(X,(4,1)),[[0,0],[1,0],[1,1],[0,1]],[[0,3,2],[0,2,1]])
    turn(a,iron,(0.,0.,0.),[(.013,r*.169),(.013,r*.561),(.022,r*.561),(.022,r*.169)],X,12)
    stud(a,gold,X*h*.711,X,.069,.024,11)
    stud(a,brass,X*h*.89,X,.036,.014,7)
    for t in range(5):
        p=X*h*.942+.052*rot_x(t*tau/5)[1]
        stud(a,gun,p,X,.01,.011,5)
    stud(a,ink,X*h*.819+Y*r*(r0-.052),X,.009,.019,5)
    return a

bronze = sw('Warm alloy',0x836950,.26,.716)

def gravel_tyre(d,mat,*,steps=17,rows=3):
    """The motion solver rolls on the outer face of the blocks. The actual
    tread envelope and the declared radius agree, even on a staggered tread."""
    h,r=d.h,d.r
    tyre=tyre_paint(True)
    part=Assembly("Balloon")
    def layer(colour,points,n=22):
        turn(part,colour,[0,0,0],[(h*x,r*y) for x,y in points],X,n)
    layer(tyre,[(-.944,.537),(-.98,.737),(-.951,.846),(-.821,.916),
                (-.46,.937),(.45,.937),(.814,.912),(.968,.846),(1.,.693),(.985,.547)])
    # Set each block on the radius rather than adding lugs to a complete tyre.
    for i in range(steps):
        for j in range(rows):
            f=(2*j+1)/rows-1
            az=tau*(i+.257*(j%2))/steps
            w=h*.987/rows
            zz=r*sin(pi/steps)*.758
            sy=r*.056/.031
            sz=zz/(.062*.898)
            skew=-.213*f
            u=w*.873*abs(sin(skew))+zz*cos(skew)
            y=sqrt((r*(1.-.056*f*f))**2-u*u)-.031*sy
            frame=np.diag([1.,sy,sz])@rot_y(skew)@rot_x(az)
            tread_block(part,tyre,[f*h,y*cos(az),y*sin(az)],frame,w)
    layer(ink,[(.985,.549),(.98,.523),(.859,.509)])
    layer(mat,[(.876,.529),(1.022,.51),(1.034,.465),(.973,.451),(.827,.449),
                (.728,.387),(.734,.262),(.91,.219),(.924,.172)],18)
    layer(chrome,[(.922,.183),(1.01,.161),(1.048,.119),(1.061,0.)],13)
    for i in range(6):
        az=tau*i/6
        stud(part,gunlight,h*.729*X+rot_x(az)[1]*(r*.316),X,r*.04,h*.06,6)
    stud(part,ink,X*h*.914+Y*r*.479,X,.013,.024,5)
    b=d.axle*.974
    turn(part,gun,[0]*3,[(b,0.),(b*.71,b*.71),(0.,b),
        (-.29*h,.27*r),(-.91*h,.489*r),(-.944*h,.538*r)],X,10)
    return part


def touring_tyre(d,cab):
    # Warm enamel whitewall cast in the side of the rubber, a rolled steel
    # rim and a domed hub cap. No uncovered faces under the wheel covers.
    piece=Assembly("City whitewall")
    h=d.h
    r=d.r
    def seal(m,points,n=17):
        turn(piece,m,[0,0,0],[(s*h,u*r) for s,u in points],X,n)
    seal(tyre_paint(False),[(-.977,.55),(-.98,.812),(-.782,.953),(-.449,1.),
                         (.447,1.),(.799,.954),(.977,.836)],24)
    seal(porcelain,[(.977,.836),(1.014,.75),(1.004,.602)],24)
    seal(ink,[(1.004,.602),(1.017,.581),(.934,.555)])
    seal(bronze,[(.934,.555),(1.052,.528),(1.026,.488),(.864,.447),(.847,.349)])
    seal(gun if cab else iron,[(.847,.349),(.867,.342),(1.036,.327)])
    seal(gunlight if cab else polished,[(1.036,.327),(1.105,.298),(1.166,.212),(1.197,0.)])
    ball=d.axle*.974
    turn(piece,gun,[0]*3,[(ball,0.),(ball*.708,ball*.708),(0.,ball),
       (-h*.259,r*.258),(-h*.91,r*.497),(-h*.977,r*.55)],X,9)
    if cab:
        for i in range(6):
            axis=rot_x(i*tau/6)[1]
            stud(piece,chrome,X*h*.887+r*.391*axis,X,.01,.015,6)
    stud(piece,ink,[h*.921,.462*r,.014],X,.009,.017,6)
    return piece


@dataclass(frozen=True)
class Model:
    k: int
    title: str
    d: Design
    driver: tuple
    head: tuple
    stop: tuple
    exhaust: tuple
    rim: object

    @property
    def key(self):
        return GUESTS[self.k]

    def casting(self):
        import importlib

        return getattr(importlib.import_module("rival_" + self.key), self.key)(self)

    @property
    def tandem(self):
        return self.k==6

    @property
    def parallel(self):
        return self.k==7

    @property
    def skate(self):
        return self.k==9

    def track(self,j,rack):
        if self.skate:
            return self.d.lock * rack * (1 if j<2 else -1)
        if j>=2:
            return 0.*rack
        rot=np.tan(self.d.lock*rack)
        return np.arctan2(rot, 1 + self.d.hub(j)[0]*rot/(self.d.b-self.d.f))

    def rocker(self):
        assert self.tandem
        beam=Assembly("Equaliser")
        d=self.d
        block(beam,gun,(-d.pin,.0,.0),(.082,.083,.696))
        for t in [-.319,.319]:
            beam.bar(iron,[-d.pin,0,t],[0,0,t],.035,9)
            stud(beam,gold,[-d.pin-.059,0,t],X,.048,.095,9)
        stud(beam,gunlight,[-d.pin,.0,.0],X,.059,.128,10)
        return beam

    def whitewall(self):
        ring=Assembly("Rear whitewall")
        d=self.d
        turn(ring,porcelain,(0,0,0),[(d.h*.997,d.r*.596),(d.h*1.019,d.r*.666),(d.h*1.009,d.r*.749),(d.h*.995,d.r*.81)],X,24)
        return ring

    def tyre(self):
        if self.k in (4,11):return touring_tyre(self.d,self.k==4)
        if self.k==12:
            from rival_soapbox import pushchair
            return pushchair(self.d)
        if self.k==13:
            return spokes(self.d)
        if self.k==0:return gravel_tyre(self.d,self.rim,steps=17)
        if self.k==5:
            from rival_whistle import balloon
            return balloon(self.d)
        if self.k==6:
            from rival_alarm import tyre
            return tyre(self.d)
        if self.k==7:
            from rival_links import rc_tyre
            return rc_tyre(self.d)
        body=wheel(self.k,design=self.d,rim=self.rim)
        if self.k==9:
            # Urethane wheels with visible centre bearings.
            d=self.d
            body=Assembly("Orange roller")
            turn(body,saffron,[0]*3,[(d.h*x,d.r*y) for x,y in [(-.98,.49),(-.98,.813),(-.76,.963),(-.55,1.),(.59,1.),(.861,.954),(1.,.809),(1.,.533),(.772,.393),(.72,.336),(.053,.302),(-.93,.498),(-.98,.49)]],X,24)
            turn(body,polished,[0]*3,[(d.h*x,d.r*y) for x,y in [(-.941,.492),(-.442,.347),(.041,.276),(.81,.428),(.886,.337),(.99,.253),(.99,.11),(.93,.0)]],X,18)
            stud(body,iron,[.136,0,0],X,.034,.013,6)
            stud(body,ink,[.124,.126,.021],X,.012,.014,5)
        if self.k==8:
            # The red cap has a rolled skirt pressed into the nickel dish.
            turn(body,mars,(0,0,0),[(.063,.138),(.148,.152),(.155,.138),(.137,.101),(.142,.076),(.171,.068),(.169,0.)],X,20)
            button(body,chrome,[.171,0,0],X,.061,.027,13)
        return body

    def rolling_gear(self):
        if self.k==7:
            from rival_links import shock, upright, link
            return self.tyre(),shock(),upright(self.d),link(self.d,False)
        coil=suspension(self.k,design=self.d)
        return (self.tyre(),coil,hub(self.k,design=self.d),arm(self.k,design=self.d))

    def parts(self, *, articulated=False):
        from deliver import split
        import rival_links

        mechanism = self.casting()
        body = mechanism.frame() if articulated else mechanism.sample(details=False)
        body.mechanism = mechanism
        glass = split(body, pane, self.title + " glass")
        tyre, coil, bearing, link = self.rolling_gear()
        return {
            self.key: body,
            "tyre": tyre,
            "coil": coil,
            "hub": bearing,
            "arm": link,
            "steer": steering(self.driver[-1]),
            "head": split(body, clear, "Driving lights"),
            "stop": split(body, scarlet, "Brake lamps"),
            **(rival_links.parts(self.d) if self.k==7 else {}),
            **({"beam": self.rocker()} if self.tandem else {}),
            **({"painted":self.whitewall()} if self.k==8 else {}),
        }, glass


MODELS = (
    Model(
        0,
        "Skipper",
        Design(
            -.765,.72,.865,.416,.199,.059,.11,.047,.89,.407,.335,1.049,.47,
        ),
        (-.297,1.154,-.184,.161),
        (.517,.923,-1.229),
        (.537,.786,1.317),
        ((-.106,.362,1.372),(.106,.362,1.372)),
        sw("Surf brightwork",0xAB9080,.297,.67),
    ),
    Model(
        1,
        "Scoops",
        Design(
            -0.721,
            0.784,
            0.51,
            0.271,
            0.111,
            0.048,
            0.077,
            0.037,
            0.649,
            0.242,
            0.337,
            1.0,
            0.51,
        ),
        (-0.254, 1.042, -0.618, 0.103),
        (0.442, 0.633, -1.257),
        (0.563, 0.441, 1.249),
        ((0.242, 0.207, 1.284),),
        porcelain,
    ),
    Model(
        2,
        "Orbit",
        Design(
            -0.54,
            0.776,
            0.637,
            0.356,
            0.133,
            0.073,
            0.092,
            0.04,
            0.546,
            0.283,
            0.293,
            1.045,
            0.398,
        ),
        (0.0, 0.728, -0.115, 0.103),
        (0.172, 0.512, -1.119),
        (0.184, 0.834, 1.149),
        ((-0.176, 0.527, 1.495), (0.176, 0.527, 1.495)),
        mars,
    ),
    Model(
        3,
        "Chomp",
        Design(
            -0.857,
            0.568,
            0.795,
            0.478,
            0.24,
            0.103,
            0.139,
            0.086,
            0.929,
            0.457,
            0.308,
            1.0,
            0.895,
        ),
        (0.0, 1.568, -0.406, 0.079),
        (0.4, 1.511, -1.321),
        (0.207, 1.111, 1.041),
        ((-0.163, 0.69, 1.047), (0.163, 0.69, 1.047)),
        pistachio,
    ),
    Model(
        4,
        "Cabbie",
        Design(
            -0.935,
            0.764,
            0.483,
            0.254,
            0.089,
            0.035,
            0.063,
            0.03,
            0.583,
            0.203,
            0.329,
            1.019,
            0.524,
        ),
        (-0.198,0.726,-0.177,0.088),
        (0.452,0.427,-1.446),
        (0.38,0.426,1.476),
        ((0.283, 0.169, 1.47),),
        chrome,
    ),
    Model(
        5,
        "Whistle",
        Design(
            -0.482,
            0.757,
            0.698,
            0.356,
            0.163,
            0.065,
            0.09,
            0.047,
            0.968,
            0.35,
            0.305,
            1.379,
            0.441,
        ),
        (0.0, 1.322, 0.595, 0.093),
        (0.0, 1.329, -1.088),
        (0.254, 0.705, 1.213),
        ((-0.247, 0.353, 1.19), (0.247, 0.353, 1.19)),
        chrome,
    ),
    # A tandem rear bogie, a long-travel radio buggy, a staggered hot rod
    # and a counter-steering pair of skate trucks.
    Model(6,"Five Alarm",Design(-.823,.794,.556,.317,.113,.039,.056,.031,.642,.227,.303,.922,.78),
        (-.201,.951,-.593,.089),(.514,.677,-1.396),(.47,.619,1.489),
        ((-.243,.232,1.487),(.243,.232,1.487)),chrome),
    Model(7,"Static",Design(-.756,.855,.804,.397,.177,.121,.173,.077,.803,.321,.329,1.1738,.0),
        (0.,.885,-.176,.112),(.343,.821,-1.149),(.238,.645,1.314),((0.,.43,1.317),),lime),
    Model(8,"Matchstick",Design(-1.11,.889,.717,.351,.138,.047,.087,.042,.767,.278,.332,1.496,.68),
        (-.207,1.012,-.066,.127),(.38,.51,-1.467),(.391,.754,1.413),
        ((-.139,.326,1.392),(.139,.326,1.392)),mars),
    Model(9,"Kickflip",Design(-.809,.823,.558,.196,.137,.026,.057,.032,.448,.227,.221,1.,.823),
        (0.,1.297,.338,.092),(.299,.817,-1.238),(.252,.731,1.216),
        ((-.187,.447,1.106),(.187,.447,1.106)),saffron),
    Model(10,"Dodgem",Design(-.675,.627,.509,.195,.092,.041,.046,.038,.516,.22,.339,1.,.51),
        (0.,1.129,-.202,.159),(.486,.836,-1.077),(.313,.786,1.172),
        ((-.172,.421,1.247),(.172,.421,1.247)),gunlight),
    Model(11,"Sunset",Design(-.988,.73,.533,.265,.097,.038,.071,.032,.615,.225,.301,1.023,.608),
    (-.222,.813,-.28,.096),(.488,.535,-1.501),(.575,.578,1.487),
    ((.237,.21,1.49),),chrome),
    Model(12,"Splinter",Design(-.919,.961,.721,.401,.079,.044,.069,.032,.578,.332,.327,1.034,.791),
        (0.,1.17,.142,.237),(.301,.651,-1.397),(.264,.739,1.27),
        ((0.,.315,1.237),),gold),
    Model(13,"Blue Streak",Design(-.806,.897,.579,.284,.108,.036,.058,.032,.637,.259,.345,1.015,.616),
        (-.214,.829,-.21,.094),(.454,.553,-1.409),(.456,.688,1.473),
        ((.359,.214,1.507),),gold),
)


def mount(st, k, root):
    from mechanical import rig

    model = MODELS[k]
    return rig(st, k, root, finished(model.casting()), model=model)
