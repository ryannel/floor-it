"""Sunset. A holiday wagon with a liftgate, veneer, battered trunk and bedroll."""
from rival_saloon import *

suit=sw("Oxblood belt",0x612610,.486)
strap=sw("Rack leather",0x6E311B,.527)
claret=stock("Rolled blanket","trunk",0,.66,.008,colour=0x9E281F)
binding=sw("Scarlet cord",0xBA3628,.47)


def face(a,fore,glass):
    # The headlight recess and both wing seams are cut on curved stations,
    # measured at the crown rather than a single height from the windscreen.
    u=np.array([1.,.945,.851,.63,.36,0.,-.36,-.63,-.851,-.945,-1.])
    q=[]
    for y,z in [(.666,-1.547),(.721,-1.522),(.759,-1.476),(.777,-1.428),
                (.791,-1.353),(.801,-1.272),(.818,-1.13),(.829,-.989),
                (.835,-.806),(.84,-.718)]:
        q.append(np.c_[u*.466,y-.033*u*u,z+.05*u*u])
    q=r.form(q,"roof",.035,fair=.5)
    q=np.concatenate((q,glass[None]),axis=0)
    skin(a,denim,q[:3])
    skin(a,denim,q[-2:])
    hole=q[2:-1]
    near=lid(a,denim,hole,[0,.832,-.721],X,62)
    for s in (-1,1):
        inset_hinge(a,near,s*.061,-Z*.01,Z*.008,radius=.0018,half=.005)
    for i in [3,5,-4]:
        # Keep each ridge on the moving bonnet, short of the rolled edges.
        ridge=hole[:,i]+.003*Y
        for j,k in [(0,1),(-1,-2)]:
            ridge[j]+=.016*unit(ridge[k]-ridge[j])
        die_stripe(near,chrome if i==5 else denim,ridge,Y,.006 if i==5 else .015,.007)
    lip=edge(hole)
    lower=lip.copy()
    lower[:,1]=.661
    pit=lower.copy()
    pit[:,0]*=.529
    # Return all four sides towards the floor of the engine bay.
    pit[:,2]=-.987+(lower[:,2]+.987)*.79
    bot=pit.copy()
    bot[:,1]=.373
    skin(a,base,[lip,lower,pit,bot])
    fan(a.inside,iron,bot,bot.mean(0),Y)
    motor(a.inside,[0,.726,-1.072],.926,tool_red,True)
    block(a.inside,gun,[0,.504,-1.055],[.533,.09,.241],.025)
    # The grille has four lens recesses and a rounded nickel surround.
    front=rolled_end(a,r,denim,-1,[(.24,1.435,.592,.052),(.287,1.484,.608,.087),
        (.417,1.5,.634,.108),(.507,1.471,.636,.079),(.625,1.48,.639,.086),
        (.659,1.502,.632,.103)],.018,n=9,roundness=.377)
    skin(a,denim,[front[-1,4:-4],q[0]])
    for s,ix in [(1,0),(-1,-1)]:
        wing=q[:,ix]
        outside=fore[s][-1]
        # Roll down and in at the leading corner of the mudguard.
        path=np.array([[s*.514,.648,-1.495],[s*.574,.682,-1.449],*outside])
        z=wing[:,2]
        rail=np.stack([np.interp(z,path[:,2],p) for p in path.T],-1)
        mid=.49*rail+.51*wing+Y*.018
        shoulder=np.stack([rail,mid,wing],1)
        locks=np.zeros(shoulder.shape[:2],dtype=bool)
        locks[:,[0,-1]]=True
        upper=r.form(shoulder,"roof",.026,lock=locks)
        skin(a,denim,upper,s<0)
        end0=front[-1,:5] if s<0 else front[-1,::-1][:5]
        end1=np.array([path[2],path[1],*upper[0]])
        skin(a,denim,[end0,end1],s<0)
        # Fill the crease between the wood and the rounded lamp panel.
        tip=fore[s][:,0]
        blend=tip.copy()
        blend[:,0]-=.032*s
        blend[:,2]-=.041
        skin(a,denim,[tip,blend],s<0)
        outer=front[:,0 if s<0 else -1]
        bridge=np.stack([np.interp(np.linspace(.292,.659,len(tip)),outer[:,1],p) for p in outer.T],-1)
        bridge[-1]=outer[-1]
        skin(a,denim,[blend,bridge],s<0)
        tube(a,denim,upper[1:-1,1],.008,4)
        chip(a,upper[:,1],961+s,11,.005,Y)
    # Bend the bars and bezels together around the panel.
    mask=Assembly("Four eyes")
    # Stamp the surround and dark backing as one piece with separate bars.
    centre=-X
    rails=np.array([ring((0,.533,z),centre,Y,w,h,d,3) for w,h,z,d in [
        (1.239,.293,.074,.053),(1.235,.291,.009,.052),
        (1.216,.282,-.003,.049),(1.17,.239,-.002,.04),
        (1.157,.227,.018,.036)]])
    skin(mask,chrome,rails)
    fan(mask,seals,rails[-1],[0,.533,.023],-Z)
    for y in (.461,.509,.557,.605):
        line=np.c_[[-.306,-.179,0.,.179,.306],np.full(5,y),np.full(5,-.001)]
        die_stripe(mask,gunlight,line,-Z,.008,.009)
    for x in (-.211,-.108,0.,.108,.211):
        mask.box(gunlight,[x,.535,.004],[.011,.209,.012])
    a.join(bend(mask,Z,lambda p:-1.566+.13*p[:,0]**2))
    for s in (-1,1):
        for x in (.321,.488):
            p=np.array([s*x,.532,-1.573+.134*x*x])
            lamp_flute(a,p,unit(-Z+s*.11*X),.078,True,10)
            turn(a,brass,p,[(.008,.072),(.009,.065),(.006,.061)],-Z,12)
    chip(a,front[-1],943,21,.004,-Z)

def bumpers(a):
    for sign in (-1,1):
        q=rolled_end(a,r,chrome,sign,[(.28,1.517,.613,.137),(.296,1.55,.634,.175),
            (.326,1.575,.658,.195),(.376,1.584,.674,.204),(.412,1.556,.672,.176),
            (.428,1.507,.636,.127)],.022,n=9,roundness=.21)
        chip(a,q[3],221+sign,28,.005,sign*Z)
        for s in (-1,1):
            block(a,chrome,[s*(.278 if sign<0 else .307),.354,sign*1.557],
                 [.064,.186,.101],.03,rot_y(s*sign*.135))
            if sign<0:
                badge(a,amber,[s*.458,.337,-1.563],unit(-X-s*.105*Z),Y,.12,.044,.014,.006)

def tailgate(a,rear):
    flap=a.leaf("hatch","Liftgate",(0,1.139,1.236),-X,1.62)
    # The full window goes with the folded panel below it.
    u=np.array([-1.,-.946,-.827,-.614,-.351,0.,.351,.614,.827,.946,1.])
    lower=[]
    for y,z,w in [(.454,1.495,.459),(.476,1.504,.477),(.55,1.502,.482),
                (.681,1.492,.49),(.738,1.491,.489),(.78,1.474,.488),(.822,1.441,.491)]:
        lower.append(np.c_[u*w,y-.004*u*u,z-.017*u*u])
    q=r.end(lower,1,.022)
    skin(flap,denim,q)
    jamb(flap,denim,q,Z,.021)
    cap0=np.c_[u*.43,1.108-.009*u*u,1.277-.021*u*u]
    sheet=np.array([q[-1]*(1.-t)+cap0*t+Z*.009*sin(t*pi) for t in (0.,.276,.646,1.)])
    arc_glass(flap,warm,sheet,unit(Z+Y*.582),.02,.041,.017,seals)
    trunk=Assembly("Boot board")
    badge(trunk,trim,[0,.581,0],X,Y,.931,.249,.031,.011)
    badge(trunk,bark,[0,.581,.011],X,Y,.871,.202,.019,.009)
    flap.join(bend(trunk,Z,lambda p:1.505-.066*p[:,0]**2))
    block(flap,gun,[0,.684,1.525],[.172,.043,.039])
    block(flap,chrome,[0,.692,1.548],[.136,.032,.029])
    # Cargo deck and a folded picnic rug.
    a.box(carpet,[0,.447,1.068],[.571,.093,.691])
    block(a.inside,weave,[.064,.552,1.237],[.433,.118,.181],.038)
    block(a.inside,linen,[.064,.62,1.237],[.436,.024,.188])
    a.box(denim,[0,.395,1.434],[1.13,.089,.133])
    for s in (-1,1):
        # The vertical tail lamps are separately cast into the end of each rear wing.
        block(a,denim,[s*.571,.587,1.383],[.139,.386,.168],.048)
        p=np.array([s*.566,.58,1.467])
        badge(a,chrome,p,X,Y,.135,.302,.027,.014)
        badge(a,ruby,p+Z*.015,X,Y,.106,.262,.015,.013)
        for y in [.495,.575,.66]:
            badge(a,scarlet,[s*.566,y,1.494],X,Y,.096,.073,.014,.009)
        k=rear[s]
        end=k[:,-1]
        near=[[s*.581,.374,1.46],[s*.633,.595,1.459],[s*.607,.758,1.454]]
        inn=np.array([np.interp(end[:,1],np.asarray(near)[:,1],p) for p in np.array(near).T]).T
        inn[-1]=[s*.546,.795,1.442]
        skin(a,denim,[end,inn],s>0)
        skin(a,denim,[[k[-1,-3],[s*.608,.81,1.376],end[-1]],
                [[s*.511,.814,1.352],[s*.532,.813,1.403],inn[-1]]],s<0)
        # Roll the pillar down over each corner of the tailgate.
        top=np.array([[s*.607,.758,1.454],[s*.576,.741,1.468],[s*.51,.738,1.483]])
        toe=top.copy()
        toe[:,1]=.819
        toe[:,2]-=.05
        toe[:,0]*=.983
        skin(a,denim,[top,toe],s>0)
        pillar=np.array([[[s*.6,.806,1.351],[s*.519,.822,1.431]],
                [[s*.48,1.107,1.127],[s*.451,1.115,1.239]]])
        skin(a,warm,pillar,s>0)
        tube(a,warm,pillar[:,-1],.011,6)
        a.box(base,[s*.424,.578,1.184],[.172,.041,.436])
        a.box(denim,[s*.448,.43,1.416],[.127,.059,.084])
    strip=cap0.copy()
    strip[:,1]=1.086
    strip[:,2]-=.04
    support=strip.copy()
    support[:,1]=1.138
    support[:,2]=1.193
    skin(a,seals,[strip,support])
    for s in (-1,1):
        inset_hinge(a,flap,s*.21,.034*Z-.04*Y,-.02*Z-.044*Y,radius=.004)

def carrier(a):
    # The long face of the case and its stickers are visible from the side.
    # Both the bedroll and the travel case sit on the same curved rails.
    y=1.293
    case=Assembly("Case and inner rails")
    blanket=Assembly("Bedroll and crossbars")
    for z in (-.122,.505,1.04):
        block(blanket if z==1.04 else a,iron,(0,y-.022,z),(.872,.038,.057),.013)
        for s in (-1,1):
            block(a,chrome,[s*.379,y-.062,z],[.063,.17,.049],.021)
            block(a,warm,[s*.379,y-.124,z],[.085,.082,.114],.021)
    block(blanket,iron,(0,y-.022,.801),(.872,.038,.057),.013)
    for s in (-1,1):
        for part,finish,x in [(a,warm,.414),(case,iron,.139)]:
            tube(part,finish,[[s*x,y,z] for z in (-.213,1.14)],.021,8)
    for s in (-1,1):
        block(a,warm,[0,y,1.14 if s>0 else -.213],[.836,.035,.038],.017)
    block(case,valise,[0,y+.159,.319],[.638,.177,.78],.061)
    for dy,h in [(.112,.182),(.25,.133)]:
        rounded(case,valise,[.0,y+dy,.319],[.652,h,.809],min(.077,h*.47),None,2)
    # Dark edge of the opening. The buckles fasten on the large face.
    tube(case,suit,ring((0,y+.212,.319),Z,X,.816,.665,.082,3),.007,5)
    a.join(case)
    for s in (-1,1):
        t=.319+s*.247
        # Pass each buckled belt beneath both inner rails, between the bars.
        tie_down(a,strap,case,t*Z,X,.05,.009)
        for o in (-1,1):
            # A slotted frame follows the slope of the belt. The leather
            # continues underneath the keeper and shows through the centre.
            front=np.array([o*.3499,y+.17,t])
            along=unit(Y+o*.11*X)
            outline(a,brass,front,Z,along,.068,.084,.013,.006,1)
            block(a,brass,front,[.011,.011,.068],.003,rot_z(-o*.11))
            stud(a,gold,front+X*o*.005,o*X,.009,.004,6)
            block(a,suit,[o*.288,y+.245,.319+s*.368],[.079,.091,.086],.03)
            block(a,suit,[o*.286,y+.066,.319+s*.369],[.071,.068,.072],.026)
    tube(a,suit,[[-.079,y+.315,.319],[-.057,y+.355,.319],[.057,y+.355,.319],[.079,y+.315,.319]],.02,6)
    for yy,col,ch in [(.091,0xB72907,"GO"),(.241,0x086788,"SKI")]:
        sticker=label(ch,0xFDF0C1,col,96,True,.024)
        decal(a,sticker,[0,y+.319,.319+1.62*(yy-.17)],X*.149,-Z*.102)
        for s in (-1,1):
            decal(a,sticker,[s*.33,y+yy,.319],-s*Z*.161,Y*.08)
    # Rolled blanket. Stitched spiral on each end and two real loops.
    centre=np.array([0,y+.2,.949])
    turn(blanket,claret,centre,[(-.375,0),(-.372,.139),(-.343,.174),(-.307,.179),
        (.31,.179),(.347,.172),(.373,.15),(.375,0.)],X,20)
    a.join(blanket)
    t=np.linspace(.0,tau*2.04,23)
    radius=.022+.0102*t
    for s in (-1,1):
        tie_down(a,strap,blanket,s*.199*X,-Z,.044,.009)
        tube(a,binding,centre+np.c_[t*0+s*.379,radius*np.cos(t),radius*np.sin(t)],.022,5)


def sunset(m):
    a=die(m)
    fore,rear,glass=cab(a,m)
    face(a,fore,glass)
    bumpers(a)
    carrier(a)
    tailgate(a,rear)
    return a
