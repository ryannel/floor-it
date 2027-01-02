"""Build the Blender linkages from the same pickup points as the runtime."""

import bpy
import numpy as np
from math import pi, atan, sqrt
from foundry import *
from glazing import split


def prop(obj, name, value, min, max, hint):
    obj[name] = float(value)
    obj.id_properties_ui(name).update(min=float(min), max=float(max), description=hint)


def drive(obj, field, index, root, text, **mapping):
    f = obj.driver_add(field, index) if index is not None else obj.driver_add(field)
    d = f.driver
    d.type = "SCRIPTED"
    for key, source in mapping.items():
        var = d.variables.new()
        var.name = key
        var.type = "SINGLE_PROP"
        var.targets[0].id = root
        var.targets[0].data_path = '["' + source + '"]'
    d.expression = text


def empty(st, name, root, at=(0.0, 0.0, 0.0), yaw=0.0):
    node = st.empty(name, at, yaw, 1.0)
    node.parent = root
    node.empty_display_size = 0.142
    node.empty_display_type = "PLAIN_AXES"
    return node


def mount_segment(obj, root, start, end, axis):
    """Aim a part with unit authored length at its other live pickup.
    Use separate parent and target empties to keep the graph acyclic. The
    distance driver measures world length, then removes uniform car scale.
    """
    joint = obj.constraints.new("DAMPED_TRACK")
    joint.name = "Aim at opposite pickup"
    joint.target = end
    joint.track_axis = "TRACK_" + "XYZ"[axis]
    d = obj.driver_add("scale", axis).driver
    d.type = "SCRIPTED"
    gap = d.variables.new()
    gap.name = "gap"
    gap.type = "LOC_DIFF"
    for target, node in zip(gap.targets, (start, end)):
        target.id = node
        target.transform_space = "WORLD_SPACE"
    size = d.variables.new()
    size.name = "unit_scale"
    size.type = "TRANSFORMS"
    size.targets[0].id = root
    size.targets[0].transform_type = "SCALE_X"
    size.targets[0].transform_space = "WORLD_SPACE"
    d.expression = "gap/max(unit_scale,0.000001)"


def jointed(st, root, body, mechanism, k, *, model=None):
    """Put the geometry under the actual pins, including glass and trim."""
    name = TITLES[k] if model is None else model.title
    for part in mechanism.joints():
        key = part.key
        control = "open_" + key
        ratio = getattr(part, "ratio", 0.0)
        if not ratio:
            prop(
                root,
                control,
                0.0,
                0.0,
                1.0,
                "Open " + part.name.lower() + ". Zero is latched.",
            )
        parent = body
        for i, turn in enumerate(part.hinge.turns):
            label = (
                name
                + " • "
                + part.name
                + (" • swing" if i == 0 and len(part.hinge.turns) > 1 else " • hinge")
            )
            pivot = empty(
                st, label, parent, part.hinge.pivot if i == 0 else (0.0, 0.0, 0.0)
            )
            pivot.rotation_mode = "AXIS_ANGLE"
            pivot.rotation_axis_angle = (0.0, *z_up(turn.axis))
            if ratio:
                drive(
                    pivot,
                    "rotation_axis_angle",
                    0,
                    root,
                    f"d*({ratio / (DESIGNS[k] if model is None else model.d).r:.12g})",
                    d="distance",
                )
            else:
                f = f"min(max((u-{turn.start:.6g})/{turn.end - turn.start:.6g},0.0),1.0)"
                if len(part.hinge.turns) > 1:
                    f = f"({f})**2*(3.0-2.0*({f}))"
                drive(
                    pivot,
                    "rotation_axis_angle",
                    0,
                    root,
                    f"({turn.travel:.12g})*({f})",
                    u=control,
                )
            parent = pivot
        geo = part.local()
        glass = split(geo, pane, "Panel glass")
        st.place(geo, name + " • " + part.name, parent=parent)
        if glass.parts:
            if name=="Static":
                glass.parts[purple_glass]=glass.parts.pop(pane)
            st.place(glass, name + " • " + part.name + " • glass", parent=parent)


def parallel_wheels(st, where, root, body, d, j, travel, spring, lower):
    """The arms pivot as rigid objects. No scale animation on links or sliders."""
    import rival_links
    cfg=rival_links.layout(d,j)
    x,y,z=d.hub(j)
    side=int(cfg.side)
    mount=empty(st,where+"Hub",body,(x,y,z),0 if side>0 else pi)
    # Vertical projection of the chord. One bounded angle drives all four
    # pickups. Keep the expressions valid in Blender's simple driver subset.
    up=f"{y-d.r:.8f}"
    height=f"(t+{up}+{x}*a-({z})*(p-sin(p)))"
    rise=f"({height}/cos(p)-({x-side*cfg.span:.7f})*sin(a)-{up}*cos(a))"
    arc=f"(asin(max(-1,min(1,{rise}/{cfg.span:.7f})))-({side})*a)"
    env=dict(a="roll",p="pitch",t=travel)
    drive(mount,"location",0,root,f"{x}+({side*cfg.span:.7f})*(cos({arc})-1)",**env)
    drive(mount,"location",2,root,f"{y}+{cfg.span:.7f}*sin({arc})",**env)
    for k,item in enumerate((lower,rival_links.link(d,True))):
        pivot=empty(st,where+("Upper pin" if k else "Lower pin"),body,cfg.anchor(bool(k)))
        drive(pivot,"rotation_euler",1,root,f"({-side})*{arc}",**env)
        st.place(item,where+("Upper wishbone" if k else "Lower wishbone"),parent=pivot,yaw=0. if side>0 else pi)
        if k==0:
            foot=empty(st,where+"Spring eye",pivot,(side*cfg.span*cfg.attachment,0.,cfg.eye_z))
    top=empty(st,where+"Tower pin",body,cfg.tower)
    helix=st.place(spring,where+"Spring",parent=foot)
    mount_segment(helix,root,foot,top,2)
    for fixed,opposite,sleeve in ((foot,top,False),(top,foot,True)):
        slider=st.place(rival_links.slider(sleeve),where+("Barrel" if sleeve else "Rod"),parent=fixed)
        slider.scale[2]=cfg.rest_length*rival_links.SLEEVE
        align=slider.constraints.new("DAMPED_TRACK")
        align.target=opposite
        align.track_axis="TRACK_NEGATIVE_Z" if sleeve else "TRACK_Z"
    return mount


def rig(st, k, root, casting, *, model=None):
    from cabin import DRIVER, steering

    name = TITLES[k] if model is None else model.title
    d = DESIGNS[k] if model is None else model.d
    prop(root, "rack", 0.0, -1.0, 1.0, "Positive to the left. Inner wheels turn more.")
    prop(root, "distance", 0.0, -1000.0, 1000.0, "Rolling distance in play metres")
    prop(
        root, "ride", 0.0, -0.16, 0.32, "Lift of the sprung body relative to the pivot"
    )
    prop(root, "pitch", 0.0, -0.36, 0.36, "Pitch of body around the transverse axis")
    prop(root, "roll", 0.0, -0.3, 0.3, "Roll of body around the fore-aft axis")
    prop(root, "lamps", 0.0, 0.0, 1.0, "Headlamps and red tail lights")
    prop(root, "brake", 0.0, 0.0, 1.0, "Brake lights")
    pivot = empty(st, name + " • Roll centre", root)
    pivot.rotation_mode = "YXZ"
    drive(pivot, "location", 2, root, f"ride+{d.r}", ride="ride")
    drive(pivot, "rotation_euler", 0, root, "pitch", pitch="pitch")
    drive(pivot, "rotation_euler", 1, root, "-roll", roll="roll")
    body = empty(st, name + " • Sprung chassis", pivot, (0.0, -d.r, 0.0))
    mechanism = casting.mechanism
    jointed(st, root, body, mechanism, k, model=model)
    casting = mechanism.frame()
    glass = split(casting, pane, "Glazing")
    if glass.parts:
        if name=="Static":
            glass.parts[purple_glass]=glass.parts.pop(pane)
        st.place(glass, name + " • Clear glazing", parent=body)
    paint = st.place(casting, name + " • Die casting", parent=body)
    popup_lights = k == 4 and model is None
    if popup_lights:
        from castings import popup, PIVOT, LIFT

        pods = st.place(popup(), name + " • Headlamp lift", parent=body, at=PIVOT)
        drive(pods, "rotation_euler", 0, root, f"lamps*{LIFT}", lamps="lamps")
    live_lights(
        st, k, root, body, [paint, pods] if popup_lights else [paint], model=model
    )
    rim = DRIVER[k] if model is None else model.driver
    steer = empty(st, name + " • Column", body, rim[:3])
    steer.rotation_euler[0] = -0.55
    wheel_obj = st.place(steering(rim[3]), name + " • Steering wheel", parent=steer)
    drive(wheel_obj, "rotation_euler", 1, root, "rack*1.83", rack="rack")
    if model is None:
        tyre, spring, upright, wishbone = wheel(k), suspension(k), hub(k), arm(k)
    else:
        tyre, spring, upright, wishbone = model.rolling_gear()
    for j in range(4):
        side = 1 if j % 2 else -1
        suffix = ["FL", "FR", "RL", "RR"][j]
        where = name + " / " + suffix + " • "
        ref = d.hub(j)
        travel = "travel_" + suffix
        prop(
            root,
            travel,
            0.0,
            -d.drop,
            d.up,
            "Vertical travel relative to the body at this hub",
        )
        if model is not None and model.parallel:
            mount=parallel_wheels(st,where,root,body,d,j,travel,spring,wishbone)
        else:
            mount = empty(st, where + "Hub", root, ref, 0 if side > 0 else pi)
            # Tilt both knuckles with axle articulation, before Ackermann and spin.
            # Blender's +Y is the car's -Z. Apply the left-hand mirror first.
            mount.rotation_mode = "ZXY"
            axle = suffix[0]
            drive(
                mount,
                "rotation_euler",
                1,
                root,
                f"-max(-0.49, min(0.49, roll+{d.camber}*(atan(roll+(rhs-lhs)/{2 * d.x})-roll)))",
                roll="roll",
                lhs=f"travel_{axle}L",
                rhs=f"travel_{axle}R",
            )
            t = f"ride+roll*{ref[0]:.6f}-pitch*{ref[2]:.6f}+t"
            drive(
                mount,
                "location",
                2,
                root,
                f"{ref[1]:.6f}+" + t,
                ride="ride",
                roll="roll",
                pitch="pitch",
                t=travel,
            )
        st.place(upright, where + "Upright", parent=mount)
        tandem = model is not None and model.tandem and j>=2
        if tandem:
            key="rocker_"+suffix[1]
            prop(root,key,0.,-.232,.232,"Leading end up in radians")
            beam=empty(st,where+"Equaliser",mount)
            drive(beam,"rotation_euler",0,root,f"{side}*tilt",tilt=key)
            st.place(model.rocker(),where+"Beam bearing",parent=beam)
            opposite=empty(st,where+"Trailing end",beam,(0,0,.319*side))
            roller=st.place(tyre,where+"Tandem tyre",parent=opposite)
            roller.scale=d.tyre_scale(j)
            drive(roller,"rotation_euler",0,root,f"({-side})*(s/{ref[1]:.6f}+tilt)",s="distance",tilt=key)
            spin=empty(st,where+"Knuckle",beam,(0,0,-.319*side))
        else:
            spin = empty(st, where + "Knuckle", mount)
        if model is not None and model.skate:
            drive(spin,"rotation_euler",2,root,f"rack*{d.lock*(1 if j<2 else -1)}",rack="rack")
        elif j < 2:
            drive(
                spin,
                "rotation_euler",
                2,
                root,
                f"atan2(tan(rack*{d.lock:.5f}), 1+({side * d.x / (d.b - d.f):.6f})*tan(rack*{d.lock:.5f}))",
                rack="rack",
            )
        tire = st.place(tyre, where + "Tyre", parent=spin)
        tire.scale = d.tyre_scale(j)
        if model is not None and k==8 and j>=2:
            st.place(model.whitewall(),where+"White sidewall",parent=tire)
        drive(
            tire,
            "rotation_euler",
            0,
            root,
            f"({-side})*(s/{ref[1]:.6f}+tilt)" if tandem else f"(-{side}.0)*s/{ref[1]:.6f}".replace("--", ""),
            s="distance",**({"tilt":key} if tandem else {}),
        )
        if model is not None and model.parallel:
            continue
        foot = empty(st, where + "Spring seat", mount, (-d.pin, 0.0, 0.0))
        top = empty(st, where + "Turret", body, (side * (d.x - d.pin), d.top, ref[2]))
        coil = st.place(spring, where + "Coilover", parent=foot)
        mount_segment(coil, root, foot, top, 2)
        inner = 0.083 if k in (2, 3, 5) else 0.123
        start = empty(st, where + "Inboard pivot", body, (side * inner, ref[1], ref[2]))
        end = empty(st, where + "Ball joint", mount, (-d.pin + 0.017, 0.0, 0.0))
        lower = st.place(
            wishbone, where + "Lower link", parent=start, yaw=0.0 if side > 0 else pi
        )
        mount_segment(lower, root, start, end, 0)
    return body


def live_lights(st, k, root, body, objects, *, model=None):
    name = TITLES[k] if model is None else model.title
    # Use the same two independent inputs as Springs.rear_lamp. Both the
    # lens and the light it casts must stay on when the brake is released.
    def signal(key):
        if key == "lamps":
            return "running"
        return "(.26*running+(1-.26*running)*stop)"

    # Emission belongs to this copy of the casting. Switching one driver's
    # car should never light up another car sharing the same base finish.
    for obj in objects:
        for slot in obj.material_slots:
            original = slot.material
            if original.name.startswith("Lamp cover"):
                control, rate = "lamps", 6.9
            elif original.name.startswith("Rubies"):
                control, rate = "brake", 4.2
            else:
                continue
            local = original.copy()
            local.name = name + " • " + control
            slot.material = local
            bs = local.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Emission Color"].default_value = (
                (1.0, 0.823, 0.543, 1.0)
                if control == "lamps"
                else (1.0, 0.034, 0.006, 1.0)
            )
            drive(
                bs.inputs["Emission Strength"],
                "default_value",
                None,
                root,
                f".025+{signal(control)}*{rate}",
                running="lamps", stop="brake",
            )
    for i in [-1, 1]:
        for spec, key, color, energy in [
            (
                HEAD[k] if model is None else model.head,
                "lamps",
                (1.0, 0.781, 0.51),
                51.0,
            ),
            (
                STOP[k] if model is None else model.stop,
                "brake",
                (1.0, 0.026, 0.006),
                7.2,
            ),
        ]:
            x, y, z = spec
            if x == 0.0 and i == 1:
                continue
            light = bpy.data.lights.new(
                name + " • " + key, "SPOT" if key == "lamps" else "POINT"
            )
            light.color = color
            light.shadow_soft_size = 0.083
            if key == "lamps":
                light.spot_size = 1.09
                light.spot_blend = 0.7
            drive(light, "energy", None, root, f"{signal(key)}**2*{energy}",
                  running="lamps", stop="brake")
            obj = bpy.data.objects.new(light.name, light)
            st.active.objects.link(obj)
            obj.parent = body
            obj.location = (x * i, -z, y)
            obj.rotation_euler = (pi * 0.5 - 0.215, 0.0, -0.032 * i)
