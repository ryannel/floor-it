"""Shared scale kit for the playspace. At this scale a floorboard is six metres wide."""
from shop import *
from random import Random

cream=sw("Painted white",0xf4eadc,.57)
sky=sw("Mineral blue",0x77a4b9,.9)
chart=sw("Paper yellow",0xffc225,.77,light=.10)
orange_pen=sw("Vermilion",0xed460b,.55)
paintbox=[textile('Gouache',v) for v in (0x076fa3,0xe64214,0xffbb1b,0x269889,0xb53539,0x5255ac,0xe1d2b5,0xa9d463)]
paper=sw("Pages",0xffedc2,.88)
timber=oak(4,1)
tape=textile("Paper tape",0x1289da)
base=sw("Graphite",0x313035,.69)
boxboard=sw("Cardboard",0xb87e43,.88)
@memo(None)
def board(seed,shade):
    from atelier import stock
    if shade: return oak(seed,shade)
    return stock("Lacquered oak","home",1,.599,.018,gain=np.array([1.118,1.103,1.058])*(.94+seed*.032),bump=.108)
def parquet(a,x,z,width,depth,style=0):
    r=Random(475)
    w=6.9
    for i in np.arange(x-width*.5,x+width*.5,w):
        k=z-depth*.5-r.uniform(0,55)
        while k<z+depth*.5:
            h=r.uniform(51,74)
            m=board(r.randint(1,3),style)
            # grain parallels Z, long sides are at constant U
            a.plate(m,(i,-.003,k+h),(i+w-.043,-.003,k+h),(i+w-.043,-.003,k+.043),(i,-.003,k+.043),(1,2.272),(r.random(),r.random()))
            k+=h
    a.box(sw("Gaps",0x4b2f24),(x,-.124,z),(width+20,.18,depth+8))
def block(a,c,sz,turn=0.,col=1,letter="B"):
    m=paintbox[col%len(paintbox)]
    b=rot_y(turn)
    rounded(a,timber,c,(sz,sz,sz),sz*.053,b,2)
    for dx in (1,-1):
        for k in (0,2):
            forward=b[k]*dx
            right=np.cross(Y,forward)
            q=np.stack([right,Y,forward])
            pos=c+forward*sz*.494
            for i in (1,-1):
                a.box(m,pos+Y*i*sz*.404,(sz*.91,.11*sz,sz*.027),q)
                a.box(m,pos+right*i*sz*.394,(sz*.11,.87*sz,sz*.028),q)
            decal(a,label(letter,m.rgb),pos+forward*sz*.017,right*sz*.46,Y*sz*.592)
def pencil(a,r,l,col=1):
    m=paintbox[col%len(paintbox)]
    a.revolve(m,(0,0,0),[(0,r),(l,r)],Z,6)
    a.revolve(timber,(0,0,0),[(-2.87*r,.19*r),(0,r)],Z,8)
    a.revolve(m,(0,0,0),[(-3.43*r,.02*r),(-2.87*r,.19*r)],Z,12)
    band(a,metal,Z*l,Z,r*1.04,1.66*r,.12*r,20)
    spoke(a,sw('Eraser',0xe68178),Z*(l+1.6*r),Z,r,r*.79,16)
def book(a,c,s,col,turn=0.):
    b=rot_y(turn)
    x,y,z=s
    w=min(.193,y*.12)
    for t in (1,-1):
        rounded(a,paintbox[col%8],c+t*Y*(y-w)*.5,(x,w,z),w*.45,b,1)
    rounded(a,paper,c,(x-.28,y-w*2,z-.31),.105,b,1)
    rounded(a,paintbox[col%8],c-b[0]*(x*.5-.091),(.4,y,z),.19,b,2)
    for j in range(1,5):
        a.box(sw('Folio',0xdfc693),c+Y*(y-2*w)*(j/5-.5),(x-.256,.018,z-.292),b)
    for j in range(2):
        a.box(pale,c-b[0]*(x*.5+.116)+b[2]*(j-.5)*z*.714,(.04,y*.77,z*.024),b)
def stack(a,x,z,y,w,d,n,seed):
    r=Random(seed);cursor=0
    for i in range(n):
        h=y/n
        book(a,np.array([x,cursor+h*.5,z]),(w,h,d),r.randrange(7),r.uniform(-.082,.082))
        cursor+=h
@memo(None)
def kraft(darkness=0):
    d=scatter(256,126,(4,12,39,158,242))
    y,x=np.indices((256,256))
    wave=np.cos(tau*x/13.)
    c=mix((146,90,42),(230,176,112),saturation(.62+d*.122+wave*.055))
    return Finish('Corrugated paper',roughness=.91,diffuse=c*(1.-darkness), normal=relief(d*.255+wave*.26))
def card_edge(a,origin,width,h,turn=0.,r=.13):
    front=rot_y(turn)
    x,y,z=front
    for s in (-1,1):
        a.box(kraft(0),origin+y*h*.5+z*(.421*s*r),(width,h,.158*r),front,scale=3)
    a.box(kraft(.43),origin+y*(h-.039),(width,.023,r*.81),front)
    n=round(width/r)
    freq=np.linspace(0,tau*n,n*6+1)
    w=width*np.linspace(-.5,.5,len(freq))
    ps=origin+x*w[:,None]+y*h+z*np.cos(freq[:,None])*r*.38
    p=np.stack([ps+z*-r*.048,ps+z*r*.048])
    a.grid(kraft(.04),p,flip=True)
    for s in (-1,1):
        a.box(kraft(.25),origin+y*h*.5+x*width*.5*s,(.021,h,r*.91),front)

def crayon(a,r,l,col):
    m=paintbox[col%8];wrap=sw("Wrapper",tuple(round(100+v*.591) for v in m.rgb))
    a.revolve(m,(0,0,0),[(-r*1.52,.00001),(-r*1.5,r*.322),(-r*.36,r*.893),(0,r*.946),(r*.11,r*.918),(l,r*.917),(l+.075,r*.811),(l+.079,.00001)],Z,18)
    cyl(a,wrap,Z*l*.465,r,l*.827,Z)
    for k in (.151,.781):
        for j in (0.,.042):
            cyl(a,m,Z*l*(k+j),r*1.005,r*.124,Z)
def star(a,c,sz,turn=0.,m=chart):
    angle=np.linspace(turn,turn+tau,11)
    u=sz*np.where(np.arange(11)%2,.407,1.)
    vs=np.array(c)+(u*np.sin(angle))[:,None]*X-(u*np.cos(angle))[:,None]*Z
    a.mesh(m,np.vstack([c,vs]),np.tile(Y,(12,1)),[[.5,.5]]+[[.5+.45*sin(i),.5+.45*cos(i)] for i in angle],[[0,i+2,i+1]for i in range(10)])
def tray():
    a=Assembly("The toy box")
    # tabletop
    p=Assembly('table')
    parquet(p,0.,0.,54.,54.,2)
    a.join(p,-Y*.17,rot_y(1.37))
    x=6.136
    z=3.863
    a.box(kraft(0),(0.,-.084,0.),(x*2,.168,z*2),scale=3.)
    for s in (-1,1):
        card_edge(a,Z*z*s-Y*.165,x*2+.154,1.052)
        card_edge(a,X*x*s-Y*.165,z*2-.073,1.052,pi*.5)
        card_edge(a,X*x*s/3.,z*2-.117,.537,pi*.5,.087)
        rounded(a,tape,(s*x*.68,.455,s*(z+.079)),(.782,.882,.022),.008,rot_z(.081))
        a.box(tape,(s*x*.68,.896,s*z),(.777,.021,.185))
        a.box(tape,(s*x*.68,.564,s*(z-.075)),(.777,.667,.016))
        for t in (-1,1):
            # Folded corner reinforcement.
            a.box(kraft(.076),(s*(x+.061),.368,t*(z-.25)),(.065,.921,.734))
    for k in range(-1,2):
        card_edge(a,X*(x*2/3*k),x*2/3-.058,.555,0.,.089)
    stamp=sw("Chocolate ink",0x59331e,.87)
    for i in range(-8,8):
        a.box(stamp,((i+.5)*.352,.364+.175*(-1 if i%2 else 1),z+.069),(.355,.353,.011))
    for i,(xx,zz,k,d) in enumerate([(8.7,2.7,2,-.37),(-7.09,-1.6,4,-.54),(-7.3,1.54,0,-1.86),(5.117,4.989,2,1.73),(7.23,-1.75,3,.33)]):
        part(a,crayon,(xx,.08,zz),rot_y(d),.25,2.61+i*.12,k)
    for j,(xx,zz) in enumerate([(-7.2,3.8),(3.34,4.82),(2.588,4.665),(7.1,-.614),(-2.141,-5.339)]):
        star(a,(xx,-.143,zz),.597,j*.28,pale)
        star(a,(xx,-.141,zz),.445,j*.28,paintbox[(j*3+2)%8])
    for i in range(3):block(a,np.array([i*2.15-6.1,.866,-5.94]),2.,.081*i-.139,[0,3,1][i],"GO!"[i])
    # Roll of tape
    band(a,paper,(5.805,-.166,-5.79),Y,1.227,.89,.113,36)
    band(a,tape,(5.805,-.166,-5.79),Y,1.51,.893,.295,56)
    return a
if __name__=="__main__":
    save(tray(),'places','studio')
