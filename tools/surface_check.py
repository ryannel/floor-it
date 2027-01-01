"""Audit the assembled, closed mechanisms in the exact frame of the Tripo probes."""
from bench import TAGS,LENGTH,HOME,gauge
from inspect_toys import rigged,geom
from rival_garage import MODELS
from thrum_pipeline.asset.fabrication.gauge import Gauge,silhouette_scores
from thrum_pipeline.asset.fabrication.profile import relief_scores
import argparse
import json
import numpy as np


def audit(i):
    k=i-6 if i>=6 else i
    full,_=rigged(k,detailed=True,model=MODELS[k] if i>=6 else None)
    v,f,_=geom(full)
    model=Gauge(v,f)
    ref=gauge(i)
    step=.01
    z=np.arange(321)*step-1.6
    y=np.arange(261)*step+.0005
    x=np.arange(125)*step
    b=model.face(1,z,x[:,None])
    c=model.face(1,z,-x[:,None])
    casts=dict(
        side=model.symmetrical_width(y[:,None],z),
        roof=np.where(np.isnan(b),c,np.where(np.isnan(c),b,.5*(b+c))),
        nose=model.face(2,x,y[:,None],positive=False),
        tail=model.face(2,x,y[:,None]),
    )
    views={}
    for view,cast in casts.items():
        raw=ref.tables[view][::2,::2]
        detail=relief_scores(raw,cast,pitch=step,band=.02*LENGTH[i],span=4)
        silhouette=silhouette_scores(raw,cast)
        views[view]={**detail,**silhouette}
    def total(key):return sum(r[key] for r in views.values())
    agree=total("within")/total("area")
    extent=total("shared")/total("area")
    tilt=sum(r["tilt"]*r["samples"] for r in views.values())/total("samples")
    print(f"{TAGS[i]:11} {extent*100:5.1f} {agree*100:5.1f} {tilt:4.1f}  "+" ".join(f"{r['coverage']*100:4.1f}" for r in views.values()),flush=True)
    return dict(name=TAGS[i],reference=ref.meta["source_sha256"],size=LENGTH[i],views=views,coverage=agree,silhouette=extent,tilt=tilt)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("keys",nargs="*")
    ap.add_argument("--out")
    options=ap.parse_args()
    print("Toy           IoU   Fit Tilt  Side Roof Nose Tail")
    rows=[audit(TAGS.index(k)) for k in options.keys or TAGS]
    if options.out or not options.keys:
        (HOME/(options.out or "evidence/surface-check.json")).write_text(json.dumps(rows,indent=2)+"\n")
