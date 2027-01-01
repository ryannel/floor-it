"""Audit Static's complete suspension by opening it up and cycling each corner."""

import json
import sys
import numpy as np
from collections import Counter
from bench import HOME
from inspect_toys import geom, rot_x, rot_y
from rival_garage import MODELS, steering
from check_openings import Surface
from thrum_pipeline.asset.fabrication.crossings import crossings
import rival_links as links


def scan(n,verbose=False):
    m=MODELS[7]
    d=m.d
    fixed=m.casting().sample()
    fixed.join(steering(m.driver[-1]),m.driver[:3],rot_x(-.55))
    shell=Surface(geom(fixed))
    tyre,coil,hub,lower=m.rolling_gear()
    pieces={k:geom(p) for k,p in {"coil":coil,"hub":hub,"arm":lower,
                                      **links.parts(d)}.items()}
    collisions=Counter()
    points={}
    tests,allowed=0,0
    lengths=[]
    errors=[]
    for j in range(4):
        cfg=links.layout(d,j)
        segment=[]
        for t in np.linspace(-d.drop,d.up,n):
            delta=cfg.offset(d.radius(j)+t,0.,0.,d.r)
            poses=links.mechanism(d,j,delta)
            pos=cfg.eye(delta)
            top=np.array(cfg.tower)
            length=np.linalg.norm(top-pos)
            segment.append(length)
            rigid=cfg.rest_length*links.SLEEVE
            # Rod enters barrel, without touching or passing the closed end.
            assert rigid+.02<length<2.*rigid-.012, (j, t, length,rigid)
            assert abs(np.linalg.norm(cfg.pickup(delta)-cfg.anchor())-cfg.span)<1e-8
            for key,upper in [("arm",False),("upper",True)]:
                p,q=poses[key]
                errors.append(np.linalg.norm(p+q[0]*cfg.span-cfg.pickup(delta,upper)))
            tip=poses['coil'][0]+poses['coil'][1][1]
            errors.append(np.linalg.norm(tip-top))
            mech={key:Surface(pieces[key],pieces[key][0]@q+p) for key,(p,q) in poses.items()}

            def contact(key,other):
                nonlocal tests,allowed
                tests+=1
                piece=mech[key]
                wall=shell if other=="body" else mech[other]
                pairs=piece.tree.overlap(wall.tree)
                if not pairs:return
                a,b=np.array(pairs).T
                which,xyz=crossings(piece.v[piece.f[a]],wall.v[wall.f[b]])
                if other=="body" and key in ("arm","upper"):
                    on_pin=np.linalg.norm((xyz-cfg.anchor(key=="upper"))[:,:2],axis=1)<.037
                elif other=="body" and key in ("sleeve","coil"):
                    # End cap, tower mounting pin and the captive first turn.
                    on_pin=((np.linalg.norm(xyz-top,axis=1)<.108)&
                           (((xyz-top)@(top-pos))/length>-.041))
                elif other=="arm" and key in ("rod","coil"):
                    on_pin=((np.linalg.norm(xyz-pos,axis=1)<.108)&
                           (((xyz-pos)@(top-pos))/length<.041))
                else:
                    on_pin=np.zeros(len(which),bool)
                allowed+=np.count_nonzero(on_pin)
                for idx,v in zip(which[~on_pin],xyz[~on_pin]):
                    group=f"{j} {key} {other} {wall.keys[b[idx]]}"
                    collisions[group]+=1
                    points.setdefault(group,[]).append([*v,t])
                for i in np.flatnonzero(np.bincount(which,minlength=len(a))==0):
                    group=f"{j} {key} {other} ?{wall.keys[b[i]]}"
                    collisions[group]+=1
                    points.setdefault(group,[]).append([*piece.v[piece.f[a[i]]].mean(0),t])

            for key in mech:contact(key,"body")
            for key in ("sleeve","coil","rod"):
                for other in ("arm","hub","upper"): contact(key,other)
            contact("upper","arm")
            contact("coil","sleeve")
            contact("coil","rod")
        lengths.append([max(segment),float(cfg.rest_length),min(segment)])
        assert np.all(np.diff(segment)<0)
    if verbose:
        for key in sorted(points):
            values=np.array(points[key])
            print(key,len(values),*(np.rint(fn(values,axis=0)*1e3).astype(int).tolist() for fn in (np.min,np.max)))
    return dict(poses=n*4,pairs=tests,contacts_at_eye_or_pin=int(allowed),collisions=dict(collisions),
                max_endpoint_error=float(max(errors)),lengths=lengths)


if __name__=="__main__":
    quick="--quick" in sys.argv
    report=scan(5 if quick else 65,True)
    print(report["pairs"],"checks",len(report["collisions"]),"groups, link error",report["max_endpoint_error"])
    print("Shock lengths, extended / nominal / compressed",np.round(report["lengths"],4))
    if not quick:
        assert not report["collisions"] and report["max_endpoint_error"]<1.e-6
        (HOME/"evidence/rc-linkage.json").write_text(json.dumps(report,indent=2)+"\n")
