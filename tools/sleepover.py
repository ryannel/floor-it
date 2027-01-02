"""What the child left behind before the race.

A favourite rocket print turns up on a second piece of bedding.
Coordinates follow one piece of cloth all the way round a fold. The fold
is part of the silhouette, not painted into the texture.
"""

from functools import lru_cache

import numpy as np
from PIL import Image

from storybooks import book
from play import (
    Finish,
    HOME,
    X,
    Y,
    Z,
    band,
    cream,
    cyl,
    decal,
    enamel,
    label,
    line,
    oak,
    part,
    pen,
    pencil,
    pi,
    relief,
    rot_x,
    rot_y,
    rot_z,
    rounded,
    sw,
    textile,
    unit,
)
from atelier import stock

CHALK = stock("Chalk paint", "shop", 3, 0.702, 0.0, bump=0.075, colour=0xEBDEBC)
JADE = stock("Old duck egg", "shop", 3, 0.637, 0.0, bump=0.109, colour=0x58999D)
PINE = oak(5, 0)
DARK = oak(5, 4)
SEAM = sw("Piping", 0x7C312D, 0.89)
INK = sw("Cotton edging", 0x203955, 0.841)
STITCH = sw("Topstitch", 0xF5C27B, 0.832)
BRASS = sw("Old brass", 0xB68243, 0.48, 0.655)
AMBER = enamel("Enamel lamp", 0xF09521, 0.235, 0.334)
SILVER = sw("Pivot", 0xB3ACA3, 0.354, 0.754)
SHEET = HOME / "art/bedroom/sleepover.png"


@lru_cache(maxsize=1)
def print_sheet():
    with Image.open(SHEET) as im:
        rgb = np.asarray(im.convert("RGB"))
    # Use thread detail rather than the dyed pattern for the surface relief.
    brightness = rgb.mean(axis=-1)
    weave = brightness - 0.25 * sum(
        np.roll(brightness, s, ax) for s in (-2, 2) for ax in (0, 1)
    )
    return Finish(
        "Clothes",
        diffuse=SHEET.read_bytes(),
        normal=relief(weave / 36.0, 0.58),
        two_sided=True,
        roughness=0.833,
    )


def uv(panel, u, v):
    return 0.004 + np.stack(
        (0.5 * (panel % 2) + 0.492 * u, 0.5 * (panel // 2) + 0.492 * v), axis=-1
    )


@lru_cache(maxsize=1)
def canvas():
    return stock("Satchel","canvas",1,.813,.0,gain=(1.03,.921,.883),bump=.346)


@lru_cache(maxsize=1)
def flannel():
    return stock("Pyjama checks","canvas",2,.93,.0,bump=.197)


@lru_cache(maxsize=1)
def shirting():
    return stock("Blue pillow slip","canvas",3,.883,.0,bump=.193)


def cotton(a, start, width, length, panel=1):
    # A forgotten sleeve pinched in a drawer or a blanket caught on a lid.
    u, v = np.meshgrid(np.linspace(0, 1, 39), np.linspace(0, 1, 30))
    s = u - 0.5
    x = s * width * (0.912 + 0.129 * v) + 0.865 * np.sin(4.21 * v)
    z = np.interp(
        v,
        [0.0, 0.131, 0.211, 0.304, 0.672, 0.98],
        [-3.0, 0.239, 1.53, 1.886, 2.084, 2.661],
    )
    z += 0.372 * np.sin(27.0 * u + 3.0 * v) + 0.412 * np.cos(11.0 * u - v * 2.0) * v
    y = -length * np.maximum(v - 0.174, 0.0) - 0.291 * np.sin(s * 3.1)
    y += 0.384 * np.cos(2.85 * u + v) + 0.184 * np.sin(u * 19.0 - v * 2.0)
    p = start + np.stack((x, y, z), axis=-1)
    if panel == 1:
        a.grid(flannel(),p,np.stack((u,v),axis=-1),flip=True)
    else:
        a.grid(print_sheet(), p, uv(panel, u, v), flip=True)
    for hem in [p[-1], p[:, 0], p[:, -1]]:
        line(a, STITCH if panel == 1 else INK, hem, 0.087, 6)


def knob(a, c):
    a.revolve(
        BRASS, c, [(0.0, 0.75), (0.121, 0.724), (0.331, 0.341), (0.669, 0.42)], Z, 14
    )
    a.ball(PINE, c + 0.936 * Z, (0.971, 0.936, 0.663), 16, 10)


def lamp(a):
    # Jointed bedside reading lamp with a hollow rolled lip.
    cyl(a, INK, (0.0, 0.164, 0.0), 4.38, 0.29)
    a.revolve(
        AMBER,
        (0.0, 0.0, 0.0),
        [(0.179, 4.619), (0.54, 4.61), (0.89, 4.41), (1.491, 2.52), (1.54, 0.034)],
        Y,
        32,
    )
    left = np.array([-0.31, 2.07, 0.0])
    elbow = np.array([-4.93, 11.74, -0.489])
    head = np.array([2.35, 20.109, 1.176])
    for end, other in [(elbow, left), (head, elbow)]:
        for i in (-1, 1):
            a.bar(AMBER, end + Z * 0.539 * i, other + Z * 0.539 * i, 0.251, 10)
    for p in (left, elbow, head):
        cyl(a, AMBER, p, 1.131, 1.739, Z, 16)
        cyl(a, SILVER, p, 0.491, 1.923, Z, 10)
    axis = unit(np.array([0.704, -0.711, 0.499]))
    f = head + X * 0.938
    a.revolve(
        AMBER,
        f,
        [
            (-2.0, 0.09),
            (-1.81, 1.243),
            (-0.21, 1.873),
            (1.046, 2.021),
            (1.381, 2.726),
            (2.368, 3.719),
            (5.073, 4.471),
            (5.282, 4.615),
            (5.292, 4.386),
        ],
        axis,
    )
    a.revolve(
        cream, f, [(5.291, 4.384), (2.424, 3.558), (1.535, 2.524), (0.481, 0.134)], axis
    )
    a.ball(
        sw("Reading light", 0xFFD49D, 0.384, light=0.433),
        f + axis * 3.918,
        (1.937, 1.94, 1.921),
        18,
        10,
    )
    band(a, PINE, f + axis * 0.21, axis, 2.126, 0.238, 0.37)


def dresser(a):
    # A low turquoise chest. The three drawer reveals differ, the lower one
    # will never shut until somebody puts those pyjamas away.
    width, depth = 46.5, 20.25
    for side in (-1, 1):
        for end in (-1, 1):
            p = X * side * 20.94 + Z * end * 8.01
            a.revolve(
                DARK,
                p,
                [
                    (0.0, 1.02),
                    (0.34, 1.173),
                    (2.02, 1.391),
                    (2.426, 1.749),
                    (3.932, 1.703),
                ],
                Y,
                12,
            )
    rounded(
        a,
        DARK,
        (0.0, 20.447, 0.0),
        (width - 1.42, 33.52, depth - 1.964),
        0.24,
        rep=0.055,
    )
    for side in (-1, 1):
        rounded(
            a,
            JADE,
            (side * 22.48, 20.397, 0.0),
            (1.68, 34.186, depth + 0.2),
            0.249,
            rep=0.057,
        )
    for y, h, mat in [(4.16, 1.586, JADE), (37.518, 1.153, JADE), (38.6, 1.73, PINE)]:
        rounded(
            a, mat, (0.0, y, 0.0), (width + 2.01, h, depth + 1.714), 0.314, rep=0.056
        )
    for i, inset in enumerate([4.998, 0.094, 0.681]):
        mid = Y * (10.194 + 10.533 * i)
        for side in (-1, 1):
            a.box(
                PINE,
                mid + X * side * 20.7 + Z * (7.051 + inset),
                (1.1, 9.275, 6.391),
                scale=12.0,
            )
        c = mid + Z * (10.13 + inset)
        rounded(a, JADE, c, (42.739, 10.197, 1.294), 0.241, rep=0.066)
        rounded(a, JADE, c + Z * 0.671, (39.146, 7.56, 0.503), 0.19, rep=0.065)
        for side in (-1, 1):
            knob(a, c + Z * 0.958 + X * side * 10.119)
    cotton(a, np.array([1.66, 15.804, 15.608]), 11.64, 14.61)
    part(a, lamp, (-13.211, 39.447, -0.228), rot_y(-0.183))
    for j in range(2):
        book(
            a,
            np.array([10.239, 40.596 + j * 2.264, 1.0]),
            (12.52, 2.28, 15.184),
            j * 3,
            0.281 * j - 0.197,
        )


def schoolbag(a):
    # A slumped rucksack. The bag, front pocket and folded straps are all
    # made from the same piece of red canvas, with blue webbing on the seams.
    navy = textile("Herringbone webbing", 0x1B3546)

    def satchel(c, radii, pocket):
        u, v = np.meshgrid(
            np.linspace(-pi, pi, 57), np.linspace(-pi * 0.495, pi * 0.495, 31)
        )

        def curve(x, n):
            return np.sign(x) * np.abs(x) ** n

        x = curve(np.sin(u), 0.69) * curve(np.cos(v), 0.566) * (1.0 - 0.17 * np.sin(v))
        fade = np.cos(v)**1.92
        y = curve(np.sin(v), 0.632) + fade*0.029*np.cos(3.0*u + v*4.0)
        z = curve(np.cos(u), 0.54) * curve(np.cos(v), 0.39)
        z += fade*(
            0.044 * np.sin(4.0 * u + v * 6.2)
            + 0.024 * np.sin(8.0 * u - v * 9.0)
        )-0.107*y
        shell = np.stack((x, y, z), axis=-1) * np.array(radii) + c
        # A small inset closes each end of the bag. Avoid clumping all the
        # longitude UVs at a single point on top of the rucksack.
        a.grid(canvas(),shell,np.stack((.5+u*.415,.47-v*.438),axis=-1))
        for sign,edge in ((-1,shell[0,:-1]),(1,shell[-1,:-1])):
            mid=np.mean(edge,axis=0)+Y*sign*.013
            patch=np.vstack([mid,edge])
            verts=len(edge)
            tri=np.array([[0,k+1,(k+1)%verts+1]for k in range(verts)])
            a.mesh(canvas(),patch,np.tile(Y*sign,(len(patch),1)),
                   .3+(patch-mid)[:,::2]*.084,
                   tri if sign>0 else tri[:,::-1])
        for j in (20, 34):
            if not pocket:
                line(a, navy, shell[:, j], 0.172, 6)
        q = 12 if pocket else 15
        points = np.vstack(
            [shell[10:26:1, 28 - q], shell[26, 28 - q : 28 + q], shell[26:9:-1, 28 + q]]
        )
        line(a, INK, points, 0.172, 6)
        line(a, STITCH, points + Z * 0.149, 0.045, 5)
        high = points[7]
        line(
            a,
            BRASS,
            [
                high,
                high + Z * 0.49,
                high + Z * 0.617 - Y * 1.564,
                high + Z * 0.39 - Y * 1.716,
            ],
            0.143,
            7,
        )
        return shell

    for sign in (-1, 1):
        strap = np.array(
            [
                (3.2, 22.0, -2.0),
                (7.0, 21.3, -4.5),
                (10.75, 16.0, -8.0),
                (13.47, 6.0, -7.0),
                (11.0, 1.587, -5.0),
                (8.0, 3.0, -4.0),
            ]
        )
        strap[:, 0] *= sign
        for w in (-0.68, 0.0, 0.68):
            line(a, navy, strap + X * w, 0.49, 9)
    satchel(np.array([0.0, 12.626, 0.0]), (10.47, 12.598, 6.391), False)
    satchel(np.array([0.0, 6.581, 5.791]), (9.14, 6.182, 2.81), True)
    loop = np.linspace(-pi * 0.51, pi * 0.51, 21)
    line(
        a,
        navy,
        np.column_stack((2.64 * np.sin(loop), 24.7 + 2.406 * np.cos(loop), loop * 0.0)),
        0.696,
        8,
    )
    # Sewn name tape and a crooked embroidered badge on the pocket.
    b = rot_z(-0.071)
    flag = Z * 8.774 + Y * 6.79
    rounded(a, cream, flag, (8.811, 3.094, 0.644), 0.301, b)
    decal(a, label("SPACE CLUB", 0x243450, size=512), flag + Z * 0.33, b[0] * 7.74, b[1] * 1.73)


def door(a):
    # Old painted, four-panel bedroom door. Pencil notches on the jamb.
    blue = sw("Pale blue glass", 0x6C94AF, 0.529)
    shadow = sw("Door reveal", 0x2F2418, 0.89)
    a.box(shadow, (0.0, 54.0, 0.357), (46.0, 108.0, 0.446))
    rounded(a, CHALK, (0.0, 54.7, 0.74), (45.13, 106.794, 0.791), 0.217, rep=0.022)
    for s in (-1, 1):
        for y, h in [(25.0, 35.0), (77.0, 49.0)]:
            c = X * 9.86 * s + Y * y
            rounded(a, PINE, c + Z * 1.126, (16.134, h, 0.451), 0.211, rep=0.05)
            rounded(
                a, CHALK, c + Z * 1.352, (15.788, h - 0.298, 0.921), 0.371, rep=0.038
            )
            rounded(a, blue, c + Z * 1.581, (14.59, h - 1.42, 0.563), 0.25)
            rounded(a, CHALK, c + Z * 1.76, (13.034, h - 3.0, 1.24), 0.476, rep=0.038)
        rounded(
            a,
            CHALK,
            (24.231 * s, 55.185, 0.72),
            (3.487, 110.37, 2.528),
            0.397,
            rep=0.054,
        )
        rounded(
            a,
            CHALK,
            (25.27 * s, 55.185, 1.161),
            (1.692, 110.37, 2.516),
            0.392,
            rep=0.054,
        )
    rounded(a, CHALK, (0.0, 110.76, 0.94), (54.0, 4.028, 3.015), 0.534, rep=0.053)
    handle = np.array([-18.946, 46.0, 1.194])
    cyl(a, BRASS, handle, 1.868, 1.47, Z, 24)
    cyl(a, BRASS, handle + Z * 1.041, 0.851, 2.42, Z, 16)
    a.ball(BRASS, handle + Z * 2.888, (1.59, 1.604, 1.387), 19, 11)
    for j in range(5):
        h = 47.294 + 2.629 * j + 0.428 * np.cos(j * 2.34)
        a.box(
            pen, (23.87, h, 2.0), (2.282, 0.146, 0.067), rot_z(0.039 * np.cos(j * 3.1))
        )


def store(a):
    # Children's toy chest with walnut runners, brass pulls and its lid
    # wedged open on the end of a much loved blanket.
    gold = sw("Old painted toy chest", 0xDB812F, 0.546)
    for x in (-19.0, 19.0):
        rounded(a, DARK, (x, 1.312, 0.0), (3.21, 2.626, 19.0), 0.392, rep=0.087)
    rounded(a, gold, (0.0, 10.89, 0.0), (45.135, 17.386, 22.706), 0.588, rep=0.076)
    rounded(a, PINE, (0.0, 10.68, 11.337), (42.856, 14.441, 0.968), 0.421, rep=0.034)
    rounded(a, JADE, (0.0, 10.61, 11.811), (41.291, 12.737, 0.621), 0.27, rep=0.035)
    for x in (-18.0, 18.0):
        c = X * x + Y * 12.0 + Z * 12.281
        rounded(a, BRASS, c, (1.632, 5.803, 0.52), 0.199)
        for t in (1.0, -1.0):
            a.ball(BRASS, c + 0.212 * Z + Y * 2.136 * t, (0.363, 0.32, 0.294), 8, 5)
    b = rot_x(-0.192)
    base = np.array([-0.712, 19.386, -11.638])
    rounded(a, DARK, (0.0, 19.6, 0.0), (44.316, 0.692, 21.704), 0.284, rep=0.05)
    rounded(a, PINE, base + b[2] * 11.937, (46.039, 1.602, 24.093), 0.434, b, rep=0.051)
    for i, ch in enumerate("TOYS"):
        p = (
            X * ((i - 1.5) * 7.286)
            + Y * (10.44 + 0.323 * np.sin(1.43 * i))
            + Z * 12.233
        )
        b = rot_z(0.147 * np.sin(2.234 * i))
        decal(a, label(ch, 0xFCE7AF), p, b[0] * 5.77, b[1] * 6.29)
    cotton(a, np.array([12.0, 21.87, 12.0]), 13.374, 14.246, 0)


def desk(a):
    # Turned legs, brace, one suspended drawer. A tin of pencils on the top.
    for sign in (-1, 1):
        for edge in (-1, 1):
            p = X * 31.0 * sign + Z * 10.998 * edge
            a.revolve(
                PINE,
                p,
                [
                    (0.0, 1.477),
                    (2.278, 1.515),
                    (3.274, 1.761),
                    (4.442, 1.521),
                    (24.0, 1.94),
                    (25.851, 2.227),
                    (26.142, 1.862),
                    (34.643, 1.871),
                ],
                Y,
                20,
                repeat=(0.41, 1.91),
            )
        rounded(
            a, PINE, (31.0 * sign, 31.102, 0.0), (2.207, 7.806, 23.114), 0.317, rep=0.04
        )
    rounded(a, PINE, (0.0, 35.261, 0.0), (71.37, 2.127, 29.037), 0.531, rep=0.04)
    rounded(a, CHALK, (0.0, 31.07, -0.831), (59.526, 6.17, 22.976), 0.457, rep=0.046)
    for sign in (-1, 1):
        rounded(
            a,
            JADE,
            (14.929 * sign, 31.017, 11.347),
            (29.113, 5.691, 1.481),
            0.337,
            rep=0.058,
        )
        knob(a, np.array([14.929 * sign, 31.017, 12.061]))
    c = X * 24.117 + Y * 36.345
    a.revolve(
        JADE, c, [(0.0, 3.398), (8.76, 3.813), (8.942, 3.823), (9.081, 3.786), (9.094, 3.582), (8.96, 3.49), (8.786,3.481), (1.0, 3.391)], Y, 20
    )
    band(a, SILVER, c + Y * 8.83, Y, 3.95, 0.35, 0.386)
    for j in range(7):
        phi = j * 2.399
        tilt = rot_x(-pi * 0.5 - 0.273) @ rot_y(phi)
        part(
            a,
            pencil,
            c + np.array([np.sin(phi), 1.0, np.cos(phi)]) * 0.894,
            tilt,
            0.453,
            12.683 + j * 0.63,
        )
    for i in range(2):
        a.box(
            cream,
            (-1.0, 36.343 + i * 0.067, 4.0),
            (12.0, 0.063, 17.0),
            rot_y(0.364 * i + 0.14),
        )


def stool(a):
    red = sw("Scratched varnish", 0xAE3B1A, 0.517, 0.028)
    for s in (-1, 1):
        for t in (-1, 1):
            lower = np.array([9.622 * s, 0.0, 8.116 * t])
            upper = np.array([7.37 * s, 17.894, 7.161 * t])
            a.bar(PINE, lower, upper, 1.187, 12)
        a.bar(PINE, (-8.593, 6.51, 7.832 * s), (8.593, 6.51, 7.832 * s), 0.73, 11)
    rounded(a, red, (0.0, 18.0, 0.0), (20.384, 2.031, 18.357), 0.999, rep=0.087)
    for side in (-1, 1):
        a.bar(
            red,
            (8.801 * side, 18.127, -7.091),
            (8.801 * side, 38.982, -9.484),
            1.01,
            12,
        )
    rounded(
        a,
        red,
        (0.0, 36.151, -9.29),
        (19.604, 6.279, 1.61),
        0.763,
        rot_x(-0.116),
        rep=0.09,
    )


def pillow(a, c, b, w, d, h, panel, on_floor=False):
    # A boxed pillow keeps a plump centre. Pinched seams, rolls towards
    # two corners, and a shallow dent left by a sleepy head break its outline.
    u, v = np.meshgrid(np.linspace(0, 1, 82), np.linspace(0, 1, 59))
    i, j = 2*u-1, 2*v-1
    x = i*w*.5*(1.-.044*np.cos(.5*pi*j)+.032*np.cos(1.16*pi*i+.713*j))
    z = j*d*.5*(1.-.061*np.cos(.5*pi*i)+.029*np.sin(1.53*pi*j-i))
    fill = np.maximum(0,(1.-i**6)*(1.-j**6))**.508
    wrinkle = .47*np.sin(39*u+3.16*np.sin(4.31*v))+.41*np.cos(v*37+3.96*u)
    wrinkle += .171*np.cos(u*78+5.23*v)+.103*np.sin(v*91-6.65*u)
    crimp=(1-fill)*wrinkle
    heave=1.169*np.sin(pi*i+v)-.941*np.cos(5.67*u-4.741*v)+.778*crimp
    x+=.438*crimp
    z+=.281*crimp
    fit=np.exp(-np.square((u-.621)*5.3)-np.square((v-.52)*4.84))
    for sign in (-1,1):
        roll=fill*(h-.627*np.cos(8.*u-3.54*v)+.881*crimp)
        if sign>0:
            roll-=fill*fit*1.841
        y=heave+sign*(roll+.078)
        p=c+np.stack((x,y,z),axis=-1)@b
        if on_floor:
            # Compression takes up the volume of the stuffing at contact.
            p[...,1]=np.maximum(.033,p[...,1])
        if panel==1 and not on_floor:
            a.grid(shirting(),p,np.stack((u*1.84,v*2.7),-1),flip=sign>0)
        else:
            a.grid(print_sheet(),p,uv(panel,u,v),flip=sign>0)
    seam=c+np.stack((x,heave,z),axis=-1)@b
    for edge in (seam[0],seam[-1],seam[:,0],seam[:,-1]):
        line(a,STITCH if panel==1 else INK,edge,.158,8)

def soft_corner(a):
    # Overshot the last bend? This is a soft den by the window.
    # Lift the far end of the cushion against the wall.
    pillow(a, np.array([-43.74, 5.324, 69.424]), rot_y(-0.29), 41.6, 28.6, 6.27, 1,True)
    pillow(
        a,
        np.array([-48.16, 15.861, 71.61]),
        rot_z(-0.129) @ rot_y(0.187),
        34.0,
        23.0,
        6.191,
        0,
    )


# Keep the potted plant and the taped end of the bunting on the desk
# when the child makes more room for their bag.
DESK = np.array([74.08, 0.0, -131.131])


def furnish(a):
    from stands import crowd
    from cuttings import cuttings
    from flight import suspend
    from sill import walls

    # Clear the glazing for warm, directional daylight. The desk and chair
    # have space underneath for a car to take the very long way round.
    part(a, dresser, (171.0, 0.0, -135.46), np.eye(3))
    part(a, desk, DESK, np.eye(3))
    part(a, stool, DESK + [-6.219, 0.0, 22.856], rot_y(2.76))
    part(a, schoolbag, (23.62, 0.0, -119.885), rot_y(-0.174))
    part(a, store, (247.996, 0.0, 29.091), rot_y(-pi * 0.5))
    part(a, door, (262.52, 0.0, -52.86), rot_y(-pi * 0.5))
    cuttings(a)
    suspend(a)
    # A couple of drawings stuck up at a child's eye level.
    walls(a)
    soft_corner(a)
    crowd(a)
