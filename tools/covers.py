"""A bed made into a fort by pulling the quilt out over the floor."""

from shop import *
from dataclasses import replace
from sleepover import pillow
from atelier import walnut
from scipy.ndimage import gaussian_filter


@memo(None)
def ticking():
    # The surface relief should catch the woven yarn, not the outline of the print.
    cloth = HOME / "art/bedroom/linen.png"
    with Image.open(cloth) as bitmap:
        raw = np.asarray(bitmap.convert("RGB"), np.float32)
    light = np.mean(raw, axis=2)
    nap = (light - gaussian_filter(light, 0.93)) / np.maximum(17.0, 0.135 * light)
    d = np.tanh(nap)
    rough = np.stack(
        [1.0 - 0.037 * np.maximum(-d, 0.0), 0.92 - 0.046 * d, 0.0 * d], axis=2
    )
    return Finish(
        "Cotton stars",
        (234, 239, 250),
        roughness=0.843,
        orm=rough * 255.0,
        diffuse=cloth.read_bytes(),
        normal=relief(d, 0.49),
    )


welt = textile("Cotton piping", 0xE2D6BA)
stitch = sw("Understitch", 0xABA28A, 0.81)
pip = sw("Blue blanket stitch", 0x5C7B90, 0.83)
flannel = textile("Flannel", 0xD5D7D1)
stain = replace(walnut, name="Honey beech", rgb=(243, 224, 208), roughness=0.363)
inset = sw("Screw recess", 0x5A3524, 0.61)
steel = sw("Cross dowel", 0xCEAF89, 0.31, 0.881)
brass = sw("Reading brass", 0xD7AC66, 0.32, 0.82)


def eased(t):
    x = np.clip(t, 0.0, 1.0)
    return (3.0 - 2.0 * x) * x * x


def tucked_surface():
    # Ease the cotton over each side of a rounded mattress, maintaining
    # distance along the bend. The lower skirt is drawn out over the cat.
    u, v = np.meshgrid(np.linspace(0, 1, 286), np.linspace(0, 1, 226))
    over = 21.4 - 5.8 * np.sin(6.6 * v + 1.12) - 10.85 * eased((v - 0.639) / 0.36)
    x = -over + (98.0 + over) * u
    depth = 16.48 + 4.5 * np.cos(8.67 * u + 1.57) + 1.4 * np.sin(15.43 * u)
    fall = 29.817 + 1.42 * np.sin(9.56 * u) + 1.74 * np.cos(12.94 * u)
    s = -depth + (55.0 + fall + depth) * v
    ex = x - np.clip(x, 0.0, 86.0)
    ez = s - np.clip(s, 0.0, 55.0)
    dist = np.hypot(ex, ez)
    nx = ex / np.maximum(dist, 1.0e-7)
    nz = ez / np.maximum(dist, 1.0e-7)
    r = 4.966
    arc = np.minimum(dist / r, pi * 0.5)
    loose = np.maximum(0.0, dist - r * pi * 0.5)
    draw = eased(ez / 16.0)
    reach = (0.128 + 0.456 * draw) * loose
    d = r * np.sin(arc) + reach
    # A wrinkle splits into narrower hanging folds where one corner was
    # pulled out further. Stitches pull the stuffing flat at the perimeter.
    pinches = np.sin((x - 45.0) * 0.332 + s * 0.031) + 0.58 * np.cos(
        x * 0.757 - s * 0.087
    )
    folds = np.sin(s * 0.412 + 0.572 * np.sin(x * 0.181)) + 0.39 * np.sin(
        s * 0.88 - 0.094 * x
    )
    crease = eased(dist / 13.0) * (np.abs(nz) * pinches + 0.846 * np.abs(nx) * folds)
    tail = 1.05 + eased(dist / 22.0) * 0.61
    d += tail * crease
    xw = 41.317 + x - ex + nx * d
    zw = 5.52 - (s - ez + nz * d)
    drop = r * (1.0 - np.cos(arc)) + np.sqrt(np.maximum(0.0, loose**2 - reach**2))
    wrinkled = (
        0.68 * np.sin(0.218 * x - 0.241 * s)
        + 0.517 * np.cos(0.337 * x + 0.294 * s)
        + 0.269 * np.sin(1.37 * x + 0.881 * np.sin(0.993 * s))
        + 0.189 * np.cos(s * 1.73 + 0.933 * np.sin(0.856 * x))
    )
    y = 39.156 - drop + wrinkled + 0.88 * np.sin(0.207 * x + 0.062 * s)
    # A tucked fold, two overlaid waves and soft puckering where the cover
    # was pulled out from under the pillow. Keep the low route in the clear.
    y += 2.266 * np.exp(-(((s + 4.24 * np.sin(0.101 * x) - 17.0) / 4.29) ** 2))
    y += 0.986 * np.sin(0.43 * s + 0.19 * x) * np.exp(-(((x - 34.0) / 12.0) ** 2))
    y += 1.46 * np.cos(0.225 * s - 0.162 * x) * eased(dist / 15.0)
    drape = eased(ez / 12.0)
    y += drape * np.maximum(0.0, 14.6 - y)
    seam = np.minimum(np.minimum(u, 1.0 - u) * 118.0, np.minimum(v, 1.0 - v) * 100.0)
    puff = (1.0 - np.exp(-seam * 1.36)) * (
        0.967 + 0.19 * np.sin(0.474 * x + 0.872 * np.cos(s * 0.38))
    )
    # An almost invisible channel quilting the two faces together.
    trough = 0.18 * np.exp(-np.square(np.sin((x + s * 0.064) * pi / 13.28) * 9.0))
    pp = 0.137 + puff - trough * eased(seam)
    seamline = 0.111 * np.exp(-np.square((seam - 0.844) * 5.31))
    middle = np.stack([xw, y, zw], axis=-1)
    normal = unit(np.cross(np.gradient(middle, axis=1), np.gradient(middle, axis=0)))
    # Soft thickness follows the cloth's broad folds. Tiny gathers only
    # affect the normals of the surface, and never turn the lining through it.
    normal = unit(gaussian_filter(normal, (5.43, 5.29, 0.0)))
    amount = 0.7 * normal * (pp - seamline)[..., None]
    uv = np.stack([x / 23.432, s / 23.432], -1)
    return middle, normal, amount, uv


def eiderdown(a):
    p, n, m, uv = tucked_surface()
    face = p + m
    back = p - m
    a.grid(ticking(), face, uv)
    a.grid(ticking(), back, uv, flip=True)
    for edge in (
        lambda q: q[0],
        lambda q: q[-1, ::-1],
        lambda q: q[::-1, 0],
        lambda q: q[:, -1],
    ):
        outer, inner = edge(face), edge(back)
        # A turned hem with an unprinted cotton welt. Use continuous UVs
        # along each strip so a weave stays round even at a folded corner.
        a.grid(welt, [inner, outer])
        line(a, welt, edge(p), 0.164, 7)
    for i in [2, -3]:
        line(a, stitch, face[i] + n[i] * 0.024, 0.027, 5)
        line(a, stitch, face[:, i] + n[:, i] * 0.024, 0.027, 5)
    # A faded blue return visible where the end was turned down.
    for i in [4, -5]:
        line(a, pip, face[i] + n[i] * 0.023, 0.027, 5)


    return p[-1]

insulator = sw("Pine green flex", 0x24352A, 0.477)
earth = sw("Return conductor", 0x4C5041, 0.291)
reed = sw("Pegs", 0xDFA968, 0.522)
jewel = sw("Frost", 0xFFB756, 0.272, 0.027, light=0.728)
amber = sw("Old lamp", 0xFF952E, 0.311, 0.037, light=0.639)

def clip(a,p):
    # Small beech clothes pegs straddle the lower piping. A wound spring
    # runs between their two levers, and the flex loops through the handles.
    for side in (-1,1):
        for x in (-1,1):
            a.bar(steel,p+X*.224*x-Y*.713,p+X*.224*x-Y*.418+Z*.313*side,.026,7)
        rounded(a,reed,p+Z*.271*side-Y*.916,(.395,2.629,.302),.061,rot_x(-.142*side),q=3)
    t=np.linspace(0,6*np.pi,73)
    loop=np.stack([np.linspace(-.248,.248,len(t)),np.cos(t)*.119-.749,np.sin(t)*.119],-1)
    line(a,steel,p+loop,.034,6)
    return p-Y*1.689


def necklace(a,p,q,slack,count,rng,stars,lights):
    # A two-core twisted cable. Bulb locations also drive the halo sprites.
    t=np.linspace(0,1,count*38+1)[:,None]
    pts=p+t*(q-p)-4*t*(1-t)*Y*slack
    cross=unit(np.cross(q-p,Y))
    vertical=unit(np.cross(cross,np.gradient(pts,axis=0)))
    spin=t*np.linalg.norm(q-p)*7.06
    braid=.039*(np.cos(spin)*cross+np.sin(spin)*vertical)
    line(a,insulator,pts+braid,.0466,7)
    line(a,earth,pts-braid,.0454,7)
    for k in range(count):
        j=19+k*38+rng.integers(-2,3)
        pos=pts[j]
        axis=unit(-Y+cross*rng.uniform(-.272,.311)+unit(q-p)*rng.uniform(-.147,.13))
        mat=amber if rng.random()<.196 else jewel
        scale=rng.uniform(.872,1.076)
        a.revolve(insulator,pos,[(-.102,.098),(-.071,.153),(.209,.162),(.29,.191),(.42,.186),(.441,.122)],axis,10)
        a.revolve(brass,pos,[(.311,.189),(.371,.192)],axis,12)
        a.revolve(mat,pos,[(.409,.119),(.479,.153),(.584,.237),(.696,.267),(.806,.264),(.924,.229),(.992,.179),(1.044,.088),(1.062,.0)],axis,16,ellipse=(scale,scale))
        lights.append([*(pos+.756*axis),.612 if mat is amber else .892])
        if k in stars:
            from house import star
            from play import celery
            # A few glow-in-the-dark stars are knotted between two lights.
            anchor=pts[j+15]
            end=anchor-Y*rng.uniform(1.796,2.768)
            line(a, welt, [anchor,end],.022,5)
            b=Assembly("stickers")
            angle=rng.uniform(-.536,.44)
            star(b,np.zeros(3),rng.uniform(.582,.874),angle,replace(celery,two_sided=True))
            r=rot_y(rng.uniform(-1.168,.245))
            a.join(b,end,rot_x(pi*.5)@r)

def den(a,hem):
    lamps=[]
    rng=np.random.default_rng(76356)
    ends=[]
    for i,x in enumerate((45.35,64.,78.56,100.,126.16)):
        closest=np.argmin(np.abs(hem[:,0]-x))
        peg=clip(a,hem[closest])
        # Each span is tied to a peg, with enough slack to hang free of
        # the blanket even at the low points between folds.
        point=peg.copy()
        point[1]=min(13.461,point[1])
        a.bar(insulator,peg+Y*.42,point-Y*.079,.093,10)
        a.ball(earth,point,(.204,.151,.208),10,7)
        ends.append(point)
        if i<3:
            at=np.array([x,[16.74,16.42,16.859][i],-40.137])
            a.revolve(brass,at,[(-.09,.224),(.022,.238),(.236,.079),(.321,.123),(.368,.0)],-Z,12)
            slack=[3.783,3.546,2.692][i]
            loops=[(2,7),(4,),(0,6)][i]
        else:
            at=np.array([x,22.114,-51.434])
            a.bar(brass,at+Y*.702,at-Y*.051,.118,10)
            slack=1.198
            loops=()
        necklace(a,at,point,slack,9 if i<3 else 5,rng,loops,lamps)
        if i>0:
            necklace(a,ends[-2],point,[0,2.591,1.327,2.222,2.486][i],5+i,rng,[(0,),(2,),(4,),(2,6)][i-1],lamps)
    # Store only source positions and warmth. Distance, occlusion and
    # exposure belong to the separate cameras during play.
    emit="".join("    [{:.3f}, {:.3f}, {:.3f}, {:.3f}],\n".format(*x) for x in lamps)
    (HOME/"src/bulbs.rs").write_text("// The individual lamps under the quilt. Made by tools/covers.py.\n&[\n"+emit+"]\n")


def bolt(a, p, b):
    # Recessed cross dowels in the end rails.
    a.revolve(
        inset,
        p,
        [(0.0, 0.347), (0.042, 0.357), (0.067, 0.303), (0.019, 0.253), (0.018, 0.0)],
        b[2],
        28,
    )
    a.revolve(
        steel,
        p,
        [(0.022, 0.278), (0.078, 0.278), (0.124, 0.251), (0.131, 0.0)],
        b[2],
        28,
    )
    for w, h in ((0.312, 0.042), (0.042, 0.257)):
        a.box(inset, p + b[2] * 0.136, (w, h, 0.014), b)


def bed(a):
    # A cot-sized beech single. Rails cradle the slats, rather than a solid
    # plank hiding all the way up to the mattress.
    for x in [41.0, 127.0]:
        for z in [-49.0, 4.0]:
            rounded(a, stain, (x, 18.127, z), (4.1, 36.64, 4.1), 0.398, q=5, rep=0.059)
            for s in (-1, 1):
                if (x == 41.0) == (s < 0):
                    for y in (22.68, 25.701):
                        bolt(
                            a,
                            np.array([x + 2.053 * s, y, z]),
                            rot_z(0.53) @ rot_y(pi * 0.5 * s),
                        )
                if (z == 4.0) == (s > 0):
                    bolt(
                        a,
                        np.array([x, 23.789, z + 2.056 * s]),
                        rot_z(-0.81) @ rot_y(0.0 if s > 0 else pi),
                    )
            rounded(
                a, inset, (x, 0.209, z), (4.136, 0.336, 4.136), 0.112, q=3, rep=0.116
            )
    for z in [-51.3, 6.21]:
        rounded(a, stain, (84.0, 25.041, z), (95.0, 6.0, 3.98), 0.546, q=4, rep=0.064)
        for k in (-1, 1):
            line(
                a,
                inset,
                np.array([[36.76, 26.895, z + 2.0 * k], [131.24, 26.895, z + 2.0 * k]]),
                0.049,
                7,
            )
    for x in [39.191, 128.638]:
        rounded(
            a, stain, (x, 24.619, -22.0), (3.21, 6.181, 58.727), 0.416, q=4, rep=0.061
        )
    for x in np.linspace(44.13, 123.86, 14):
        rounded(
            a, stain, (x, 26.08, -22.0), (5.156, 1.224, 56.86), 0.165, q=3, rep=0.059
        )
    rounded(
        a,
        flannel,
        (84.0, 31.702, -22.0),
        (94.238, 9.083, 63.923),
        2.886,
        q=5,
        rep=0.291,
    )
    den(a, eiderdown(a))
    pillow(a, np.array([110.56, 44.871, -18.96]), rot_y(0.076), 32.0, 48.64, 6.392, 1)
