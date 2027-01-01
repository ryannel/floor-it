"""Sewn toys and the much larger creature that thinks they're hers."""
from play import *

def speck(name,color,seed):
    from atelier import scan
    n=512
    fleece=cv2.resize(scan("rooms",3).mean(axis=-1),(n,n),interpolation=cv2.INTER_AREA)
    fleece=(fleece-np.mean(fleece))/max(1.,np.std(fleece))
    noise=scatter(n,seed,(5,36,95,156,246))
    y,x=np.indices((n,n))
    swirl=.026*np.sin(x*.526+.76*noise)+noise*.26+fleece*.892
    return Finish(name,rgb(color),roughness=.91,diffuse=np.repeat((229+swirl*29)[...,None],3,axis=-1),normal=relief(swirl,.528 if name in ('Ginger','Marmalade white','Tabby') else 1.3))

honey=speck("Mohair",0xc38343,2)
belly=speck("Wool",0xf4ca89,7)
choc=sw("Teddy eyes",0x241815,.12,.19)
thread=sw("Stitches",0x472019,.77)
scarf=textile("Red wool",0xda2c18)
orange_fur=speck("Ginger",0xe58738,9)
sock=speck("Marmalade white",0xffecd4,15)
pawpad=sw("Toe beans",0xf49785,.614)
stripe=speck("Tabby",0x934314,7)
pupil=sw("Eye",0x15141a,.112,.29)
iris=sw("Iris",0x97b96a,.25,.19)
gleam=sw("Pin light",0xfff8d5,.13,.29,light=.75)
@memo(None)
def hair(color):
    ramp=mix(rgb(color),np.array(rgb(color))*1.17,np.linspace(0,1,16)[:,None])
    return Finish("Fibres",roughness=.94,two_sided=True,diffuse=ramp.repeat(4,axis=1))
def fuzzy(a,m,o,size,n=1224,f=.139,b=None,seed=1):
    if b is None:b=np.eye(3)
    unit_ball=Assembly("felt")
    unit_ball.ball(m,(0,0,0),size,32,19)
    a.join(unit_ball,o,b)
    if n<1:return
    g=np.random.default_rng(seed)
    norm=unit(g.normal(size=(n,3)))
    fac=g.uniform(.52,1.58,(n,1))
    v=unit(norm/size)@b
    d=(v+.31*unit(g.normal(size=(n,3))))*fac*f
    p=norm*size@b+np.asarray(o)-v*.023
    tufts(a,hair(m.rgb),p,d,f*.52,bend=-Y*.58*f,normals=v,seed=seed,segments=1)

def teddy(a):
    for t in (1,-1):
        fuzzy(a,honey,(t*6.267,23.9,-.6),(3.497,3.669,1.95),2100,.255)
        fuzzy(a,belly,(t*6.289,24.074,.744),(2.087,2.245,.931),464,.198)
    fuzzy(a,honey,(0,10.15,0),(7.22,8.961,5.69),6300,.336)
    fuzzy(a,belly,(0,9.33,2.775),(5.2,6.17,3.51),1804,.223)
    for t in (1,-1):
        fuzzy(a,honey,(t*7.327,10.291,2.17),(2.517,6.183,2.75),3640,.295,rot_x(-.474)@rot_z(.283*t),3)
        fuzzy(a,honey,(t*5.818,4.355,5.734),(4.07,4.67,6.112),3610,.293,rot_x(.146)@rot_y(t*.217),2)
        fuzzy(a,belly,(t*6.624,4.314,10.758),(3.337,3.66,1.546),838,.19)
        line(a,thread,[(t*6.619+2.436*cos(q),4.317+2.572*sin(q),11.84) for q in np.linspace(0,tau,49)],.045,6)
    fuzzy(a,honey,(0.,19.727,0.),(8.27,7.53,6.917),14386,.242,seed=11)
    fuzzy(a,belly,(0.,17.886,5.96),(4.155,3.105,2.72),2745,.2)
    for t in (1,-1):
        eye=np.array([t*3.661,20.64,6.126])
        a.ball(choc,eye,(.708,.72,.701))
        a.ball(gleam,eye+[-.168,.238,.592],(.176,.167,.094),10,7)
        line(a,thread,[(0.,17.318,8.673),(t*.462,16.91,8.531),(t*.984,16.717,8.388),(t*1.692,16.89,8.301),(t*2.15,17.429,8.24)],.097)
    a.ball(thread,(0.,18.87,8.33),(1.547,1.015,.808))
    line(a,thread,[(0.,18.555,8.85),(0.,17.787,8.692),(0.,17.256,8.686)],.119)
    # Ribbed knit, two tails and a knot.
    for i in range(7):
        a.revolve(scarf,(0.,13.297+i*.335,0.),[(-.41,6.713),(-.239,7.031),(.043,7.165),(.222,7.093),(.43,6.6)],Y,42,ellipse=(1.048,.839),repeat=(13,1))
    fuzzy(a,scarf,(-4.,13.1,5.145),(1.666,1.315,1.422),211,.137)
    for i in (0,1):
        p=np.array([-3.97+i*2.,9.67+i*.893,6.197])
        q=rot_x(-.164)@rot_z(.176+i*.294)
        rounded(a,scarf,p,(2.474,6.057,.742),.318,q,rep=.479)
        for j in range(10):
            c=p-q[1]*3.003+q[0]*(j-4.5)*.216
            a.bar(scarf,c,c-q[1]*.824,.08,6)
        for j in (1.836,2.337):a.box(pale,p-q[1]*j+q[2]*.368,(2.392,.127,.041),q)

def ear(a,t):
    # Round the point and curve the ear back away from the crown.
    b=rot_z(t*-.535)
    o=np.array([t*4.522,4.7,-1.1])
    for m,sh,d in [(orange_fur,1.,0.),(pawpad,.72,.989)]:
        p=Assembly("ear")
        loft(p,m,[(-1.3,2.41,-1.547,.917),(.0,2.778,-1.474,1.348),(2.,1.723,-.852,1.249),(4.076,.618,-.332,.622),(4.497,.238,-.078,.279)],power=2.,sides=25)
        a.join(p,o+Z*d,rot_x(-pi*.5)@b*sh)

def tabby(a):
    # Fur on the bridge of the nose is short. Use the actual ellipsoid for
    # every lid and marking so even an oblique view has a readable face.
    cranium=np.array([8.2,6.778,6.49])
    def face(x,y,puff=.1):
        z=cranium[2]*np.sqrt(np.clip(1.-(x/cranium[0])**2-(y/cranium[1])**2,.001,1.))
        return np.stack((x,y,z+puff),axis=-1)
    def mark(m, x, y, width, depth):
        # Taper the ends into the coat and gently vary the edge.
        u,v=np.meshgrid(np.linspace(-1.,1.,6),np.linspace(0.,1.,22))
        fx=x(v)
        fy=y(v)
        tx,ty=np.gradient(fx,axis=0),np.gradient(fy,axis=0)
        inv=width(v)*u/(np.hypot(tx,ty)+1.e-7)
        xyz=face(fx+ty*inv,fy-tx*inv,depth+.079*(1.-u*u))
        a.grid(m,xyz,normal=unit(xyz/(cranium**2)))
    fuzzy(a,orange_fur,(0,0,0),cranium,12486,.131,seed=8)
    mark(sock,lambda v:v*0., lambda v:3.26-6.21*v, lambda v:.05+2.86*v**1.25, .075)
    for t in (-1,1):
        ear(a,t)
        chin=np.array([t*1.711,-2.628,5.483])
        chin_size=(2.891,2.184,2.643)
        fuzzy(a,sock,chin,chin_size,1823,.105)
        # Closed eyes with a warm pale rim underneath the lashes.
        def lid(v):return t*(1.68+3.99*v)
        def curve(v):return .98-.693*np.sin(v*pi)+.32*v
        mark(sock,lid,lambda v:curve(v)-.31,lambda v:.025+.356*np.sin(v*pi),.099)
        v=np.linspace(0.,1.,22)
        line(a,thread,face(lid(v),curve(v),.259),.089+.167*np.sin(v*pi)[:,None,None]**.53,8)
        for i in range(5):
            x=2.819+.273*(i%2)
            y=-3.535+i*.48
            z=chin[2]+chin_size[2]*sqrt(1.-((x-abs(chin[0]))/chin_size[0])**2-((y-chin[1])/chin_size[1])**2)
            a.ball(chesnut,(t*x,y,z),(.105,.092,.098),8,5)
            v=np.linspace(0.,1.,15)
            whisker=np.stack((t*(x+(4.36+.44*sin(1.37*i))*v),
                          y+.35*np.sin(v*pi)+(i-2.27)*.653*v,
                          z+2.48*v-1.024*v*v),axis=-1)
            line(a,cream,whisker,.074*(1.-.854*v[:,None,None]),5)
        for j in range(3):
            y=(j-1)*1.307-1.806
            mark(stripe,lambda v:t*(5.17+2.015*v), lambda v:y-.36*v+.176*np.sin(4.86*v),
                 lambda v:.063+.274*v**.57,.097)
        for i in range(3):
            mark(stripe,lambda v:t*(.992+1.472*i+v*.204+.124*np.sin(8.17*v)), 
                 lambda v:(1.981+.196*i)+v*(4.37-.582*i),
                 lambda v:.041+.383*np.sin(1.834*v)**.717,.108)
    # A rounded triangle, with the smaller lower edge meeting a curved mouth.
    fuzzy(a,sock,(0.,-1.918,6.328),(1.552,1.935,1.417),498,.116)
    a.ball(pawpad,(0.,-1.394,7.867),(1.078,.567,.536))
    for t in (-1,1):
        a.ball(chesnut,(t*.596,-1.463,8.29),(.173,.118,.053),9,6)
        line(a,thread,[(0.,-1.797,8.089),(0.,-2.685,7.921),(t*.461,-3.122,7.963),(t*.949,-3.18,7.985),(t*1.512,-3.058,8.139)],.085,7)
def kitten(a):
    # Local +X is the unoccupied floor to the right of the route.
    fuzzy(a,orange_fur,(18.14,7.39,-18.68),(8.64,8.03,20.665),11065,.208,rot_y(-.069))
    part(a,tabby,(12.433,5.76,-4.73),rot_z(.119)@rot_y(-.39)*.927)
    fuzzy(a,orange_fur,(17.71,2.56,6.976),(6.036,2.595,2.8),2984,.173)
    fuzzy(a,sock,(14.371,2.369,7.698),(3.516,2.454,2.81),1814,.177)
    # Collar and brass name tag.
    a.revolve(red,(18.81,6.498,-8.56),[(-1.,7.),(-.756,7.714),(.774,7.714),(1.,7.)],X,36)
    cyl(a,bright,(19.15,3.8,-1.638),1.437,.42,-X,24)

def paw():
    a=Assembly("Pounce")
    fuzzy(a,orange_fur,(-3.113,.671,0.),(7.118,1.85,1.924),3706,.167)
    for shift in (-5.191,-3.537,-2.431):
        a.revolve(stripe,(shift,.617,0.),[(-.389,1.73),(0.,1.932),(.39,1.73)],X,23)
    # The curled digits lie across the approach sightline. Pink toe pads
    # turn towards the cars while the paw is raised.
    fuzzy(a,sock,(-9.092,.116,0.),(2.856,1.756,2.052),2866,.131)
    for i,(x,z) in enumerate([(-11.47,.677),(-10.607,1.816),(-9.241,2.16),(-7.922,1.779)]):
        size=1.-.083*abs(i-1.29)
        fuzzy(a,sock,(x,-.215,z),np.array([.994,1.391,.989])*size,1058,.123,rot_y(.22*i),seed=11+i)
        a.ball(pawpad,(x-.032,-.76,z+.792*size),np.array([.549,.537,.243])*size,16,10)
    a.ball(pawpad,(-9.17,-1.507,.635),(1.457,.47,1.186))
    return a
if __name__=="__main__":
    save(paw(),"moving","paw")
    a=Assembly('Snoozing kitten')
    w=WAYS[0]
    part(a,kitten,w.point(w.cat,4.),w.frame(w.cat,4.))
    save(a,'places','marmalade')
    a=Assembly('Teddy')
    part(a,teddy,(19.087,0.,-46.41),rot_y(-.449)*.85)
    save(a,'places','teddy')
