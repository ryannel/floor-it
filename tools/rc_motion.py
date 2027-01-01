"""On the rolling road with Static. Two calibrated strokes, then recorded Thrum travel."""
from foundry import *
import bpy, json
from mathutils import Vector
from math import sin, cos, pi


def pose(rows,d):
    clips=[]
    for f in range(120):
        # The press lifts the chassis, releases it to the bump stops, then
        # returns to nominal height. Every tyre stays down during the test.
        step=f%60
        if step<=18: size=-d.drop*.5*(1.-cos(pi*step/18))
        elif step<=39:size=-d.drop+(d.drop+d.up)*.5*(1.-cos(pi*(step-18)/21))
        else:size=d.up*.5*(1.+cos(pi*(step-39)/20))
        row=rows[0].copy()
        row["ride"]=-size
        row["rack"]=(-.39 if f<60 else .32)*(1.-cos(pi*step/29.5))
        for suffix in ("FL","FR","RL","RR"):
            row["travel_"+suffix]=size
        row["frame"]=1+f
        clips.append(row)
    for row in rows:
        clips.append(dict(row,frame=row["frame"]+120))
    return clips


def camera_at(n):
    if n<=60:
        # Front near side. Make it easy to compare wheel arch height.
        t=.5-.5*cos(pi*(n-1)/59)
        return (.761-.403*t,.258-.068*t,9.07-.441*t,[.0,.951,-.084])
    if n<=120:
        # Rear shock tower. Keep both trunnions in the depth of field.
        t=.5-.5*cos(pi*(n-61)/59)
        return (2.647+.18*t,.199+.056*t,6.63+.352*t,[-.082,.783,.722])
    t=.5-.5*cos(pi*(n-121)/96)
    return (.814+1.753*t,.245+.092*sin(pi*t),8.631+.864*sin(pi*t),[.0,.891,0.])


def validate(sc,root,rows,d):
    rig=bpy.data.objects
    body=rig["Static • Sprung chassis"]
    peaks=[]
    arcs=[]
    for index,row in enumerate(rows):
        sc.frame_set(index+1)
        bpy.context.view_layer.update()
        inv=body.matrix_world.inverted()
        for i,tag in enumerate(["FL","FR","RL","RR"]):
            def world(key): return rig["Static / "+tag+" • "+key].matrix_world
            def local(key): return inv@world(key)
            def near(p,q):peaks.append(float((p-q).length))
            def point(key):
                return Vector([row[tag+"_"+key+"_x"],-row[tag+"_"+key+"_z"],row[tag+"_"+key+"_y"]])
            def measured(a,b):
                near(local(a).translation,local(b).translation)
            measured("Upper pin","Upper wishbone")
            measured("Lower pin","Lower wishbone")
            measured("Spring eye","Spring")
            measured("Rod","Spring")
            measured("Tower pin","Barrel")
            near(local("Spring")@Vector((0.,0.,1.)),local("Tower pin").translation)
            if index<120:
                centre=root.matrix_world.inverted()@world("Hub").translation
                peaks.append(abs(centre.z-d.radius(i)))
                continue
            for obj,data in [("Lower pin","lower"),("Upper pin","upper"),("Hub","hub"),
                           ("Tower pin","tower"),("Spring eye","eye")]:
                near(local(obj).translation,point(data))
            for obj in ["Upper wishbone","Lower wishbone"]:
                axis=local(obj).to_3x3()@Vector((1.,0.,0.))
                angle=row[tag+"_arc"]
                sign=1 if i%2 else -1
                near(axis,sign*Vector((cos(angle),0.,sin(angle))))
            for obj in ["Rod","Barrel"]:
                axis=local(obj).to_3x3()@Vector((0.,0.,1.))
                near(axis,(point("tower")-point("eye")).normalized()*row[tag+"_sleeve"])
            arcs.append(angle)
    obj=dict(max_error=max(peaks),arm_angles=[min(arcs),max(arcs)],checks=len(peaks),press=120,rolling=len(rows)-120)
    print("Shock travel:",obj,flush=True)
    assert obj["max_error"]<.00005
    (HOME/"evidence/rc-drivers.json").write_text(json.dumps(obj,indent=2)+"\n")
    sc.frame_set(1)
