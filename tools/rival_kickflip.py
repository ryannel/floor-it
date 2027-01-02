"""Kickflip. A cast canvas high-top, battery box under the tongue and a maple deck."""
from tracing import *

def seam(a,points,material=linen,width=.006,n=12):
    pts=np.asarray(points)
    ab=np.linalg.norm(np.diff(pts,axis=0),axis=-1).cumsum()
    t=np.linspace(0,ab[-1],n,endpoint=False)
    for u in t:
        p,q=np.c_[*[np.interp([u,u+ab[-1]*.6/n],np.r_[0,ab],x) for x in pts.T]]
        a.bar(material,p,q,width,3,False)


last=Trace(15)
cotton=sw("Warm cotton",0xEDCC97,.583)
carving=sw("Pale laminate",0xD79847,.42)
sole_edge=sw("Outsole",0xA56D36,.659)
cushion=sw("Charcoal cushion",0x241C1A,.432)
nubuck=sw("Piping",0x48322B,.527)


def outline(points,y,scale=1.):
    # Right side runs from toe to heel. Clockwise from above in the XZ
    # plane, reverse here so that the horizontal caps have normals +Y.
    half=np.array([[w,y,z] for z,w in points])
    rim=np.concatenate([half,half[-2:0:-1]*[-1,1,1],half[:1]])
    return (rim*[scale,1.,scale])[::-1]


def deck(a,m):
    points=[(-1.369,0),(-1.355,.186),(-1.313,.329),(-1.248,.433),(-1.153,.519),
          (-1.024,.581),(-.851,.617),(-.59,.639),(-.32,.647),(-.1,.649),
          (.196,.648),(.442,.644),(.65,.636),(.806,.621),(.977,.588),
          (1.107,.523),(1.209,.459),(1.302,.342),(1.351,.185),(1.369,0.)]
    section=np.array([outline(points,y,b) for y,b in [
        (.445,.97),(.453,.991),(.477,1.),(.52,1.),(.55,.995),(.559,.976)]])
    # A kick at each end and alternating plies visible along the edge.
    deck_y=section[:,:,1]
    deck_y+=.035*np.maximum(np.abs(section[:,:,2])-.875,0.)**1.41
    section=last.form(section,"side",.024,lock=np.abs(section[:,:,0])<.17)
    skin(a,veneer,section)
    for i,col in ((1,carving),(2,caramel),(3,carving),(4,caramel)):
        tube(a,col,section[i],.006,3)
    fan(a,veneer,section[0],[0.,.445,0.],-Y)
    fan(a,veneer,section[-1],[0.,.559,0.],Y)
    # Hanger and the two bushings above each kingpin. Leave the space
    # swept by the steering rods free.
    for z in (m.d.f,m.d.b):
        block(a,gunlight,(0,.421,z),(.698,.054,.213),.025)
        for x in (-.222,.222):
            for h in (-.061,.061):
                chassis.bolt(a,x,.394,z+h,.028,x*2.7+h)
        for s in (-1,1):
            stud(a,chrome,[s*.314,.422,z],Y,.047,.045,10)
            a.bar(iron,[s*.139,.233,z],[s*.288,.393,z],.05,7)
        turn(a,iron,[0,.352,z],[(-.074,.089),(-.041,.123),(.03,.134),(.06,.099)],Y,12)
        turn(a,caramel,[0,.389,z],[(-.067,.095),(-.052,.137),(-.026,.129)],Y,12)
        stud(a,steel,[0,.301,z],-Y,.087,.033,6)
        chassis.bolt(a,0,.267,z,.039,.41)
    # Sacrificial slide rails under the veneer, between the trucks.
    for s in (-1,1):
        block(a,celery,[s*.409,.434,0.],[.061,.045,1.08],.021)
        for z in [-.457,0.,.457]:
            chassis.bolt(a,.409*s,.411,z,.021,.326*s)


def foxing(a):
    # Sole widths follow the waist of the foot before flaring at the heel.
    sole=[(-1.175,0.),(-1.168,.101),(-1.143,.197),(-1.074,.284),
        (-.984,.348),(-.866,.427),(-.728,.49),(-.602,.528),(-.475,.546),
        (-.331,.558),(-.193,.562),(-.024,.556),(.15,.536),(.294,.518),
        (.422,.499),(.579,.481),(.739,.478),(.851,.454),(.951,.418),
        (1.042,.351),(1.11,.284),(1.149,.199),(1.169,.107),(1.18,0.)]
    tract=np.array([outline(sole,y,k) for y,k in [
         (.551,.923),(.564,.972),(.59,.993),(.652,1.),(.713,1.),(.775,.99),(.799,.959),(.801,.921)]])
    tract[:,:,1]+=.083*np.maximum(np.abs(tract[:,:,2])-.574,0.)**1.7
    tract=last.form(tract,"side",.019,lock=np.abs(tract[:,:,0])<.236,
                    fair=.238,tension=.153)
    skin(a,gum,tract)
    tube(a,sole_edge,tract[1],.017,4)
    tube(a,cotton,tract[3],.005,3)
    tube(a,linen,tract[6],.009,4)
    fan(a,gum,tract[-1],[0.,.799,0.],Y)
    fan(a,sole_edge,tract[0],[0.,.551,0.],-Y)
    # Twill embossed into the rubber around the toe.
    for sign in (-1,1):
        for i in range(-7,8):
            t=np.linspace(-.049,.049,4)
            angle=.141*i+sign*t*1.442
            path=np.c_[.381*np.sin(angle),.709+t,-.848-.331*np.cos(angle)]
            tube(a,gum,path,.006,4)


def toe(a):
    profile=[(-1.163,.057,.857),(-1.141,.135,.922),(-1.085,.237,.978),
       (-1.014,.313,1.016),(-.922,.379,1.059),(-.822,.441,1.089),
       (-.736,.475,1.107),(-.654,.498,1.109),(-.583,.513,1.115)]
    t=np.linspace(0,pi,17)
    box=np.array([np.c_[w*np.cos(t),.782+(h-.782)*np.sin(t)**.867,z+t*0.] for z,w,h in profile])
    box=last.form(box,"roof",.045,lock=box[:,:,1]<.864,fair=.241)
    box=last.form(box,"side",.027,lock=np.abs(box[:,:,0])<.315)
    skin(a,gum,box)
    fan(a,gum,box[0],[0.,.804,-1.164],-Z)
    fan(a,leather,box[-1],[0.,.852,-.583],Z)
    tube(a,sole_edge,box[-1],.011,6)
    tube(a,cotton,box[-2],.006,5)

def sneaker(a):
    foxing(a)
    toe(a)
    # The boot changes from a round toe to a cut-away topline. The stations
    # are measured on the green shoe. The top four eyelets live on the tongue.
    # z, width at sole, width at upper edge, upper height
    stations=np.array([
         (-.607,.518,.333,1.027),(-.538,.531,.337,1.041),
         (-.463,.539,.337,1.056),(-.355,.548,.343,1.078),
         (-.262,.549,.341,1.107),(-.174,.551,.336,1.134),
         (-.056,.548,.342,1.181),(.054,.539,.349,1.233),
         (.153,.528,.353,1.315),(.244,.511,.368,1.409),
         (.321,.501,.357,1.477),(.408,.492,.365,1.529),
         (.54,.48,.356,1.552),(.622,.476,.353,1.558),
         (.721,.471,.349,1.563),(.809,.452,.339,1.569),
         (.902,.425,.322,1.574),(.979,.386,.283,1.578),
         (1.049,.336,.224,1.574),(1.095,.291,.146,1.572),
         (1.127,.228,.076,1.566),(1.145,.136,.033,1.56),
         (1.153,.0,.0,1.554)])
    heel=[]
    for s in (-1,1):
        q=[]
        for i,(z,w,hx,h) in enumerate(stations):
            t=np.array([0.,.128,.263,.457,.622,.837,.961,1.])
            u=(z+.6)/1.75
            # The heel slopes forward from a rounded rubber edge.
            x=w+(hx-w)*t**(1.47+.28*(1.-u))
            z1=z+max(0.,z-1.024)*(.192-.358*t)
            q.append(np.c_[s*x,.778+(h-.778)*t,z1])
        q=np.array(q)
        lock=(np.abs(q[:,:,0])<.208)|(q[:,:,1]<.813)
        lock[:10,-1]=True
        q=last.form(q,"side",.052,lock=lock,fair=.241,tension=.134)
        q=last.form(q,"tail",.033,lock=q[:,:,2]<.991,fair=.268)
        skin(a,weave,q,s<0)
        # A soft rolled cuff and a lining folded over the top edge.
        high=q[:,-1]
        inward=-s*X*np.clip((1.15-high[:,2:])/.109,0.,1.)
        inward-=Z*np.clip((high[:,2:]-.881)/.229,0.,1.)
        inner=high+np.clip(.017+.121*(high[:,2:]-.1),.017,.036)*inward-Y*.009
        tube(a,cotton,high,.012,5)
        skin(a,celery,[high,inner],s>0)
        low=inner.copy()
        low[:,1]=.787
        skin(a,cushion,[inner,low],s>0)
        tube(a,celery,inner,.011,5)
        seam(a,q[:,-2]+s*.005*X,width=.0048,n=34)
        seam(a,q[:16,1]+.006*s*X,width=.005,n=25)
        wing=q[:11,-3]+s*.006*X
        tube(a,celery,wing,.012,5)
        seam(a,wing+.014*s*X,n=21)
        heel.append(q[-4:])
        # An applique printed on the curved quarters, well clear of the seam.
        points=[[.673,1.189]]
        for k in range(10):
            az=k*pi*.2
            r=.246 if k%2==0 else .109
            points.append([.673+r*sin(az),1.189+r*cos(az)])
        strip_print(a,linen,weave,points,
                    [[0,i+1,(i+1)%10+1] for i in range(10)],s,.004,(.281,.538))
    # Heel tab follows the curved back of the cuff.
    # Trace the ribbon on the back of the boot, using the centre line
    # separately to avoid an open seam in the black lining.
    back=heel[0][-1]+Z*.015
    u=np.array([-.103,-.079,0.,.079,.103])
    ribbon=np.array([p+np.c_[u,u*0.,-.968*u*u] for p in back])
    skin(a,celery,ribbon)
    for i in (0,-1):
        seam(a,ribbon[:,i]+Z*.006,n=13)
    # A high-back vinyl bucket seat visible above the collar.
    cap(a,leather,[(.796,.625,.323,.431,.265),(.871,.636,.314,.423,.271)])
    block(a,leather,[0,.936,.615],(.381,.162,.338),.043)
    seat(a,[0.,1.074,.796],.523,.622,.414,cushion,nubuck,False)
    rounded(a,cushion,[0.,1.652,.927],(.481,.339,.251),.124,rot_x(.24),2)
    for x in (-.123,-.042,.042,.123):
        tube(a,nubuck,(np.array([[x,1.589,.804],[x,1.693,.804],[x,1.749,.814],
             [x,1.792,.848],[x,1.821,.91],[x,1.82,.965],[x,1.798,1.006]])-[0.,1.652,.932])@rot_x(.24)+[0.,1.652,.927],.008,4)

def laces(a):
    # The tongue is a battery lid. Its upholstered face, eyelets, crossed
    # cotton laces and both loops of the bow travel on one hinge.
    lid=a.leaf("tongue","Tongue",[0,1.095,-.565],-X,.908)
    path=np.array([[-.555,1.109],[-.468,1.124],[-.367,1.144],[-.263,1.171],
                   [-.157,1.21],[-.077,1.252],[.01,1.295],[.107,1.36],
                   [.162,1.414],[.209,1.493],[.241,1.538]])
    sheet=np.array([[[x,h-.632*x*x,z] for x in np.linspace(.284,-.284,11)] for z,h in path])
    skin(lid,weave,sheet)
    jamb(lid,celery,sheet,Y,.027)
    for s in (-1,1):
        tube(lid,cotton,sheet[:,0 if s==1 else -1],.008,5)
        seam(lid,sheet[:,1 if s==1 else -2]+.006*Y,width=.004,n=18)
        pts=np.array([[s*.201,h-.018,z] for z,h in path[[1,3,5,7]]])
        for i,p in enumerate(pts):
            up=unit(Y+s*.247*X-(.216+i*.126)*Z)
            turn(lid,gold,p,[(-.021,.058),(.008,.061),(.024,.056),
                 (.029,.046),(.019,.036),(-.027,.036)],up,13)
            stud(lid,ink,p-up*.009,up,.039,.004,9)
            if i==3:continue
            end=pts[i+1]*[-1,1,1]
            flow=[]
            for t in np.linspace(0,1,11):
                draw=(1-t)*p+t*end
                draw+=unit(Y-(.218+i*.14)*Z)*(.023+sin(pi*t)**.652*(.083+.038*s))
                flow.append(draw)
            tube(lid,linen,flow,.036,7)
        tube(lid,cotton,[pts[-1],pts[-1]+Y*.044,[s*.134,1.501,.061],[.0,1.546,.067]],.035,7)
        ts=np.linspace(0,tau,22)
        loop=np.c_[s*(.244-.221*np.cos(ts)),1.523+.097*np.sin(ts)-s*.039*np.cos(ts),.026+.129*np.sin(ts+.457)+s*.054*(1.-np.cos(ts))]
        tube(lid,linen,loop,.041,7)
        tail=[[0.,1.524,.043],[s*.238,1.581,.017],[s*.365,1.549,.027],
               [s*.435,1.458,.082],[s*.5,1.279,.154],[s*.511,1.162,.193]]
        tube(lid,cotton,tail,.026,7)
        stud(lid,gold,tail[-1],unit([s*.092,-1,.37]),.029,.064,8)
        # Strap in a cell pack and expose the fuse box when the shoe opens.
        block(a,slate,[s*.135,.852,-.272],(.217,.109,.468))
        a.bar(sky,[s*.121,.928,-.479],[s*.121,.928,-.025],.075,10)
        # Hinge the battery lid to the toe cap beneath the rolled seam.
        inset_hinge(a,lid,s*.10,Z*.017,-Z*.026,radius=.003)
    for z in (-.383,-.151): block(a,slate,[0,1.,z],(.416,.019,.042))
    oval(lid,cotton,[0,1.538,.057],[.093,.082,.107])
    for x in (-.035,.035):
        tube(lid,linen,np.c_[np.full(12,x),1.534+.073*np.sin(np.linspace(0,tau,12)),.06+.097*np.cos(np.linspace(0,tau,12))],.011,5)


def kickflip(m):
    a=die(m)
    deck(a,m)
    sneaker(a)
    for p in m.exhaust: pipe(a,p,.034)
    for s in (-1,1):
        lamp_flute(a,[s*m.head[0],*m.head[1:]],-Z,.119,False,15)
        lamp(a,[s*m.stop[0],*m.stop[1:]],Z,.083,scarlet,12)
        a.bar(chrome,[s*.299,.559,-1.207],[s*.299,.816,-1.207],.039,8)
        a.bar(chrome,[s*.252,.559,1.201],[s*.252,.749,1.201],.031,8)
    for end in (-1,1):
        tube(a,chrome,[[-.398,.619,1.164*end],[-.299,.619,1.241*end],[0.,.619,1.263*end],[.299,.619,1.241*end],[.398,.619,1.164*end]],.034,7)
    gauges(a,m,.532,.117,.014)
    # A two-legged dashboard stand leaves space for the pedals and
    # clears the moving tongue at the front of the cockpit.
    for s in (-1,1):
        tube(a,iron,[[s*.187,.856,.395],[s*.187,1.032,.359],
                     [s*.187,1.167,.223],[s*.187,1.241,.207]],.022,7)
        stud(a,gun,[s*.187,.867,.395],Y,.038,.023,8)
    pedals(a,m,.871,.311,.86)
    laces(a)
    return a
