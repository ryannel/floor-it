"""Pressed floors, skid plates and fasteners visible in a jump. Y up, nose -Z."""

from coachwork import (X, Y, Z, base, gun, gunlight, iron, ink, fan, np, ring,
                       rot_y, skin, stock, stud, tube)

# The cast alloy has the same fine scuffs as the brightwork. A brushed
# finish on the high ribs catches the light as the car pitches past.
zinc = stock("Cast pewter", "shop", 1, .478, .579, colour=0x5F5E62, bump=.168)


def pan(a, sections, finish=zinc, *, flange=.052):
    """Fold a shallow tray from the tunnel out to the two sills.

    Each station is z, half width, tunnel bottom, return height. The last
    fold runs up behind the painted lip. The ends close against the aprons.
    """
    rows = []
    for z, w, low, high in sections:
        side = np.array([[w*.69, low, z], [w-.027, high-.014, z],
                         [w, high, z], [w, high+flange, z]])
        rows.append(np.vstack([side[::-1]*[-1,1,1], side]))
    q = np.array(rows)
    skin(a, finish, q)
    # The upper surface faces into the cabin and the boot.
    skin(a, base, q[:, [0,-1]], True)
    for i, d in ((0,-Z),(-1,Z)):
        end = q[i]
        fan(a, finish, end, [0, (end[0,1]+end[3,1])*.5, end[0,2]], d)


def bolt(a, x, y, z, radius=.034, angle=.23):
    """Slotted zinc assembly screw with a chamfered head."""
    p = np.array([x,y,z])
    stud(a, gunlight, p + Y*.003, -Y, radius, .012, 8)
    u, _, v = rot_y(angle)
    c = p - Y*.0096
    a.plate(ink, *[c + (i*u+j*v)*radius for i,j in
                  [(-.72,-.111),(.72,-.111),(.72,.111),(-.72,.111)]])


def sump(a, c, w, length, depth, finish=zinc, *, fins=0):
    """Drafted alloy cover with a chamfered flange and integral cooling fins."""
    c = np.array(c)
    r = min(.063, w*.21, length*.21)
    lip = ring(c+.011*Y, X, Z, w, length, r, 1)
    base0 = ring(c-depth*Y, X, Z, w-r, length-r, r*.52, 1)
    skin(a, finish, [lip, base0])
    fan(a, finish, base0, c-depth*Y, -Y)
    for j in range(fins):
        z = (j - (fins-1)*.5) * (length-r)*.79/fins
        a.box(gunlight, c + Z*z - Y*(depth+.004), ((w-r)*.789, .013, .023))


def backbone(a, d, low, width, *, rivets=.043, frame=gun):
    """Crossmembers bridge the spine under each pair of suspension mounts."""
    for i, z in enumerate([d.f, d.b]):
        sump(a, [0,low,z], width*2, .151, .023, frame)
        if rivets:
            bolt(a, 0, low-.023, z, rivets, -.59 if i else .34)


def flutes(a, low, centre, span, x, *, count=2, step=.069, metal=iron):
    """Stiffening beads, raised from the metal with tapered ends."""
    for s in (-1, 1):
        for j in range(count):
            lines = []
            for u, t in [(-.5,0),(-.44,1),(.44,1),(.5,0)]:
                lines.append([[s*(x+j*step)+dx, low+.006-t*dy, centre+span*u]
                              for dx,dy in [(-.023,0),(-.011,.023),(.011,.023),(.023,0)]])
            skin(a, metal, lines)


def tank(a, c, width, length, depth):
    """Pressed tank with two straps returning up to the boot floor."""
    x, y, z = c
    sump(a, c, width, length, depth, iron)
    for sign in (-1, 1):
        cx = x + sign * .254 * width
        h = length / 2
        path = [(-h-.018, .011), (-h+.016, -depth-.006),
                (h-.016, -depth-.006), (h+.018, .011)]
        skin(a, zinc, [[[cx+dx, y+dy, z+dz] for dx in (-.021, .021)]
                       for dz, dy in path])
    stud(a, gunlight, [x, y-depth+.002, z+length*.18], -Y, .024, .012, 6)


def shield(a, low, front, rear, width, *, vents=0):
    """A replaceable stone guard, folded up against the front crossmember."""
    length = rear - front
    pan(a, [(front, width*.76, low+.041, low+.054),
            (front+.223*length, width, low, low+.034),
            (rear-.152*length, width*.85, low, low+.033),
            (rear, width*.69, low+.023, low+.04)], flange=.024)
    for s in (-1, 1):
        bolt(a, s*width*.494, low, front+.332*length, .024, s*.6)
    # Each louvre has a raised rolled lip and a dark, rear-facing throat.
    for j in range(vents):
        z = front+length*(.414+(j+.5)*.406/vents)
        edge = np.array([[x*width, low-.015, z] for x in (-.435, .435)])
        root = edge + .019*Y
        skin(a, iron, [root-.034*Z, edge])
        skin(a, ink, [edge, root])
        for i, s in enumerate((-1, 1)):
            side = [root[i]-.034*Z, edge[i], root[i]]
            fan(a, iron, side, np.mean(side, axis=0), s*X)


def muffler(a, exit, at, width=.111, *, length=.327, tip=.033):
    """A pressed silencer, rolled retaining strap and tailpipe to the chrome tip."""
    x,y,z = at
    sump(a, at, width, length, .044, zinc)
    a.box(iron, [x, y-.024, z-.017], (width+.006,.057,.033))
    start = np.array([x, y-.021, z + length*.353])
    end = np.asarray(exit) - Z*.162
    tube(a, iron, [start, start + (end-start)*.34, end-.069*Z, end], tip, 7)


def touring(a, d, low, width, cross, tail):
    """Narrow transmission tunnel, ribbed floor, offset exhaust and sump."""
    backbone(a, d, low, width)
    c = .5*(d.b+d.f)
    flutes(a, low, c, (d.b-d.f)*.72, .057, count=2, step=.06, metal=zinc)
    sump(a, [0,low-.008,d.f+.049], .258, .397, .041, zinc, fins=4)
    for side in (-1,1):
        x = side*width*.831
        a.box(iron,[x,low-.006,c],[.046,.029,d.b-d.f-.11])
        bolt(a, x, low-.019, c-cross, .024, side*.768)
        bolt(a, x, low-.019, c+cross, .024, side*.422)
    if tail:
        x = np.sign(tail[0])*(width-.059)
        muffler(a, tail, [x,low-.016,d.b-.283], tip=.026)
        tube(a, iron, [[x,low-.033,d.b-.392],[x,low-.034,c],
             [x*.833,low-.031,d.f+.293],[x*.443,low-.026,d.f+.164]],.024,7)
