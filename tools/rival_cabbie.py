"""Cabbie. Chrome bumpers, whitewalls, a taxi lamp and a matched chequer belt."""

from tracing import *
from thrum_pipeline.asset.fabrication.profile import bend

yellow=worn('Taxi yellow','paint',1,0xF99E0E,.304)
r=Trace(10)
from dataclasses import replace
from io import BytesIO


def transfer():
    # Worn transfer printed once along the whole flank. The dark squares
    # continue onto moving parts without restarting at a door shut.
    pixels = np.array(Image.open(BytesIO(yellow.diffuse)).convert("RGB")).astype(float)
    y, x = np.indices(pixels.shape[:2])
    black = (y * 2 // len(pixels) + x * 8 // pixels.shape[1]) % 2
    coverage = black * np.clip((pixels[:, :, 0] - pixels[:, :, 2]) * 0.008, 0, 1)
    color = pixels * (1.0 - coverage[:, :, None] * [0.917, 0.911, 0.86]) + coverage[
        :, :, None
    ] * np.array([3, 5, 11])
    return replace(
        yellow, name="Enamel / Chequer", diffuse=encode(color.astype(np.uint8))
    )


check = transfer()



def waist(z):
    return cubic([-1.413,-1.34,-1.233,-.821,-.545,-.314,.289,.716,1.08,1.238,1.399],
             [.538,.595,.616,.64,.677,.708,.708,.709,.675,.645,.575],z)

def outside(z):
    return cubic([-1.418,-1.217,-.85,-.54,-.414,.25,.578,.823,1.102,1.4],
                 [.578,.561,.571,.507,.488,.478,.518,.513,.548,.552],z)

def girth(z,y):
    width=cubic([.172,.22,.28,.342,.413,.506,.604,.649,.685,.717],
              [.539,.571,.587,.608,.613,.611,.588,.562,.523,.481],y)
    return width+cubic([-1.435,-1.279,-.907,-.422,.237,.768,1.233,1.429],
                     [-.033,-.006,.007,-.002,-.001,.012,.008,-.034],z)

def archway(a,m,s,z0):
    # This wheel opening is flared and almost flat across the top.
    ang=np.linspace(0,pi,17)
    cs=np.cos(ang)
    u=-np.sign(cs)*abs(cs)**.801
    v=np.maximum(np.sin(ang),0.)**.783
    def arc(radius,h,pad):
        y=(.256 if z0>0 else .249)+h*v
        z=z0+radius*u
        x=girth(z,y)+pad
        return np.c_[s*x,y,z]
    q=np.array([arc(.303,.305,-.004),arc(.306,.309,.012),arc(.314,.312,.018),
                arc(.323,.32,.012),arc(.332,.327,.002)])
    q=r.form(q,"side",.022)
    wheelhouse(a,m.d,s,z0,q[0],.198,depth=.217,top=.639,trim=carpet)
    # Return the two short vertical heels to the liner below the flare.
    for i,sign in [(0,-1),(-1,1)]:
        end=q[:,i]
        hem=end.copy()
        hem[:,1]=.196
        hem[:,0]=s*np.linspace(.539,.551,len(hem))
        skin(a,yellow,[end,hem],s*sign<0)
    # Retain clean rolling clearance even at full suspension bump.
    # Keep both rows of checks continuous on the raised return. A shallow
    # non-printed rim is left immediately inside the folded metal.
    uv=np.stack([q[:,:,2]/.512,np.clip((.604-q[:,:,1])/.121,.001,.999)],axis=-1)
    for i in range(len(q)-1):
        inside=q[i:i+2]
        solid=(inside[0,:-1,1]+inside[1,1:,1])*.5<.488
        for finish,cells in ((yellow,solid),(check,~solid)):
            if np.any(cells):
                a.grid(finish,inside,uv[i:i+2],cells=cells[None,:],flip=s>0)
    chip(a,q[2],685+s,11,.0045,s*X)
    return q[-1]

def flank(a,s,points,moving=False):
    data=np.array(points)
    z=data[:,2]
    h=data[:,1]
    end=waist(z)
    y0=np.minimum(np.maximum(h+.005,.483-.04*np.maximum(abs(z)-1.,0.)),end-.01)
    y1=np.maximum(y0+.005,np.minimum(.604,end-.013))
    rows=[]
    for y in (h,h*.623+y0*.377,h*.24+y0*.76,y0,(y0+y1)*.5,y1,.5*(y1+end),end):
        rows.append(np.c_[s*girth(z,y),y,z])
    q=np.array(rows)
    q[0]=data
    q[-1,:,0]=s*outside(z)
    lock=np.zeros(q.shape[:2],dtype=bool)
    lock[[0,-1]]=True
    q=r.form(q,"side",.026,lock=lock,fair=.35)
    skin(a,yellow,q[:4],s>0)
    skin(a,yellow,q[5:],s>0)
    p=q[3:6]
    uv=np.stack([p[:,:,2]/.512,np.clip((.604-p[:,:,1])/.121,.001,.999)],axis=-1)
    a.grid(check,p,uv,flip=s>0)
    if moving:
        jamb(a,yellow,q if s<0 else q[:,::-1],s*X,.019)
    return q

A=-.432
B=.349

def side(a,m,s):
    def point(z,y):return [s*girth(z,y),y,z]
    front=archway(a,m,s,m.d.f)
    rear=archway(a,m,s,m.d.b)
    q0=flank(a,s,[point(-1.382,.224),point(-1.342,.191),*front,
         point(-.529,.176),point(A-.006,.178)])
    q1=flank(a,s,[point(B+.006,.181),point(.388,.18),*rear,point(1.256,.18),
          point(1.318,.193),point(1.38,.234)])
    for arc,lo,hi in [(front,q0[0,1],q0[0,-2]),(rear,q1[0,1],q1[0,-3])]:
        for i,k,p in [(0,1,lo),(-1,-2,hi)]:
            v=arc[i].copy()
            v[1]=.179
            v[0]=s*.551
            face=np.array([arc[i],p,v])
            fan(a,yellow,face,face.mean(axis=0),s*X)
    line=rocker(a,yellow,s,A-.007,B+.007,.581,.164,.249)
    tube(a,gunlight,line[1],.008,5)
    a.box(base,[s*.519,.207,-.041],[.078,.082,.802])
    a.box(soot,[s*.536,.248,-.041],[.042,.059,.792])
    leaf=a.leaf(side_key(s),"Front "+side_key(s),[s*.602,.438,A+.001],s*Y,np.deg2rad(64))
    lo=A+.008
    hi=B-.009
    q=flank(leaf,s,[point(z,.259+.014*(abs(z+.035)/.398)**4) for z in np.linspace(lo,hi,7)],True)
    # The amber door owns its glass. No strip crosses the hinge gap.
    def window(part,base0,base1,top0,top1,left,right,dx1,dx2):
        section=[]
        for t in (0.,.375,.762,1.):
            p=[]
            for u in (0.,.245,.5,.75,1.):
                z=(1-t)*(base0+(base1-base0)*u)+t*(top0+(top1-top0)*u)
                x=(1-t)*(left+u*(right-left))+t*(dx1+u*(dx2-dx1))+.007*sin(pi*t)
                y=(1-t)*waist(z)+t*(.964-.006*(2*u-1.)**2)
                p.append([s*x,y,z])
            section.append(p)
        strip=np.array(section)
        arc_glass(part,yellow,strip if s<0 else strip[:,::-1],unit(s*X+.444*Y),.019,.025,.02,soot)
        return strip
    window(leaf,lo,hi,-.106,.266,.489,.487,.38,.38)
    pane0=window(a,B+.009,.685,.294,.448,.502,.521,.38,.38)
    handles(leaf,s,[s*.571,.642,.248],.114)
    v=np.array([s*.591,.752,-.233])
    tube(leaf,chrome,[[s*.543,.661,-.259],v],.017,6)
    button(leaf,chrome,v,Z,.06,.044,12)
    stud(leaf,gun,v+Z*.038,Z,.051,.009,12)
    block(leaf.inside,saddle,[s*.555,.444,-.045],[.039,.264,.636],.022)
    block(leaf.inside,iron,[s*.525,.471,-.036],[.039,.042,.252])
    for z in [A-.018,B+.012]:
        a.box(base,[s*.497,.441,z],[.032,.367,.037])
        a.box(soot,[s*.427,.657,z],[.034,.137,.071])
    for z,b in [(A,-.106),(B,.266)]:
        a.bar(soot,[s*.419,.68,z],[s*.323,.966,b],.022,6)
    for t in (-.055,.055):
        inset_hinge(a,leaf,t,.013*Z,-.11*s*X-.02*Z)
    for lower,upper,inner,high,sign in [
       ((.49,.708,-.452),(.377,.973,-.151),(.445,.723,-.458),(.334,.974,-.169),-1),
       ((.521,.71,.685),(.38,.969,.448),(.432,.721,.759),(.328,.977,.502),1)]:
        bend0=np.array([[lower,inner],[upper,high]])*[s,1,1]
        skin(a,yellow,bend0,sign==s)
        tube(a,yellow,bend0[:,0],.014,6)
        skin(a,saddle,bend0-s*.023*X,sign!=s)
    # Close both corners under the swept glass. Stay inside the glass
    # thickness at the fixed return, avoiding skylight under the C post.
    low=np.array([[s*.519,.708,.663],[s*.521,.71,.685],[s*.467,.718,.76]])
    high=np.array([[s*.375,.949,.445],[s*.38,.969,.448],[s*.328,.977,.502]])
    skin(a,yellow,[low,high],s>0)
    outer=np.array([[s*.53,.688,.714],[s*.521,.71,.685],[s*.431,.722,.758]])
    crown=outer.copy()
    crown[:,1]-=.018
    crown[:,2]+=.041
    skin(a,yellow,[outer,crown],s>0)
    skin(a,leather,[pane0[:,-1]-s*X*.012,
          np.array([high[1]*u+low[1]*(1.-u) for u in (0.,.375,.762,1.)])],s>0)
    tube(a,yellow,high,.012,6)
    return q0,q1


def roof_and_glass(a):
    rows=[(-.213,1.002,.306),(-.172,1.031,.355),(-.095,1.043,.378),
        (.082,1.046,.383),(.298,1.041,.383),(.427,1.029,.373),(.514,1.012,.335),(.546,.993,.31)]
    u=np.array([1.,.945,.84,.665,.371,0.,-.371,-.665,-.84,-.945,-1.])
    q=np.array([np.c_[w*u,y-.041*u*u-.019*u**8,z-.042*np.sign(z-.15)*u*u] for z,y,w in rows])
    q=r.form(q,"roof",.027,fair=.39)
    q[[0,-1],:,1]=.992-.012*u*u
    q[1:-1,[0,-1],1]=1.002
    skin(a,yellow,q)
    skin(a.inside,leather,q-.017*Y,True)
    skin(a,yellow,[edge(q)-Y*.017,edge(q)])
    for s,i in [(1,0),(-1,-1)]:
        edge0=q[:,i]
        foot=edge0.copy()
        foot[:,0]-=.013*s
        foot[:,1]-=.024
        skin(a,yellow,[foot,edge0],s<0)
        # Hem the gutter back into a rubber channel just inside the
        # moving door and over the fixed quarter light.
        strip=foot-.047*s*X
        skin(a,soot,[foot,strip,strip-.034*Y])
        tube(a,yellow,q[:,i],.014,7)
        chip(a,q[:,i],14+s,6,.004,s*X)
    lower=[]
    for sign,strip in [(-1,q[0]),(1,q[-1])]:
        foot=np.c_[u*(.445 if sign<0 else .432),.735-.018*u*u,
                       (-.546+.088*u*u) if sign<0 else (.839-.08*u*u)]
        glass=np.array([foot*(1-t)+strip*t+(Y+sign*Z)*.009*sin(t*pi) for t in (0.,.4,.74,1.)])
        arc_glass(a,yellow,glass if sign<0 else glass[:,::-1],unit(sign*Z+Y*1.08),.018,.034,.019,soot)
        lower.append(foot)
    return lower

def deck(a,sides,sign,window):
    front=sign<0
    levels=([(-1.48,.546),(-1.461,.586),(-1.414,.629),(-1.321,.664),(-1.182,.69),
             (-1.038,.698),(-.778,.709),(-.629,.713),(-.579,.719)] if front else
           [(.884,.728),(.937,.716),(1.116,.705),(1.295,.679),(1.367,.664),
           (1.408,.65),(1.443,.627),(1.469,.573),(1.477,.508)])
    u=np.array([1.,.945,.84,.665,.371,0.,-.371,-.665,-.84,-.945,-1.])
    q=[]
    for z,level in levels:
        dx=.447 if front else .443
        x=dx*u
        crown=level-u*u*(.04 if front else .015)
        if front:crown-=.017*(abs(x)>.246)
        q.append(np.c_[x,crown,z-sign*(.036 if front else .026)*u**2])
    if front:q.append(window)
    else:q.insert(0,window)
    q=r.form(q,"roof",.025,fair=.413,lock=np.isclose(np.array(q)[:,:,2],window[:,2]))
    if front:
        hole=q[2:-1]
        lid0=lid(a,yellow,hole,[0,.7105,-.582],X,62)
        for s in (-1,1):
            inset_hinge(a,lid0,s*.046,-Z*.008,radius=.0018)
        # Three raised folds face the driver. Ink is worn off the edges.
        for i in [3,5,7]:
            ridge=hole[:,i]+Y*.002
            ridge=ridge.copy()
            ridge[0]=ridge[0]*.5+ridge[1]*.5
            ridge[-1]=ridge[-1]*.5+ridge[-2]*.5
            die_stripe(lid0,yellow,ridge,Y,.019,.016)
            chip(lid0,ridge+Y*.016,585+i,7,.003,Y)
        motor(a.inside,[0,.603,-1.02],.851,wire,True)
        block(a.inside,iron,[0,.424,-1.017],[.438,.101,.281],.032)
        skin(a,yellow,q[:3])
        skin(a,yellow,q[-2:])
    else:
        hole=q[1:-2]
        boot=lid(a,yellow,hole,[0,.7185,.887],-X,64,"boot","Boot")
        for s in (-1,1):
            inset_hinge(a,boot,s*.052,Z*.008,radius=.0018)
        skin(a,yellow,q[-3:])
        skin(a,yellow,q[:2])
    outline=edge(hole)
    down=outline-.037*Y
    lower=down.copy()
    lower[:,1]=.537
    lower[:,0]*=.508
    skin(a,base,[outline,down,lower])
    well(a.inside,lower,-.053*Y,.357,carpet,.038)
    if not front:
        # A tiny jumper lead box and folded breakdown triangle.
        block(a.inside,ink,[.065,.402,1.138],[.263,.08,.173],.023)
        block(a.inside,wire,[.065,.451,1.138],[.267,.022,.178],.009)
        for t in (0.,.131):
            a.inside.box(chrome,[t,.467,1.138],[.016,.011,.179])
    for s,i in [(1,0),(-1,-1)]:
        side=sides[s][0 if front else 1]
        data=side[-1]
        pts=q[:,i]
        far=np.array([s*.543,.527,-1.397]) if front else np.array([s*.539,.526,1.435])
        line=np.vstack([far,data]) if front else np.vstack([data,far])
        z=pts[:,2]
        rail=np.stack([np.interp(z,line[:,2],p) for p in line.T],-1)
        rail[:,2]=z
        mid=.685*rail+.315*pts
        mid[:,1]+=.019
        mid[:,2]=z
        rolled=np.stack([rail,mid,pts],axis=1)
        mask=np.zeros(rolled.shape[:2],dtype=bool)
        mask[:,[0,-1]]=True
        t=r.form(rolled,"roof",.032,lock=mask)
        skin(a,yellow,t,s<0)
        # An upturned wing over the quarter, folded all the way to the A post.
        border=np.array([np.interp(data[:,2],rail[:,2],p) for p in rail.T]).T
        border[:,2]=data[:,2]
        crease=data.copy()
        crease[:,0]-=s*.006
        crease[:,1]-=.004
        skin(a,yellow,[crease,border],s<0)
        skin(a,yellow,[data,crease],s<0)
        tube(a,yellow,t[:,1],.012,5)
        chip(a,t[:,1]+Y*.011,27+s+sign*9,8,.004,Y)
    return q[0] if front else q[-1]


def endcap(a,sign,lip,sides):
    front=sign<0
    levels=([(.186,1.429,.543),(.247,1.446,.556),(.313,1.423,.582),
       (.376,1.418,.596),(.487,1.419,.597),(.511,1.431,.59),
       (.537,1.451,.581)] if front else
       [(.196,1.373,.531),(.277,1.427,.571),(.316,1.445,.59),
        (.398,1.463,.597),(.478,1.458,.59),(.5,1.468,.576)])
    # Leave a short straight return before the flank on each corner.
    levels=[(y,z,w,max(.008,z-1.395)) for y,z,w in levels]
    face=rolled_end(a,r,yellow,sign,levels,.019,9,.5)
    skin(a,yellow,[face[-1,4:-4],lip if front else lip[::-1]])
    for s in (-1,1):
        rail=sides[s][0 if front else 1][:,0 if front else -1]
        end=face[:,0 if s==sign else -1]
        join_returns(a,yellow,rail,end,s!=sign)
        triangle=face[-1,:5] if s==sign else face[-1,::-1][:5]
        path=np.array([rail[-1],triangle[1]+.036*Y,triangle[2]+.035*Y,triangle[3]+.016*Y,
                       lip[0] if s>0 else lip[-1]])
        norm=unit(s*X+sign*Z+Y)
        skin(a,yellow,[triangle,path],s==sign)
        inside=path.copy()
        inside[:,2]-=sign*.089
        inside[:,0]*=.918
        inside[:,1]-=.008
        skin(a,yellow,[path,inside],s==sign)
        web=np.array([path[0],end[-1],path[1]])
        fan(a,yellow,web,web.mean(axis=0),norm)
    q=rolled_end(a,r,chrome,sign,[(.182,1.484,.574,.181),(.217,1.495,.601,.195),
        (.277,1.522,.617,.219),(.303,1.528,.614,.216),(.325,1.478,.599,.193)],.017,10,.205)
    chip(a,q[2],349+sign,16,.004,sign*Z)
    # Turn the front return up short of the tyre during a banked turn.
    lip_depth=.085 if front else .114
    skin(a,chrome,[q[0],q[0]*[.962,1,1]-lip_depth*sign*Z],sign<0)
    skin(a,yellow,[face[-1],face[-1]+.045*Y-.046*sign*Z],sign>0)
    for s in (-1,1):
        block(a,chrome,[s*(.22 if front else .253),.269,sign*1.494],[.065,.174,.095],.024)
        if not front:
            p=np.array([s*.372,.413,1.438])
            block(a,chrome,p,[.349,.158,.068],.022)
            badge(a,base,p+Z*.035,X,Y,.309,.126,.024,.01)
            for x in (-.094,0.,.094):
                badge(a,ruby,p+Z*.046+X*x,X,Y,.094,.1,.014,.006)
                badge(a,scarlet,p+Z*.053+X*x,X,Y,.073,.073,.011,.007)
        else:
            badge(a,amber,[s*.423,.217,-1.481],-X,Y,.116,.044,.014,.007)
    if not front:
        block(a,gun,[0,.256,1.512],[.307,.109,.033],.014)
        decal(a,label("CAB 24",0x302117,0xF9DDA4),[0,.256,1.53],X*.286,Y*.089)
        return
    block(a,iron,[0,.395,-1.375],[1.128,.186,.115],.031)
    trim=Assembly("City grille")
    centre=np.array([0,.43,0])
    bands=np.array([ring(centre+Z*z,-X,Y,w,h,d,3) for w,h,z,d in [
        (1.129,.234,.069,.043),(1.127,.228,.011,.04),
        (1.112,.222,.002,.039),(1.081,.19,.0,.035),(1.078,.185,.021,.033)]])
    skin(trim,chrome,bands)
    fan(trim,base,bands[-1],centre+Z*.021,-Z)
    for y in (.378,.427,.476):
        tube(trim,gunlight,[[x,y,.0] for x in [-.262,-.14,0,.14,.262]],.009,5)
    for x in (-.246,-.135,0.,.135,.246):trim.box(chrome,[x,.429,.003],[.012,.186,.012])
    a.join(bend(trim,Z,lambda p:-1.491+.066*np.tanh(abs(p[:,0])*4.)-.03*(p[:,0]/.58)**4))
    for s in (-1,1):
        for x in (.312,.462):
            lamp_flute(a,[s*x,.426,-1.459],-Z,.074,False,12)
            turn(a,brass,[s*x,.426,-1.459],[(.007,.071),(.01,.064),(.006,.061)],-Z,12)
        badge(a,amber,[s*.578,.441,-1.405],-Z*s,Y,.056,.066,.016,.009)


def roof_light(a):
    sign=Assembly("For hire")
    block(sign,gun,[0,-.009,0.],[.486,.064,.183],.02)
    block(sign,chrome,[0,.023,0.],[.462,.027,.175],.011)
    cap(sign,yellow,[(.033,0,.201,.081,.033),(.09,0,.191,.076,.031),
               (.136,0,.174,.062,.025),(.162,0,.143,.05,.024)],n=3)
    taxi=label("TAXI",0x131016,0xFFBF00,256,False,0.,.119,.041)
    for s in (-1,1):
        decal(sign,taxi,[0,.089,s*.082],s*X*.322,(Y*.994-s*.155*Z)*.093)
    a.join(sign,[0.,1.069,.134],rot_y(.136)@rot_z(.019))

def cabbie(model):
    a=die(model)
    subframe(a,model)
    a.box(base,[0,.187,.041],[.49,.091,2.74])
    # Sills meet the pressed floor between the wells. The two shorter
    # aprons cradle the valances and close the ends under the luggage bay.
    chassis.pan(a,[(-1.435,.488,.182,.193),(-1.357,.559,.171,.188),(-1.234,.568,.17,.182)])
    chassis.pan(a,[(-.636,.578,.166,.183),(-.429,.543,.164,.169),
                  (.345,.555,.164,.169),(.464,.587,.166,.183)])
    chassis.pan(a,[(1.057,.592,.17,.181),(1.313,.562,.171,.19),
                   (1.39,.499,.182,.204),(1.429,.366,.194,.216)])
    chassis.touring(a,model.d,.1415,.249,.353,model.exhaust[0])
    # The short radiator apron sits ahead of the sump. Offset the fuel
    # tank to leave a clear path for the exhaust on the other side.
    chassis.shield(a,.125,-1.364,-1.052,.236,vents=2)
    chassis.tank(a,[-.054,.1415,1.142],.374,.409,.045)
    chassis.flutes(a,.166,-.086,.86,.325,count=2,step=.088)
    a.box(carpet,[0,.226,-.053],[.935,.07,.796])
    a.box(leather,[0,.438,-.411],[.931,.407,.056])
    sides={}
    for s in (-1,1):
        sides[s]=side(a,model,s)
        seat(a,[s*.198,.353,.108],.369,.459,.311,leather,saddle,False)
        block(a,saddle,[s*.194,.767,.194],[.199,.178,.116],.049)
        block(a,carpet,[s*.22,.372,.295],[.351,.221,.106])
    gauges(a,model,.816,.169,.009)
    pedals(a,model,.261,-.299,.9)
    # A compact bench with a narrow plinth between the wells. The
    # shoulders span the rounded upper ends of the wheel housings.
    block(a,leather,[0,.485,.552],[.413,.217,.113],.035)
    block(a,leather,[0,.617,.552],[.726,.089,.114],.033)
    a.box(felt,[0,.67,.639],[.827,.059,.342])
    for sign,window in zip([-1,1],roof_and_glass(a)):
        endcap(a,sign,deck(a,sides,sign,window),sides)
    roof_light(a)
    return a
