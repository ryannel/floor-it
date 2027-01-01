"""Shared painted finishes and the Cycles look for the physical toy box."""

from shop import *
from thrum_pipeline.asset.fabrication.blender import Stage, z_up


# Each little scan fills a quadrant of one of three ImageGen material sheets.
@memo(None)
def scan(name, slot):
    f = HOME / "art" / "surfaces" / (name + ".png")
    with Image.open(f) as im:
        w, h = im.size
        s = min(w // 2, h // 2)
        x, y = slot % 2 * (w // 2), slot // 2 * (h // 2)
        tile = np.array(
            im.convert("RGB").crop((x + 8, y + 8, x + s - 8, y + s - 8))
        ).astype(np.float32)
    return tile


def stock(
    tag, sheet, slot, rough, metallic, gain=1.0, bump=0.12, micro=0.074, colour=None
):
    raw = scan(sheet, slot)
    val = raw.mean(axis=-1)
    detail = val - cv2.GaussianBlur(val, (0, 0), 2.01)
    grain = detail / max(1.0, np.std(detail))
    paint = raw * gain
    if colour is not None:
        paint = np.array(rgb(colour)) * np.clip(
            val[..., None] / np.mean(val), 0.52, 1.77
        )
    surface = np.clip(0.877 + np.clip(grain, -4.0, 4.0) * micro, 0.39, 1.0)
    orm = np.stack([np.ones_like(val), surface, np.ones_like(val)], axis=-1) * 255
    return Finish(
        tag,
        roughness=rough,
        metal=metallic,
        diffuse=paint,
        orm=orm,
        normal=relief(np.clip(grain, -2.0, 2.0), bump),
    )


def worn(name, sheet, slot, col, rough=0.288):
    # Die-cast paint. Desaturated places in the original colour map reveal zinc.
    raw = scan(sheet, slot)
    val = raw.mean(axis=-1)
    chroma = np.ptp(raw, axis=2)
    nick = saturation(
        (np.percentile(chroma, 56) * 0.87 - chroma) / np.percentile(chroma, 56) * 1.84
    )
    if name in ('Signal red','Pump red','Pewter','Coal','Petrol blue','Plum rim','Candy pink','Carnival','Surf blue','Works cobalt'):
        nick=saturation((nick-.46)*.925)
    if name in ('Signal red','Pump red','Works cobalt'):
        nick = saturation((nick-.356)*1.31)
    if name in ('Pump red','Signal red'):
        nick *= .49
    t = np.array(rgb(col))
    paint = mix(
        t * np.clip((val / np.median(val))[..., None], 0.65, 1.41),
        np.clip(raw * 0.376 + np.array((144.0, 124.0, 91.0)), 0.0, 255.0),
        nick,
    )
    if name in ('Pump red','Signal red'):
        paint = mix(paint,t,.32)
    if name == "Blackberry":
        paint = mix(paint, t, 0.42 * nick)
    d = np.clip((val - cv2.GaussianBlur(val, (0, 0), 2.0)) / 33.0, -0.48, 0.84)
    orm = (
        np.stack(
            [
                np.ones_like(d),
                0.66 + np.clip(0.11 * d + 0.156 * nick, -0.166, 0.275),
                0.256 + 0.686 * nick,
            ],
            axis=-1,
        )
        * 255.0
    )
    return Finish(
        "Enamel / " + name,
        roughness=rough * 1.2,
        metal=0.91,
        diffuse=paint,
        orm=orm,
        normal=relief(d * 0.2 - nick * 0.54, 0.76),
    )


@memo(None)
def cast():
    return (
        worn("Lagoon", "paint", 0, 0x006876),
        worn("Sunflower", "paint", 1, 0xFFBF00),
        worn("Vermilion", "paint", 2, 0xAD1009),
        worn("Blackberry", "paint", 3, 0x732389),
        worn("Citrus", "shop", 0, 0xFD6603),
        worn("Cherry", "paint", 2, 0xB01B09),
    )


turquoise, butter, rouge, plum, clementine, frank_red = cast()
chrome = stock(
    "Polished nickel", "shop", 1, 0.279, 0.877, gain=(1.174, 1.165, 1.156), bump=0.092
)
tread = stock(
    "Rubber tyre", "shop", 2, 0.657, 0.044, gain=(0.671, 0.65, 0.748), bump=0.097
)
porcelain = stock(
    "Ivory coating", "shop", 3, 0.366, 0.284, gain=(1.021, 1.038, 1.11), bump=0.068
)
box_paper = stock(
    "Kraft fibres", "home", 0, 0.819, 0.012, gain=(0.879, 0.898, 0.92), bump=0.217
)
walnut = stock(
    "Chestnut oak", "home", 1, 0.439, 0.017, gain=(0.856, 0.952, 1.053), bump=0.163
)
indigo = stock(
    "Crepe tape", "home", 3, 0.68, 0.019, gain=(0.985, 0.956, 0.88), bump=0.175
)
indigo_wool = stock("Blue rug", "home", 2, 0.928, 0.0, bump=0.56)


def shader(mat, finish, bs, node, link):
    name = finish.name
    ins = bs.inputs

    def set_value(n, x):
        if n in ins:
            ins[n].default_value = x

    def source(slot):
        if ins[slot].links:
            return ins[slot].links[0].from_socket
        a = node("RGB", -836.0, 701.0)
        a.outputs[0].default_value = ins[slot].default_value
        return a.outputs[0]

    if name.startswith("Enamel") or name in (
        "Polished nickel",
        "Ivory coating",
        "Enamel",
        "White steel",
        "Green steel",
        "Melon",
        "Grape trim",
        "Hub blue",
        "Lamp metal",
    ):
        set_value("Coat Weight", 0.38)
        set_value("Coat Roughness", 0.123)
        # Catch exposed zinc along the raised seams, with the wear broken up by pits.
        if name.startswith("Enamel"):
            geom = node("NewGeometry", -1398.0, 1234.0)
            curvature = node("MapRange", -1172.0, 1140.0)
            curvature.inputs[1].default_value = 0.504
            curvature.inputs[2].default_value = 0.574
            link(geom.outputs["Pointiness"], curvature.inputs[0])
            dust = node("TexNoise", -1117.0, 856.0)
            # Keep each nick the same size as the toy opens. Generated
            # coordinates would compress the noise over a tiny moving lid.
            tex = node("TexCoord", -1399.0, 905.0)
            link(tex.outputs["Object"], dust.inputs["Vector"])
            dust.inputs["Scale"].default_value = 39.0
            dust.inputs["Detail"].default_value = 2.93
            plus = node("Math", -771.0, 936.0)
            plus.operation = "MULTIPLY_ADD"
            plus.inputs[1].default_value = (
                0.073 if "Coal" in name else 0.076 if name.endswith(('Pump red','Signal red')) else 0.086 if "Works cobalt" in name else 0.127 if "Blackberry" in name or "Citrus" in name else 0.155
            )
            link(curvature.outputs[0], plus.inputs[0])
            link(dust.outputs[0], plus.inputs[2])
            edge = node("MapRange", -568.0, 932.0)
            edge.inputs[1].default_value = 0.746
            edge.inputs[2].default_value = 0.78
            link(plus.outputs[0], edge.inputs[0])
            coat = node("MixRGB", -269.0, 606.0)
            coat.inputs[2].default_value = (0.682, 0.591, 0.409, 1.0)
            link(source("Base Color"), coat.inputs[1])
            link(edge.outputs[0], coat.inputs[0])
            link(coat.outputs[0], ins["Base Color"])
    if name in ("Canopy", "Atomic acrylic"):
        # A single Fresnel mix of a tinted transmission and a glossy
        # reflection. A second dielectric lobe would dim the window twice.
        set_value("Base Color", (0.917, 0.928, 0.974, 1.0))
        set_value("Metallic", 1.0)
        set_value("Roughness", 0.157)
        set_value("Alpha", 1.0)
        set_value("IOR", 1.442)
        set_value("Transmission Weight", 0.0)
        # Thin, smoked polycarbonate: transmit the ray straight through so
        # both sides of the single-pane window and the interior align.
        transparent = node("BsdfTransparent", -260.0, -189.0)
        transparent.inputs["Color"].default_value = (0.876, 0.851, 0.82, 1.0)
        if name=="Atomic acrylic":
            set_value("Base Color",(.817,.147,.872,1.))
            transparent.inputs["Color"].default_value=(.94,.388,.958,1.)
        fresnel = node("Fresnel", -705.0, -65.0)
        fresnel.inputs[0].default_value = 1.48
        blend = node("Math", -288.0, 106.0)
        blend.operation = "MULTIPLY_ADD"
        blend.inputs[1].default_value = 0.821
        blend.inputs[2].default_value = 0.032
        link(fresnel.outputs[0], blend.inputs[0])
        mix = node("MixShader", 338.0, 80.0)
        link(blend.outputs[0], mix.inputs[0])
        link(transparent.outputs[0], mix.inputs[1])
        link(bs.outputs[0], mix.inputs[2])
        link(mix.outputs[0], mat.node_tree.nodes.get("Material Output").inputs[0])
    if name == "Lamp cover":
        set_value("Transmission Weight", 0.62)
        set_value("IOR", 1.47)
    if "Kraft" in name:
        set_value("Sheen Weight", 0.115)
        set_value("Sheen Roughness", 0.711)
    if name == "Chestnut oak":
        set_value("Coat Weight", 0.256)
        set_value("Coat Roughness", 0.206)
    if "Felt" in name or "rug" in name:
        set_value("Sheen Weight", 0.29)
