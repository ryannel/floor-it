"""One toy scale throughout the kitchen, lawn, playroom and tub."""
from room import *
from atelier import stock,porcelain,chrome,walnut,indigo
from deliver import pack
from thrum_pipeline.asset.fabrication.sweep import basis
from scipy.spatial import cKDTree
import sys

ivory=stock("Kitchen terrazzo","rooms",0,.329,.046,gain=(.899,.916,.935),bump=.064)
blue_tile=stock("Glaze","rooms",1,.266,.026,bump=.062)
grass=stock("Fresh cut lawn","rooms",2,.911,.006,bump=.493)
grout=sw("Warm grout",0xa89378,.92)
oat=sw("Oat ring",0xf4b654,.76)
milk=sw("Milk",0xf8f4e3,.169)
china=sw("China",0xffefe0,.191,.105)
sky_blue=sw("Porcelain blue",0x1e7aab,.248,.18)
cocoa=sw("Hot chocolate",0x6a2f14,.153)
rose=sw("Red apple",0xb9160b,.271)
zest=sw("Green apple",0x9aca34,.374)
spearmint=sw("Mint",0x5ca59c,.384)
sunny=sw("Mango",0xffae0b,.308,.09)
berry=sw("Blueberries",0x38467a,.42)
stainless=sw("Brushed steel",0xb4c0ce,.223,.88)
pink=sw("Candy",0xff637c,.324)
dark=sw("Graphite",0x2b1d21,.444)
buttercup=sw("Buttercup",0xffbe13,.625)
foam_white=sw("Soap bubbles",0xbdeff2,.2,.13,.049)
def hoop(a,m,at,r,thick,axis=Y,n=32,steps=6):
    t=np.linspace(0,tau,steps+1)
    a.revolve(m,at,[(thick*sin(k),r+thick*cos(k)) for k in t],axis,n)
def walltiles(a,w,h,d,m,m2,sz):
    for j in np.arange(0.,h,sz):
        for i in np.arange(-w*.5,w*.5,sz):
            pos=(i+sz*.5,j+sz*.5,0.)
            rounded(a,m if int((i+w*.5)/sz+j/sz)%6!=2 else m2,pos,(sz-.113,sz-.113,d),min(.174,d*.391),q=1)
    a.box(grout,(0,h*.5,-d*.573),(w,h,d))
def ground(a,x0,x1,z0,z1,size):
    for x in np.arange(x0,x1,size):
        for z in np.arange(z0,z1,size):
           rounded(a,ivory,(x+size*.5,-.294,z+size*.5),(size-.127,.586,size-.129),.166,q=1,rep=.057)
    a.box(grout,((x0+x1)*.5,-.36,(z0+z1)*.5),(x1-x0,.5,z1-z0))

def kitchen_unit(a,count,seed):
    r=Random(seed);w=33.
    panel=sw("Sage cabinet",0x639384,.453)
    a.box(dark,(0.,1.336,-5.),(w*count,3.8,25.))
    a.box(timber,(0.,26.,-4.),(w*count,47.,27.))
    for j in range(count):
        x=(j-(count-1)*.5)*w
        wide=j%3==1
        for y,h in ([(26.,46.)] if wide else [(20.,34.),(43.27,11.12)]):
           mat=panel if j%4 else spearmint
           rounded(a,mat,(x,y,9.34),(w-.38,h,2.4),.417,q=2)
           for i in (-1,1):
              rounded(a,mat,(x+(w*.5-2.139)*i,y,10.648),(3.451,h-.297,.82),.231,q=1)
              rounded(a,mat,(x,y+(h*.5-1.771)*i,10.648),(w-4.,2.893,.82),.211,q=1)
           if wide:
              stud=14.*(-1 if j%2 else 1)
              cyl(a,chrome,[x+stud,y+11.,11.],.436,2.83,Z,12)
              a.ball(chrome,[x+stud,y+11.,12.43],(1.321,1.321,1.073),14,9)
           else:
              for i in [-1,1]:cyl(a,chrome,[x+i*4.116,y,11.51],.334,2.647,Z,12)
              cyl(a,chrome,[x,y,12.611],.464,11.254,X,14)
    rounded(a,ivory,(0.,51.,-1.),(w*count+1.6,3.7,33.),1.053,rep=.061)
    for i in range(0,count,2):
        part(a,plant,((i-count*.5+.635)*w,52.61,4.),np.eye(3),r.uniform(4.5,8.9))

def apple(a,m,r):
    a.revolve(m,(0,0,0),[(.561*r,0.),(.043*r,.294*r),(.021*r,.479*r),(.209*r,.69*r),(.732*r,.911*r),(1.232*r,.96*r),(1.58*r,.798*r),(1.923*r,.569*r),(1.936*r,.372*r),(1.763*r,.135*r),(1.563*r,.03*r)],Y,19)
    a.bar(mahogany,(0.,1.451*r,0.),(.244*r,2.227*r,-.134*r),r*.048,6)
    p=np.asarray([[.132,2.024,-.104],[.63,2.269,-.036],[1.046,2.193,-.384],[.528,2.055,-.43]])*r
    for ring in [p,p[::-1]]:a.plate(leaf,*ring)
def flakes(a,w,h,m):
    rounded(a,m,(0.,.5*h,0.),(w,h,w*.512),.416)
    z=Z*w*.261
    top=Y*h*.731+z
    decal(a,label("LOOPS",0xfff1c5,size=512,slant=.132),top,X*w*.871,Y*h*.147)
    for i in range(12):
        t=i*tau/12.
        at=z+Y*h*.341+.31*w*(np.cos(t)*X+np.sin(t)*Y)
        hoop(a,(rose,oat,zest,sky_blue)[i%4],at,.063*w,.026*w,Z,13,5)
    a.box(pale,(0.,h-.07,0.),(w*.971,.116,w*.481))
    for i in (-1,1):
        for j in range(11):
            a.box(pale,(i*(w*.5+.016),(.32+.044*j)*h,0.),(.079,.029*h,.346*w))
def mug(a,scale,fill):
    r=scale
    profile=[(.0,.63),(.027,.79),(.131,.94),(.392,1.),(1.876,1.086),(1.907,1.046),(1.872,.986),(.294,.914),(.181,.672),(.181,.0)]
    a.revolve(china,Y*0.,[(x*r,y*r)for x,y in profile],Y,30)
    for y in (1.729,1.578):hoop(a,fill,Y*r*y,r*1.082,r*.031)
    t=np.linspace(-2.212,2.211,25)
    line(a,china,r*np.stack([1.107+.627*np.cos(t),.947+.646*np.sin(t),t*0],axis=1),r*.113,10)
    cyl(a,cocoa,Y*r*1.751,r*.98,.06,Y,32)
    for j in range(6):
        t=j*2.347
        rounded(a,milk,r*np.asarray([.627*cos(t),1.804,.627*sin(t)]),[r*.23]*3,r*.069,b=rot_y(t))
    decal(a,label("DAD",0xc64227),np.asarray([0.,.971*r,1.053*r]),X*.787*r,Y*.476*r)
def breakfast(a,size):
    part0=Assembly("Bowl")
    part0.revolve(sky_blue,[0.,0.,0.],[(.0,2.67),(.312,3.613),(.63,4.282),(1.962,5.67),(3.839,6.182),(5.096,6.316),(5.208,6.317),(5.331,6.104),(4.953,5.961),(2.914,5.627),(1.3,4.213)],Y,33)
    for r,y in [(4.297,.697),(4.884,1.204),(6.314,4.723)]:hoop(part0,china,Y*y,r,.112)
    cyl(part0,milk,Y*4.666,5.99,.23,Y,32)
    rng=Random(87)
    for i in range(52):
        x=rng.uniform(-5.,5.);z=rng.uniform(-5.,5.)
        if x*x+z*z>28.:continue
        hoop(part0,(rose,oat,zest,sky_blue)[i%4],np.array([x,4.869+rng.uniform(-.082,.175),z]),.451,.212,Y,12)
    a.join(part0,np.zeros(3),np.eye(3)*size)
def spoon(a,s):
    p=np.linspace(-pi/2,pi/2,13)
    t=np.linspace(-pi/2,pi/2,13)
    x,y=np.meshgrid(p,t)
    body=np.stack([np.sin(x)*np.cos(y)*1.75,.259+1.062*(1.-np.cos(x)*np.cos(y)),2.553*np.sin(y)],axis=-1)*s
    a.grid(chrome,body,flip=False)
    a.grid(chrome,body-Y*.071,flip=True)
    rounded(a,chrome,(0.,1.108*s,7.208*s),(.832*s,.228*s,11.04*s),.153,rot_x(.112))
    a.ball(chrome,(0.,.348*s,12.863*s),(.961*s,.192*s,1.93*s),14,6)

def kitchen():
    w=WAYS[1]
    a=Course("Breakfast Dash")
    with lays(a,Coating.TILE):
        ground(a,-42,263,-154,116,16.0)
    surface.milk(a,w)
    walls(a,-39.,257.,-149.,103.,131.,sw("Wallpaper",0xffd0a6,.923))
    part(a,kitchen_unit,(107.,0.,-125.),np.eye(3),8,317)
    part(a,kitchen_unit,(237.,0.,-8.),rot_y(-pi*.5),7,188)
    part(a,kitchen_unit,(103.,0.,86.),rot_y(pi),7,979)
    # A big central counter and a gingham tablecloth.
    for j in [1.,-1.]:
        part(a,kitchen_unit,(135.,0.,-38.+j*13.4),rot_y(0. if j>0. else pi),2,188)
    for j in range(2):
        for i in range(2):
            pos=np.array([25.+i*28.,0.,5.+j*29.])
            rounded(a,timber,pos+Y*28.517,(3.7,57.,3.7),.537,rep=.034)
            for y in (1.337,3.756,44.76):cyl(a,mahogany,pos+Y*y,2.281,1.034,Y,16)
    rounded(a,timber,(39.,58.,20.),(42.,4.,43.),1.321,rep=.036)
    part(a,mug,(-16.,0.,-19.),rot_y(.935),6.21,berry)
    part(a,mug,(68.,0.,-16.),rot_y(-.427),7.321,rose)
    part(a,breakfast,(19.,0.,-18.),rot_y(-.342),1.49)
    part(a,breakfast,(177.,0.,-57.),np.eye(3),1.929)
    for i,(x,z) in enumerate([(14.,-62.),(38.,-62.),(112.,-73.),(153.,-71.),(144.,6.),(61.,22.),(165.,10.),(182.,9.)]):
        part(a,flakes,(x,0.,z),rot_y(.713*(i%4)-.524),11.5+i%2,23.+i%3,(rose,sky_blue,sunny)[i%3])
    for j,(x,z,r) in enumerate([(-15.,12.,6.1),(26.,-6.,7.),(67.,-72.,5.2),(177.,-21.,5.6),(181.,-31.,5.1),(83.,16.,7.1),(126.,-73.,6.6),(123.,5.,4.72)]):
        part(a,apple,(x,0.,z),rot_y(j),rose if j%3 else zest,r)
    for j,s in enumerate([1.,79.,138.,221.,298.,395.,468.,501.,543.,582.,624.]):
        side=1-2*(j%2)
        b=w.frame(s,side*13.)
        p=w.point(s,side*15.1)
        if w.start<s<w.end and side>0:continue
        part(a,spoon,p,rot_y(.116*side)@b,1.043)
    rng=Random(124)
    for s in np.linspace(5.,w.length-5.,63):
       if w.start-7.<s<w.end+7.:continue
       for j in range(rng.randrange(2,8)):
          pos=w.point(s+rng.uniform(-3.,3.),(1 if int(s)%2 else -1)*rng.uniform(9.63,18.3))
          if j%5:hoop(a,(oat,berry,rose,zest)[j%4],pos+.349*Y,.662,.312,unit(Y+X*rng.uniform(-.22,.21)),12,6)
          else:a.ball(berry,pos+.618*Y,(.699,.663,.699),11,7)
    for s in [42.,140.,207.,279.,387.,484.,596.]:part(a,flagline,w.point(s,0.,17.),w.frame(s),52.,0.,8.12,3.42,14,int(s))
    street(a,w)
    part(a,gate,w.point(0.),w.frame(0.))
    a.bake('kitchen')
    save(pack(a),"places","kitchen")


# The mown strip is defined by the track's world footprint, including both branches.
def footprint(w):
    s=np.linspace(0.,w.length,int(w.length/.354))
    points=[]
    for d in s:
       for x in ([-3.81,3.81] if w.start<d<w.end else [-3.88,0.,3.88]):
          points.append(w.point(d,x)[[0,2]])
    return cKDTree(points)

def foliage(a,field,seed):
    rng=np.random.default_rng(seed)
    q=rng.uniform([-29.,-150.],[244.,117.],(56400,2))
    nearby=field.query(q)[0]
    keep=(nearby>5.87)&(nearby<23.1)
    q=q[keep];side=nearby[keep]
    for i,base in enumerate([0x748e13,0x44640b,0x5d8209,0x899f32,0x9db821]):
        x,z=q[i::5].T
        pts=np.c_[x,x*0.-.043,z]
        height=(.35+.83*rng.random(len(pts)))*np.interp(side[i::5],[5.,7.,8.7,19.,23.],[.551,1.67,4.283,7.77,16.9])
        color=np.array(rgb(base))
        vals=np.linspace(0.,1.,44)[:,None]
        diffuse=(color[None]*np.interp(vals,[0.,.345,1.],[.43,.881,1.31]))[:,None,:].repeat(4,axis=1)
        m=Finish("Lawn",two_sided=True,diffuse=diffuse,roughness=.879)
        tilt=rng.normal(size=pts.shape)*.171*height[:,None];tilt[:,1]=0.
        heading=Y*height[:,None]+tilt
        tufts(a,m,pts,heading,rng.uniform(.194,.627,len(pts)),seed=i*774+23,bend=tilt*.947-Y*height[:,None]*.169,segments=2)
def bloom(a,c,r,h,seed,yellow):
    rng=Random(seed)
    t=np.linspace(0.,1.,10)
    p=c+t[:,None]*(h*Y+rng.uniform(-1.,1.)*X)+np.sin(t[:,None]*pi)*Z*h*.114
    line(a,leaf,p,.148*r,7)
    for i in [3,6]:
        pos=p[i]
        tip=pos+np.asarray([rng.choice([-1,1])*2.4,.781,rng.uniform(-1.5,1.5)])*r
        width=unit(np.cross(tip-pos,Y))*.581*r
        mid=(pos+tip)*.5
        a.grid(leaf,[[pos+width*.056,pos,pos-width*.056],[mid+width,mid+.237*r*Y,mid-width],[tip+width*.013,tip,tip-width*.013]])
    b=rot_x(rng.uniform(.361,1.43))@rot_y(rng.uniform(0.,tau))
    u,vv,back=b
    p=p[-1]
    a.ball(buttercup,p,(r*.596,r*.428,r*.531),10,6)
    if not yellow:
       for j in range(12):
           t=j*tau/12
           axis=(u*cos(t)+back*sin(t))*r
           width=unit(np.cross(axis,vv))*.386*r
           base=p+axis*.147
           top=p+axis*1.54+vv*rng.uniform(-.207,.392)*r
           mid=p+axis+vv*.21*r
           for f in [False,True]:
              a.grid(china,[[base-width*.382,base,base+width*.382],[mid-width,mid-vv*.117*r,mid+width],[top-width*.348,top+axis*.15,top+width*.348]],flip=f)
    else:
       t=np.arange(128)*2.399963
       radius=np.sqrt(np.arange(128)/128.)
       dirs=(np.cos(t[:,None])*u+np.sin(t[:,None])*back)*radius[:,None]
       tuft=sw("Dandelion",0xffc807,.769,light=.033,two_sided=True)
       tufts(a,tuft,p+dirs*r*.286,r*(.701*dirs+(.859-.444*radius[:,None])*vv),.104*r,seed=seed,segments=1)
def pickets(a,w):
    for y in [4.57,22.69]:
        a.box(timber,(0.,y,-.913),(w,2.7,1.98),scale=11.4)
    for i in np.arange(-w*.5,w*.5,7.462):
        height=27.349+sin(2.137*i)*1.047
        rounded(a,cream,(i,height*.5,0.),(7.13,height,1.518),.182,q=1)
        for t in (1.,-1.):
            a.box(cream,(i+t*1.552,height+.49,0.),(3.62,2.212,1.523),rot_z(-.551*t))
        for y in [4.57,22.69]:
            cyl(a,chrome,[i,y,.778],.162,.094,Z,7)
def ball(a,p,r):
    # A slightly scratched striped beach ball.
    for j in range(10):
        u,t=np.meshgrid(np.linspace(j,j+1,7)*tau/10.,np.linspace(-pi*.499,pi*.499,15))
        sphere=np.stack([np.cos(u)*np.cos(t),np.sin(t),np.sin(u)*np.cos(t)],axis=-1)@rot_z(.317)
        a.grid((china,rose,china,sunny,china,sky_blue,china,spearmint,china,rose)[j],sphere*r+p,normal=sphere,flip=True)
    hoop(a,china,p+Y*r*.884,r*.425,r*.013)
def lawn():
    w=WAYS[2]
    a=Course("Dandelion Downs")
    with lays(a,Coating.TURF):
        a.plate(grass,(-125.,-.017,205.),(385.,-.017,205.),(385.,-.017,-290.),(-125.,-.017,-290.),(39.,35.))
    surface.grade(a,w,grass)
    field=footprint(w)
    foliage(a,field,97)
    for x,z,l,d in [(-39.,-13.,264.,pi*.5),(251.,-13.,264.,-pi*.5),(105.,-149.,299.,0.),(105.,118.,299.,pi)]:
        part(a,pickets,(x,.0,z),rot_y(d),l)
    rng=Random(7987)
    for index in range(240):
        x=rng.uniform(-38.,247.);z=rng.uniform(-136.,112.)
        d=field.query([x,z])[0]
        if d<14.:continue
        if d>32. or rng.random()>.87:
            radius=min(d-8.,rng.uniform(7.,24.))
            border(a,(x,-.734,z),"huckleberry" if index%3 else "salmonberry",(1.714+rng.random()*.294)*radius,radius,2.14*index,index)
    for i in range(11):
        border(a,(-53.+32.*i,0.,-163.),"alder",78.+32.*rng.random(),33.4,1.399*i,i)
    for i in range(196):
        side=1-2*(i%2)
        d=w.length*(i+rng.random())/196.
        p=w.point(d,side*rng.uniform(11.74,20.33))
        p[1]=0.
        if field.query(p[[0,2]])[0]<7.623:continue
        bloom(a,p,rng.uniform(.699,2.096),rng.uniform(4.44,14.61),17+i*134,i%3==1)
    for x,z,r in [(27.,2.,11.1),(98.,-38.,15.3),(77.,27.,9.67),(182.,73.,14.7),(187.,-55.,7.)]:
        ball(a,np.array([x,r,z]),r)
    # A garden hose and brass couplings. The loop gives clearance at racing height.
    hose=sw("Rubber hose",0x238842,.711)
    tip=sw("Brass",0xd98b1e,.326,.684)
    for s in [48.,225.,352.,457.,613.]:
        b=w.frame(s)
        t=np.linspace(-pi*.5,pi*.5,48)
        arc=w.point(s)+b[0]*12.712*np.sin(t[:,None])+Y*16.728*np.cos(t[:,None])+.623*Y
        line(a,hose,arc,.712,10)
        for end in [0,-1]:
            cyl(a,tip,arc[end]+Y*1.132,.921,2.817,Y,12)
            for h in (.22,.73,1.62):hoop(a,dark,arc[end]+Y*h,.92,.083,Y,12,4)
        part(a,flagline,w.point(s),b,21.,0.,12.146,1.984,10,int(s))
    street(a,w);bridge(a,w,-1)
    part(a,gate,w.point(0.),w.frame(0.))
    a.bake('lawn')
    save(pack(a),"places","lawn")


# Flying through a second room. Crocheted hoops and two strands of beads
# indicate the plane of the course. All gate centres share the rail solver.
def pennants(a,at,basis,rad,seed):
    r=Random(seed)
    color=(sunny,rose,sky_blue,spearmint)[seed%4]
    for j in range(12):
        t=np.linspace(j*tau/12.,(j+1)*tau/12.,6)
        c=at+rad*np.cos(t[:,None])*basis[0]+rad*np.sin(t[:,None])*basis[1]
        line(a,color if j%2==0 else china,c,.237,8)
    for sign0 in [-1,1]:
        bar=at+Y*rad*.72+basis[0]*rad*.693*sign0
        a.bar(cord,bar,bar+Y*59.,.046,5)
        for k in range(3):a.ball(color,bar+Y*(1.46+k*1.173),(.475,.521,.475),9,5)
    for i in [3,9]:
       t=i*tau/12
       c=at+rad*np.cos(t)*basis[0]+rad*np.sin(t)*basis[1]
       a.ball(color,c,(.937,.957,.907),11,6)
def lampion(a,c,r,m):
    a.ball(m,c,(r,r*1.063,r),23,18)
    hoop(a,china,c,r,.066*r,Y)
    for x in [-1,1]:
       cyl(a,walnut,c+Y*r*x,r*.336,r*.188,Y,11)
    a.bar(cord,c+Y*r,c+Y*96.,.07,5)
    for i in range(6):
        a.bar(dark,c+X*(i-2.5)*.177*r-Y*r,c+X*(i-2.5)*.225*r-Y*1.78*r,.053,5)
def train(a,color,r=1.):
    b=Assembly("Locomotive")
    rounded(b,rose,(0.,1.38,0.),(4.5,1.12,9.97),.265)
    cyl(b,color,(0.,3.12,-1.546),1.843,6.78,Z,24)
    cyl(b,sunny,(0.,3.12,-4.978),1.73,.452,Z,24)
    rounded(b,sky_blue,(0.,3.772,3.126),(4.531,4.587,3.756),.447)
    rounded(b,rose,(0.,6.148,3.011),(5.327,.745,4.638),.214)
    rounded(b,china,(0.,4.378,1.234),(3.577,1.818,.16),.076)
    cyl(b,dark,[0.,5.516,-3.43],.746,2.573,Y,16)
    cyl(b,rose,[0.,6.779,-3.43],1.041,.889,Y,16)
    for sign0 in [-1,1]:
        rounded(b,china,(sign0*2.293,4.398,3.039),(.178,1.833,2.344),.086)
        for z in (-3.481,0.,3.397):
            cyl(b,dark,(sign0*2.181,1.364,z),1.335,.637,X,21)
            cyl(b,sunny,(sign0*2.513,1.364,z),.87,.206,X,16)
    a.join(b,Y*0.,np.eye(3)*r)
def skyroom():
    w=WAYS[3]
    a=Assembly("Up and Away")
    parquet(a,74.,-3.,241.,246.)
    walls(a,-42.,195.,-123.,112.,151.,sw("Cornflower",0x5283ba,.81))
    pictures(a,87.,-121.37,seed=5)
    for x,z,yaw,height,n in [(47.,-108.,0.,42.,2),(170.,31.,-pi/2,80.,4),(56.,95.,pi,42.,2)]:
        part(a,shelf,(x,0.,z),rot_y(yaw),99.,height,n,15.,n*17)
    # A clockwork railway, far beneath the hanging hoops.
    for i in range(8):
        s=i*14.+24.
        b=w.frame(s,0.)
        x,_,z=w.point(s,0.)
        part(a,train,(x,0.,z),rot_y(np.arctan2(b[2,0],b[2,2])),(sky_blue,sunny,spearmint)[i%3],1.)
    part(a,train,(96.,0.,-13.),rot_y(.511),rose,3.127)
    rug(a,(11.,0.,-17.),36.21,17)
    # A sixth block lifts the banner over a full climb on the second lap.
    part(a,gate,w.point(0.)-Y*.94,w.frame(0.))
    for j in [-1,1]:
        at=w.point(0.,10.*j);at[1]=0.
        for h in range(6):block(a,at+Y*3.51*(h+.5),3.49,j*.031*h,h,'SPEEDY'[h])
    for j,s in enumerate(np.linspace(22.,w.length-13.,15)):
        if w.start-3.<s<w.end+3.:continue
        pennants(a,w.point(s),w.frame(s),10.81,j)
    for side in (-1,1):
        for j,s in enumerate(np.linspace(w.start+17.,w.end-17.,4)):
            pennants(a,w.point(s,side*3.83),w.frame(s,side*3.83),7.486,j+(1 if side<0 else 0))
    turn_signs(a,w)
    for side in (-1,1):
        for j,s in enumerate(np.arange(1.,w.length,5.291)):
            pos=w.point(s,side*8.784)
            a.ball(sunny if j%2==0 else pink,pos,(.372,.38,.38),8,5)
            if w.start<s<w.end:
                strip(a,w,s,s+.829,side*.251,.415,rose,-1.615)
        for s in np.linspace(0.,w.length,188,endpoint=False):
            strip(a,w,s,s+.982,7.44*side,.317,foam,-1.615)
    for i,s in enumerate(np.arange(21.,w.length-18.,47.)):
        pos=w.point(s,20.*(-1 if i%2 else 1))
        
        lampion(a,pos+Y*(5+sin(i)*8.),3.8+(i%3)*1.319,[sunny,pink,rose,sky_blue][i%4])
    for i in range(28):
        x,z=22.+i%7*17.64,-56.+i//7*23.
        a.bar(cord,[x,75.,z],[x,151.,z],.052,5)
        q=Assembly("Hanging star")
        star(q,Y*0.,3.487,i*.72,celery)
        a.join(q,(x,75.,z),rot_x(1.38)@rot_y(i*3.78))
    save(pack(a),"places","skyroom")



def duck(a,paint):
    # Beak faces -Z. Real relief along the feather edge catches the wet rim.
    a.ball(paint,(0.,.337,.011),(.881,.607,1.081),24,13)
    a.ball(paint,(0.,1.009,-.482),(.622,.631,.593),22,12)
    a.ball(orange_pen,(0.,.893,-1.011),(.529,.169,.407),19,9)
    a.ball(rose,(0.,.868,-1.062),(.509,.041,.382),19,6)
    for i in [-1,1]:
        p=np.array([i*.41,1.117,-.899])
        a.ball(dark,p,(.102,.124,.092),13,7)
        a.ball(china,p-Z*.062+Y*.053,(.033,.036,.038),7,4)
        a.ball(paint,(i*.778,.449,.162),(.267,.312,.696),17,8)
    a.ball(paint,(0.,.706,.889),(.388,.218,.36),15,7)
    hoop(a,paint,[0.,.276,0.],.817,.014,Z,29,4)
def bottle(a,h,r,m,t):
    a.revolve(m,Y*0.,[(0.,.01),(.09,.89*r),(.312,.957*r),(.219*h,r),(.817*h,r),(.876*h,.74*r),(.899*h,.466*r)],Y,23)
    cyl(a,china,Y*h*.937,r*.518,h*.157,Y,18)
    cyl(a,m,Y*h*1.038,r*.556,h*.043,Y,18)
    decal(a,label(t,0x114774,size=256),Y*h*.576+Z*(r+.069),X*1.347*r,Y*.786*r)
    for sign0 in [-1,1]:hoop(a,china,Y*(h*.573+sign0*r*.746),r,.038*r,Y,23,5)
def tub():
    w=WAYS[4]
    a=Assembly("Bubble Rapids")
    walls(a,-66.,159.,-152.,153.,128.,sw("Mist",0x4ea2be,.911))
    # Ceramic bottom and rim turn up the sides. The live water plane is at y=0.
    rounded(a,china,(47.,-10.43,3.),(166.,7.,251.),2.77,q=3)
    for x,z,b,l in [(-33.,4.,pi*.5,243.),(127.,4.,-pi*.5,243.),(47.,-114.,0.,169.),(47.,121.,pi,169.)]:
        q=rot_y(b)
        rounded(a,china,(x,1.66,z),(l,22.,11.92),3.187,q,4)
        rounded(a,blue_tile,(x,12.12,z),(l,1.352,12.501),.581,q,2,rep=.11)
    part(a,walltiles,(45.,0.,-147.),np.eye(3),216.,120.,2.,blue_tile,china,14.4)
    part(a,walltiles,(156.,0.,0.),rot_y(-pi*.5),288.,120.,2.,blue_tile,china,14.4)
    # Dressed tap and hot/cold mixer knobs.
    for x,m in [(17.,rose),(45.,sky_blue)]:
        cyl(a,chrome,[x,15.78,-114.],3.72,7.608,Y,26)
        for direction in (X,Z):cyl(a,chrome,[x,21.,-114.],1.17,13.114,direction,18)
        cyl(a,china,[x,21.,-114.],3.218,3.6,Y,22)
        cyl(a,m,[x,23.,-114.],2.373,.572,Y,22)
    t=np.linspace(0.,pi,32)
    line(a,chrome,[(31.,12.,-114.),(31.,34.,-114.),*[(31.,35.+11.*sin(f),-103.-11.*cos(f)) for f in t],(31.,29.,-92.)],1.936,15)
    for i in range(3):hoop(a,chrome,[31.,29.3+i*.72,-92.],2.05,.271)
    for j,(x,z) in enumerate([(78.,-114.),(63.,-114.),(-32.,23.),(126.,36.),(126.,56.),(-32.,-11.),(47.,121.)]):
        part(a,bottle,(x,12.82,z),rot_y(.69*j),27.+4.71*(j%3),6.12,(pink,sky_blue,sunny,spearmint)[j%4],["SUDS","FOAM","SOAP"][j%3])
    for x,z,r,ang in [(24.,-35.,7.41,2.534),(-19.,-79.,6.121,2.191),(85.,-69.,9.11,4.09),(57.,46.,5.914,1.866),(12.,88.,7.93,.84),(108.,-9.,5.12,.763)]:
        part(a,duck,(x,0.,z),rot_y(ang)*r,sunny)
    for j,s in enumerate(np.arange(2.,w.length,6.911)):
        for side in [-1,1]:
            pos=w.point(s,7.881*side)
            pos[1]=.394
            a.ball(china if j%2 else (pink if side<0 else sunny),pos,(.914,.864,.945),13,7)
            if w.start+4.<s<w.end-4.:
                a.ball(rose,w.point(s,.033*side,.11),(.339,.323,.34),9,5)
    rng=Random(469)
    field=footprint(w)
    for j in range(282):
        pos=np.asarray([rng.uniform(-26.,119.),0.,rng.uniform(-105.,113.)])
        if field.query(pos[[0,2]])[0]<8.42:continue
        for i in range(rng.randrange(3,12)):
            where=pos+np.asarray([rng.uniform(-2.87,2.92),rng.uniform(-.476,.814),rng.uniform(-2.91,2.917)])
            size=rng.uniform(.36,1.647)
            a.ball(foam_white,where,[size]*3,7,5)
    for j in w.jumps:jump(a,w,j)
    turn_signs(a,w)
    part(a,gate,w.point(0.),w.frame(0.))
    for s in (67.,141.,220.,286.,379.):
       if w.start<s<w.end:continue
       b=w.frame(s)
       for i in (-1,1):
          start=w.point(s,13.4*i)
          cyl(a,cream,start+Y*5.2,.218,14.98,Y,9)
          hoop(a,sunny,start+Y*.11,1.58,.562,Y,17)
       part(a,flagline,w.point(s),b,26.8,0.,12.146,1.114,13,int(s))
    save(pack(a),"places","tub")
if __name__=="__main__":
    for build in (kitchen,lawn,skyroom,tub):
        if len(sys.argv)==1 or build.__name__ in sys.argv:build()
