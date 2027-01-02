"""Dodgem. A replaceable ribbed rubber skirt under a little fairground tub."""
from rival_press import *
candy=worn("Carnival","paint",2,0xB30D10,.297)
pool=sw("Jade vinyl",0x106063,.36,.065)
surf=sw("Pool piping",0x327B77,.371,.097)

def loop(t,w,h,y,sz=0.,power=.78):
    def ease(x):return np.sign(x)*np.abs(x)**power
    return np.c_[ease(np.sin(t))*w,t*0.+y,sz-ease(np.cos(t))*h]

def skirt(a):
    t=np.linspace(0,tau,217)
    band=[]
    indent=(1.-np.cos(t*54))*.007
    for y,w,h in [(.158,.826,1.283),(.145,.861,1.322),(.171,.896,1.364),
                      (.237,.923,1.391),(.363,.923,1.39),(.427,.894,1.35),
                      (.462,.861,1.302),(.468,.796,1.259)]:
        band.append(loop(t,w-indent,h-indent,y,power=.72))
    skin(a,tread,band,True)
    inner=loop(t,.802,1.249,.163,power=.68)
    skin(a,iron,[band[0],inner,band[-1]])
    # A pressed dish riveted into the bumper ring, above the full travel
    # of the little wheels. The beam and four wheel pockets hang below it.
    waist=loop(t,.739,1.187,.473,power=.72)
    skin(a,iron,[band[-1],waist])
    fan(a,chassis.zinc,waist,[0,.473,0],-Y)
    # Face of each rib is separate from the thin mould line.
    for j in range(54):
        line=np.array([v[4*j] for v in band[1:-1]])
        tube(a,rim_black,line,.005,4)
    t=np.linspace(0,tau,49)
    for y,thick,mat in [(.472,.034,iron),(.508,.028,chrome)]:
        tube(a,mat,loop(t,.781,1.228,y),thick,7)
    a.box(base,(0,.391,0),(.683,.176,2.1))
    # Curved transverse ends join the pressed floor to both tow bars.
    for s in (-1,1):
        chassis.sump(a,[0,.473,s*1.065],.582,.163,.113,gun)
        a.box(iron,[s*.467,.405,-.024],[.27,.14,.724])
        a.box(base,[s*.464,.324,-.024],[.213,.071,.595])
        for z in (-.25,.214):
            chassis.bolt(a,.464*s,.288,z,.04,s*.488)
        a.box(chrome,[s*.683,.434,.0],[.044,.045,1.069])

def tub(a,m):
    t=np.linspace(0,tau,49)
    # The waist rises at the rounded snout, dips by the driver, then
    # climbs again to cradle the seat.
    mouth=loop(t,.569,.629,.924,.168,power=.83)
    mouth[:,1]+=.224*smoothstep((mouth[:,2]-.284)*2.)+.188*smoothstep((-mouth[:,2]+.16)*1.61)
    q=loop(t,.751,1.164,.824)
    q[:,1]+=np.cos(t)**4*.071
    mid=loop(t,.719,1.106,.905)
    mid[:,1]+=.098*np.cos(t)**4
    outer=loop(t,.678,.908,.956,.068)
    outer[:,1]+=np.cos(t)**4*.094
    top=mouth+.24*(outer-mouth)+Y*.026
    skin(a,candy,[loop(t,.775,1.208,.483),loop(t,.789,1.206,.534),
                  loop(t,.783,1.195,.657),q,mid,outer,top,mouth],True)
    tube(a,chrome,mouth,.025,7)
    lip=mouth.copy()
    lip[:,0]*=.95
    lip[:,2]=.161+.96*(lip[:,2]-.161)
    bottom=lip.copy()
    bottom[:,1]=.542
    skin(a,leather,[mouth,lip,lip-.081*Y,bottom],True)
    fan(a,leather,bottom[::-1],[0.,.542,.1],Y)
    block(a,gun,[0,.579,.223],[.594,.091,.474],.031)
    seat(a,[0,.69,.498],.888,.593,.643,pool,surf,False)
    for i in np.arange(-4,5):
        for direction in [-1,1]:
            path=[]
            for h in np.linspace(.778,1.253,10):
                x=.145*i+direction*(h-.983)*.69
                if abs(x)<.373:path.append([x,h,.452+(h-.775)*.244])
            if len(path)>1:tube(a,surf,path,.007,4)
    gauges(a,m,.53,.212,.068)
    pedals(a,m,.542,-.292,1.49)
    # Bend the ivory stripe over the actual pressed skin, including the centre ridge.
    ribbons(a,vanilla,candy,[[(-w,t),(w,t)] for t,w in
            [(-.298,.062),(-.052,.137),(.19,.209),(.524,.294)]],
            u=-X,v=unit(Y+Z),depth=(.969,1.671))
    tube(a,chrome,np.array([arr[0] for arr in (q,mid,outer,top,mouth)])+unit(Y-Z)*.007,.011,5)
    for s in (-1,1):
        flourish(a,vanilla,candy,s,[
              ((-.929,.591),(-.929,.591)),
              ((-.781,.642),(-.77,.679)),
              ((-.594,.665),(-.551,.721)),
              ((-.291,.699),(-.301,.763)),
              ((.036,.735),(.234,.835)),
              ((-.083,.564),(.103,.688)),
              ((.571,.716),(.543,.771)),
              ((.779,.751),(.739,.786)),
              ((.921,.758),(.921,.758))])
        lamp(a,[s*.486,.836,-1.077],-Z,.129,clear,14)
        turn(a,sky,[s*.486,.836,-1.077],[(.012,.102),(.026,.099),(.036,.073)],-Z,12)
        lamp(a,[s*.313,.786,1.172],Z,.094,scarlet,10)
        stud(a,chrome,[s*.488,.682,-1.086],-Z,.031,.039,7)
        chip(a,q[5:13] if s>0 else q[-13:-5],402+s,12,.006,s*X)
    g=np.linspace(0.,pi,15)
    rail=np.c_[.315*np.cos(g),.532+.29*np.sin(g),-1.228+.032*np.cos(g)**2]
    fan(a,base,rail[::-1],[0,.545,-1.219],-Z)
    tube(a,chrome,rail,.029,7)
    for x in np.linspace(-.278,.278,11):
        a.bar(chrome,[x,.543,-1.239+.033*(x/.315)**2],[x,.547+.277*np.sqrt(1.-(x/.315)**2),-1.235+.034*(x/.315)**2],.013,6,False)
    tube(a,chrome,[[-.642,.547,-.893],[-.477,.55,-1.107],[-.211,.543,-1.266],[0,.545,-1.281],[.211,.543,-1.266],[.477,.55,-1.107],[.642,.547,-.893]],.035,7)
    button(a,gold,[0,.816,-1.238],-Z,.039,.017)
    for s in [-1,1]:
        turn(a,chrome,[s*.277,.477,-1.234],[(0,.025),(.007,.048),(.146,.051),(.16,.021),(.162,0.)],Y,9)
    for s in (-1,1):
        block(a,chrome,[s*.279,.512,1.209],[.063,.139,.071],.023)
    for end in (-1,1):
        for s in (-1,1):
            a.bar(iron,(s*.194,.463,end*.709),(s*.306,.495,end*.78),.032,6)
    return mouth

def smoothstep(t):
    x=np.clip(t,0.,1.)
    return (3.-2.*x)*x*x

def dodgem(m):
    a=die(m)
    subframe(a,m,.285)
    skirt(a)
    # Recessed drive pods and the contact shoe under the centre.
    chassis.backbone(a,m.d,.121,.149,frame=iron)
    chassis.flutes(a,.121,-.024,.871,.078,count=1,metal=chassis.zinc)
    chassis.sump(a,[0,.115,-.024],.168,.462,.035,gold,fins=3)
    for s in (-1,1):
        a.box(gun,[s*.228,.244,-.022],[.177,.124,1.685])
        a.box(iron,[s*.229,.183,-.022],[.076,.042,1.591])
    tub(a,m)
    # The old contact pole has a very flexible tip.
    pivot=[0.,1.166,.953]
    rod=a.leaf("flag","Pennant",pivot,X,.285)
    end=np.array([0.,1.752,1.053])
    profile=[(-.152,.091),(-.093,.102),(-.049,.067),(.012,.053),(.019,.049)]
    axis=pennant_socket(a,rod,chrome,profile,gunlight,end)
    # The spring ends land on collars on the shaft.
    t=np.linspace(0,10*tau,71)
    rise=.069 + .0054*t
    for y in (rise[0],rise[-1]):
        button(rod,chrome,pivot+(y-.008)*axis,axis,.044,.016,9)
    coil = .043*np.cos(t[:,None])*X + .043*np.sin(t[:,None])*np.cross(X,axis)
    tube(rod,chrome,pivot+rise[:,None]*axis+coil,.012,5)
    oval(rod,chrome,end,[.069]*3,n=11)
    for side in (-1,1):
        skin(rod,clementine,[[[side*.006,y,z] for y in span] for z,span in
             [(1.025,[1.507,1.707]),(1.218,[1.503,1.614]),(1.414,[1.5,1.509])]],side<0)
    return a
