"""Window bays, open shelves and little islands of light on a bedroom floor."""
from play import *
from friends import fuzzy
from PIL import ImageFilter
from paths import WAYS
from garden import border
from atelier import stock

plaster=stock("Blue plaster","shop",3,.87,.0,bump=.146,colour=0x65a0c1)
trim=stock("Satin woodwork","shop",3,.412,.016,colour=0xffeed9,bump=.119)
mahogany=oak(2,4,256)
night=sw("Deep blue",0x173458,.9)
cord=sw("Cable",0x352537,.73)
leaf=sw("Foliage",0x669842,.793)
fern=sw("Light green",0x9ebd54,.736)
sunlight=sw("Summer sky",0xffe6c4,.9,light=.98)
cloud=sw("Clouds",0xfcf7da,.91,light=.27)

@memo(None)
def nightfabric():
    im=Image.new("RGB",(512,512),(40,89,145))
    g=ImageDraw.Draw(im)
    for x,y,r in [(125,105,82),(361,173,54),(241,363,75),(441,396,54),(80,315,36)]:
        g.polygon([(x+cos(i*pi/5+1.123)*(r*.47 if i%2 else r),y+sin(i*pi/5+1.123)*(r*.47 if i%2 else r))for i in range(10)],fill=(246,221,182))
    rng=np.random.default_rng(576)
    for x,y in rng.uniform(0,512,size=(48,2)):
        g.ellipse((x-2,y-2,x+2,y+2),fill=(255,248,207))
    d=scatter(512,7,(6,42,123,253))
    y,x=np.indices((512,512))*tau/6.
    h=.6*np.sin(x)*np.sin(y)+.29*np.cos(2*x)+.3*np.cos(2*y)+d*.275
    return Finish("Star quilt",roughness=.91,two_sided=True,diffuse=np.array(im)+h[...,None]*12.,normal=relief(h,.921))

def shelf(a,w,h,n,d,seed):
    r=Random(seed)
    t=1.42
    a.box(mahogany,(0,h*.5,-d*.437),(w,h,1.53),scale=33.)
    for sign in (-1,1):
        a.box(timber,(sign*(w-t)*.5,h*.5,0.),(t,h,d),scale=19.)
    for j in range(n+1):
        y=j*h/n+t*.5
        rounded(a,timber,(0,y,0.),(w+1.,t,d+.453),.273,q=1,rep=.033)
        if j==n:break
        x=-w*.5+t+.62
        while x<w*.5-6.:
            wid=r.uniform(1.47,4.087);high=r.uniform(.42,.85)*(h/n)
            if x+wid>w*.5-t:break
            col=r.randrange(8)
            m=paintbox[col]
            z=r.uniform(.574,2.1)
            c=np.array([x+wid*.5,y+t*.49+high*.5,z])
            rounded(a,m,c,(wid,high,d*.716),.142,q=1)
            # Cloth binding, pressed rim and inset gold titling.
            if r.random()<.821:
                rounded(a,m,c+.354*Z*d,(wid*1.025,high*.997,.297),.143,q=1)
                for side in (-1,1):
                    a.box(bright,c+Z*(.354*d+.157)+X*side*wid*.371,(.027,high*.816,.031))
                if col%3!=0:
                    decal(a,label(["FLY","MOON","ZOO","HOW TO","RACE","BEES","TREES","ATLAS"][col],0xffdea6),
                          c+Z*(.354*d+.167),Y*high*.341,-X*wid*.58)
            for k in range(r.randint(1,3)):
                a.box(pale if col!=6 else teal,c+Y*(.269-k*.061)*high+Z*(.354*d+.162),(wid*.814,high*.031,.086))
            if r.random()<.25:a.box(glue,c-Y*high*.32+Z*(.354*d+.162),(wid*.66,high*.152,.1))
            x+=wid+.262
            if r.random()<.09:x+=5.92

def plant(a,r):
    a.revolve(paintbox[1],(0.,0.,0.),[(0.,r*.69),(r*1.52,r),(r*1.48,r*.87)],Y,19)
    cyl(a,mahogany,(0.,r*1.354,0.),r*.924,r*.171)
    band(a,paintbox[1],Y*r*1.21,Y,r*1.056,r*.314,r*.136,22)
    border(a,Y*(1.3*r),"deerfern",r*2.39,r*1.82,.81,4,level=1)
    border(a,Y*(1.33*r),"dogwood",r*2.84,r*1.416,-1.167,5,level=1)
    for i in range(2):
        hoop_width=(.871+i*.028)*r
        band(a,cream,Y*(.849+i*.143)*r,Y,hoop_width,.062*r,.1*r,22)

def pane_wall(a,w,h,m):
    thick=3.
    a.box(m,(-w*.5+6.,h*.5,0.),(12.,h,thick))
    a.box(m,(w*.5-6.,h*.5,0.),(12.,h,thick))
    a.box(m,(0.,6.,0.),(w,12.,thick))
    a.box(m,(0.,h-6.,0.),(w,12.,thick))
    for y in [12.,.31*h,.63*h,h-12.]:
        a.box(trim,(0.,y,.57),(w-18.,2.211,3.98))
    for x in np.linspace(-w*.5+12.,w*.5-12.,7):
        a.box(trim,(x,h*.5,1.38),(1.81,h-22.,3.543))
    a.box(trim,(0.,11.5,2.87),(w-12.,2.448,8.94))
    part(a,plant,(-w*.229,12.729,4.792),np.eye(3),4.43)
    part(a,plant,(w*.305,12.729,4.792),np.eye(3),3.12)
    curtain=textile("Cotton",0xf7cb84)
    for sign in (-1,1):
        t=np.linspace(0,4*pi,65)
        x=sign*(w*.5-8.-t*.894)
        z=7.6+1.184*np.sin(t*2.7)
        v=np.linspace(-1.,1.,15)
        u,vv=np.meshgrid(t,v)
        xx=x[None,:]+.773*np.cos(vv*4.3)
        p=np.stack([xx,2.+(vv+1.)*h*.502+np.sin(u*2.),z[None,:]+.924*np.sin(vv*4.2)],axis=-1)
        a.grid(curtain,p,np.stack([u*.33,vv*6.],axis=-1),flip=sign>0)
    # Distant leaves beyond the window openings
    r=Random(384)
    for i in range(max(6,int(w*.081))):
        x=r.uniform(-.863*w,.873*w)
        border(a,(x,-34.,-99.-r.uniform(0.,46.)),"alder",r.uniform(67.,135.),r.uniform(31.,63.),r.uniform(0.,tau),i)

def walls(a,x0=-37.,x1=200.,z0=-113.,z1=112.,h=143.,m=plaster):
    w=x1-x0;d=z1-z0;X0=.5*(x0+x1);Z0=.5*(z0+z1)
    part(a,pane_wall,(x0,0.,Z0),rot_y(pi*.5),d,h,m)
    part(a,pane_wall,(X0,0.,z1),rot_y(pi),w,h,m)
    # A smaller bay at the end of the straight, shaded by the bookcase.
    edge=min(x0+80.,X0)
    part(a,pane_wall,((x0+edge)*.5,0.,z0),np.eye(3),edge-x0,h,m)
    a.box(m,((edge+x1)*.5,h*.5,z0),(x1-edge,h,3.))
    a.box(m,(x1,h*.5,Z0),(3.,h,d))
    for x,z,b,l in [(x0,Z0,pi*.5,d),(x1,Z0,-pi*.5,d),(X0,z0,0.,w),(X0,z1,pi,w)]:
        basis=rot_y(b)
        for y,dh,p in [(3.257,6.51,2.91),(6.725,.77,2.68),(.44,.8,3.31),(h-3.,5.,4.)]:
            a.box(trim,np.array([x,y,z])+basis[2]*p*.781,(l,dh,p),basis)
    # Exterior gaps are skylights, one-sided ceiling is visible from within.
    a.plate(trim,(x0,h,z0),(x1,h,z0),(x1,h,z1),(x0,h,z1))

@memo(None)
def artwork(n):
    im=Image.new("RGB",(512,512),(255,241,207))
    g=ImageDraw.Draw(im);r=Random(n)
    def draw(points,col,w):
        for i in range(5):
            g.line([(x+r.uniform(-4,4),y+r.uniform(-4,4))for x,y in points],fill=rgb(col),width=r.randint(w,w+3))
    for j in range(23):
        y=376+j*4
        draw([(19,y),(217,y-19),(494,y+4)],0x8abc46,3)
    for j in range(12):
        t=j*tau/12
        draw([(373+cos(t)*79,114+sin(t)*79),(373+cos(t)*101,114+sin(t)*101)],0xffa51b,5)
    for rad in range(1,59,3):draw([(373+cos(t)*rad,114+sin(t)*rad)for t in np.linspace(0,tau,22)],0xffbb22,3)
    if n%2==0:
        draw([(116,377),(116,228),(276,228),(276,374),(116,377)],0x2988b5,8)
        draw([(82,228),(197,108),(308,228),(82,228)],0xe93725,9)
        draw([(186,368),(186,294),(232,294),(232,373)],0x86541b,5)
    else:
        draw([(101,326),(96,248),(159,248),(193,187),(282,187),(332,249),(392,268),(391,319),(101,326)],0xc42717,11)
        draw([(167,245),(326,247)],0x087fb5,6)
        for x in [166,328]:
            for rad in range(12,46,6):draw([(x+cos(t)*rad,336+sin(t)*rad)for t in np.linspace(0,tau,24)],0x292132,5)
    return Finish("Crayon drawing",roughness=.91,diffuse=np.array(im))
def pictures(a,x,z,r=0.,seed=0):
    for i in range(3):
        q=rot_y(r)
        b=rot_z((i-1)*.067)@q
        p=np.array([x,49.+sin(3*i)*8,z])+(i-1)*q[0]*27.
        decal(a,artwork(i+seed),p,b[0]*23.,b[1]*26.)
        for t in (1,-1):a.box(tape,p+q[2]*.019+b[0]*7.4*t+b[1]*13.,(5.,2.125,.17),b)

def rug(a,c,rad,seed=7):
    n=512
    g=np.random.default_rng(seed)
    z,x=np.indices((n,n))/n*2.-1.
    d=np.hypot(x,z)
    stars=np.zeros_like(d,dtype=bool)
    d2=np.mod(np.arctan2(z,x)+pi/17,tau/17)-pi/17
    x2=d*np.cos(d2)-.754
    z2=d*np.sin(d2)
    stars|=np.hypot(x2,z2)<(.077+np.cos(np.arctan2(z2,x2)*5.)*.037)
    stars|=(abs(d-.915)<.022)|(abs(d-.575)<.018)|(abs(d-.507)<.009)
    f=scatter(n,95,(53,128,255,381))
    img=mix(0x1b62a0,0xffd393,stars)+(f*16)[...,None]
    m=Finish("Star rug",roughness=.97,diffuse=img,normal=relief(f,1.35))
    p=np.asarray(c)+Y*.407
    cyl(a,night,p-.219*Y,rad*.998,.353,Y,84)
    t=np.linspace(0,tau,129)
    xyz=p+rad*(X*np.cos(t[:,None])-Z*np.sin(t[:,None]))
    uv=np.stack([.5+.5*np.cos(t),.5-.5*np.sin(t)],axis=-1)
    a.mesh(m,np.vstack([p,xyz]),np.tile(Y,(130,1)),np.vstack([[.5,.5],uv]),[[0,i+1,i+2]for i in range(128)])
    count=22500
    r=(1.-g.random(count)**1.926)*rad
    t=g.uniform(0,tau,count)
    x,z=r*np.cos(t),r*np.sin(t)
    roots=p+X*x[:,None]+Z*z[:,None]-Y*.09
    ice=stars[np.clip(np.int32((z/rad+1)*n*.5),0,n-1),np.clip(np.int32((x/rad+1)*n*.5),0,n-1)]
    for key in [True,False]:
        selected=roots[ice==key]
        d=Y*g.uniform(.362,.734,(len(selected),1))+g.normal(size=selected.shape)*.097
        tufts(a,sw("Pile",0xfbd594 if key else 0x2266a1,.934,two_sided=True),selected,d,.156,normals=unit(d),seed=seed,segments=1)
    line(a,orange_pen,[p+(rad+.097)*(cos(t)*X-sin(t)*Z)-Y*.14 for t in np.linspace(0,tau,148)],.259,8)
def fairy(a,x0,x1,y,z,drop,n,skip=None):
    t=np.linspace(0.,1.,n+1)
    c=np.stack([x0+(x1-x0)*t,y-4.*t*(1.-t)*drop,z+t*0.],axis=-1)
    line(a,cord,c,.094,6)
    for i,p in enumerate(c):
        a.bar(cord,p,p-Y*.701,.221,8)
        a.ball(bulb,p-Y*.981,(.363,.454,.363),12,8)
        if i%4==1 and i!=skip:
            a.bar(cream,p,p-Y*2.412,.041,5)
            b=Assembly("star")
            star(b,(0.,0.,0.),.91,i*.361,celery)
            for k in (0.,pi):a.join(b,p-Y*2.532,rot_x(pi*.5)@rot_y(k))
def fort(a):
    # The long front rail is parallel to the ruler, posts leave the low route clear.
    for x in [41.,127.]:
        for z in [-49.,4.]:
            rounded(a,timber,(x,18.127,z),(4.1,36.64,4.1),.364,q=1)
    rounded(a,timber,(84.,25.041,-22.),(95.,6.0,65.),.763)
    for x in range(41,131,8):a.box(timber,(x,21.619,-22.),(3.21,1.127,63.26))
    rounded(a,textile('Mattress',0xffefcf),(84.,32.,-22.),(94.238,9.083,63.923),3.37,rep=.057)
    # Continuous flowing bedspread over the front edge, making a low tunnel.
    x,u=np.meshgrid(np.linspace(34.,132.,108),np.linspace(0.,1.,57))
    y=np.interp(u,[0.,.44,.55,.72,.84,1.],[37.3,36.9,35.,21.,17.,13.4])
    z=np.interp(u,[0.,.44,.55,.72,.84,1.],[11.,-41.,-52.,-60.,-66.,-71.26])
    y+=1.187*np.cos(x*.471+u*5.)+.874*np.sin(x*.714-u*7.7)+1.2*np.sin(x*.141)
    z+=1.23*np.cos(x*.61+u*4.3)
    a.grid(nightfabric(),np.stack([x,y,z],axis=-1),np.stack([x/16.,u*6.],axis=-1))
    line(a,cream,np.stack([x[-1,:],y[-1,:],z[-1,:]],axis=-1),.139)
    for j in range(4):fairy(a,36.+j*23.,59.+j*23.,12.5,-68.,2.474,8)
    for x0 in [43.,64.,85.,106.]:
        b=Assembly('Lights')
        fairy(b,-16.,13.,13.76,0.,3.12,10,5 if x0==85. else None)
        a.join(b,(x0,0.,-58.),rot_y(pi*.5))
    # The diorama occupies the space between the posts.
def props(a,w):
    # Side rails made of pencils and crayons
    for i,(s,side,l) in enumerate([(6.,-1,11.),(23.,1,16.),(59.,1,7.),(146.,-1,8.),(204.,-1,6.),(302.,1,7.),(312.,-1,7.),(445.,1,9.),(631.,1,9.),(660.,-1,12.),(834.,-1,11.),(972.,1,10.)]):
        # A pair of wide runouts at the launch. Leave two truck widths
        # between the rail and a pencil even when a toy skates off the lip.
        space=15.8 if i<2 else 11.6
        q=w.frame(s,side*space)
        part(a,pencil,w.point(s,side*space,.731),rot_y(pi)@q,.752,l,i+1)
    for i,(x,z) in enumerate([(-28.,-13.),(-66.,-37.),(45.,-104.),(118.,-110.),(100.,-47.),(111.,84.),(140.,88.),(2.,76.),(-20.,35.)]):
        stack(a,x,z,9.+sin(i)*5.,13.,18.,4+i%3,86+i)
    for i,(x,z) in enumerate([(21.,-4.),(19.,-13.),(26.,-8.),(13.,-46.),(16.,-46.),(11.,-50.),(8.,-64.),(16.,-61.),(32.,-102.),(41.,32.),(51.,29.),(60.,27.),(142.,-6.),(124.,-41.),(114.,-49.),(154.,-5.)]):
        block(a,np.array([x,2.284,z]),4.568,sin(i*3.51)*.23,i,"FLOORIT"[i%7])
    part(a,flagline,(3.,0.,-52.),rot_y(.09),66.,0.,20.7,5.67,15)
    part(a,flagline,(153.,0.,-26.),rot_y(.08),69.,0.,37.,8.21,13)
    part(a,flagline,(89.,0.,58.),rot_y(pi*.5),96.,0.,36.,9.2,21)
def bedroom():
    w=WAYS[0]
    a=Course('Pillow Fort')
    with lays(a,Coating.OAK):
        parquet(a,92.,-19.,349.,268.,0)
    surface.runner(a,w)
    walls(a,-79.,264.,-151.,112.)
    pictures(a,74.,-149.35)
    pictures(a,145.,-149.35,0.,5)
    pictures(a,262.24,-35.31,-pi*.5,1)
    part(a,shelf,(45.,0.,-136.22),np.eye(3),86.,41.,2,17.,65)
    part(a,shelf,(146.,0.,-137.15),np.eye(3),82.,68.,4,17.,5)
    part(a,shelf,(251.,0.,-66.),rot_y(-pi*.5),108.,79.,4,17.,21)
    part(a,shelf,(251.,0.,61.),rot_y(-pi*.5),72.,68.,4,17.,2)
    part(a,shelf,(76.,0.,95.),rot_y(pi),75.,37.,2,18.,17)
    part(a,shelf,(-47.,0.,12.),rot_y(pi*.5),60.,71.,4,16.,8)
    part(a,plant,(145.,0.,-113.),np.eye(3),9.38)
    part(a,plant,(-13.,0.,-129.),np.eye(3),10.32)
    part(a,plant,(19.,0.,87.),np.eye(3),6.287)
    part(a,plant,(224.,0.,80.),np.eye(3),9.43)
    # A soft inside edge near the first bend.
    rug(a,(28.32,.0,-12.1),18.95)
    props(a,w)
    street(a,w)
    import finish_line
    finish_line.blocks()
    part(a,finish_line.gate,w.point(0.),w.frame(0.))
    from after_school import bake_scene
    bake_scene(a,w)
    save(a,'places','bedroom')
    b=Assembly("The blanket fort")
    fort(b)
    save(b,'places','fort')
if __name__=="__main__":bedroom()
