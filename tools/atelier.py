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


def worn(name, sheet, slot, col, rough=0.288, *, stripes=False):
    """Fired enamel, worn through the cream primer into a dull zinc casting.

    Keep the chips from the material scan. Abrasion broadens some of them and
    breaks the coating around the crater. The silvery centre stays darker in
    the deepest pits. The same pits interrupt any printed racing stripes.
    """
    raw = scan(sheet, slot)
    val = raw.mean(axis=-1)
    chroma = np.ptp(raw, axis=2)
    ref = np.percentile(chroma, 56)
    distress = saturation((0.89 - chroma / ref) * 2.08).astype(np.float32)
    # The different batches in the toy box have seen different amounts of play.
    wear = {
        "Lagoon": 1.0,
        "Sunflower": 0.83,
        "Vermilion": 0.97,
        "Cherry": 0.65,
        "Blackberry": 0.59,
        "Pump red": 0.49,
        "Signal red": 0.43,
        "Coal": 0.36,
        "Black cherry": 0.34,
        "Firebox": 0.33,
        "Works cobalt": 0.57,
        "Pewter": 0.41,
        "Candy pink": 0.58,
        "Carnival": 0.54,
        "Petrol blue": 0.62,
        "Plum rim": 0.52,
        "Citrus": 0.65,
        "Milk": 0.52,
    }.get(name, 0.72)
    fine = scatter(len(val), 861 + slot, (40, 100, 242, 447))
    rim = cv2.dilate(distress, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    flake = saturation((distress + rim * (0.66 + 0.11 * fine)) * wear - 0.041)
    tooth = np.clip((val - cv2.GaussianBlur(val, (0, 0), 2.0)) / 33.0, -0.8, 0.8)
    pattern = np.clip((val / np.median(val)), 0.74, 1.28)
    paint = np.array(rgb(col)) * pattern[..., None]
    if stripes:
        # Projected onto the pressings in their closed pose. Narrow feathering
        # and a little offset at the ink boundary are from the pad print.
        x = (np.arange(len(val)) + 0.5) / len(val)
        edge = np.abs(np.abs((x - 0.5) / 0.689) - 0.14)
        print_mask = saturation((0.089 - edge) * 420 + 0.5 + fine * 0.21)
        paint = mix(
            paint,
            np.array([249, 230, 190]) * (1 + 0.036 * tooth[..., None]),
            print_mask,
        )
    zinc = (
        np.array([182.0, 164.0, 139.0])
        + np.clip((val - np.median(val)) * 0.69 + fine * 7, -66, 66)[..., None]
    )
    chips = saturation(distress * (wear + 0.36) + 0.13 * fine - 0.16)
    paint = mix(paint, mix(0xE2B888, zinc, chips), flake)
    orm = (
        np.stack(
            [
                1.0 - 0.086 * chips,
                np.clip(
                    0.691 + 0.082 * tooth + 0.192 * flake + 0.09 * chips, 0.53, 1.0
                ),
                0.168 + 0.092 * flake + 0.60 * chips,
            ],
            axis=-1,
        )
        * 255.0
    )
    return Finish(
        "Enamel / " + name + (" / stripes" if stripes else ""),
        roughness=rough * 1.17,
        metal=0.89,
        diffuse=paint,
        orm=orm,
        normal=relief(0.084 * tooth - 0.31 * flake - 0.47 * chips + 0.017 * fine, 0.74),
    )


@memo(None)
def cast():
    return (
        worn("Lagoon", "paint", 0, 0x048995),
        worn("Sunflower", "paint", 1, 0xFFBD0B),
        worn("Vermilion", "paint", 2, 0xC6150E),
        worn("Blackberry", "paint", 3, 0x823391),
        worn("Citrus", "shop", 0, 0xFD6603),
        worn("Cherry", "paint", 2, 0xC31A0F),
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
                0.073
                if "Coal" in name
                else 0.076
                if name.endswith(("Pump red", "Signal red"))
                else 0.086
                if "Works cobalt" in name
                else 0.127
                if "Blackberry" in name or "Citrus" in name
                else 0.155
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
        if name == "Atomic acrylic":
            set_value("Base Color", (0.817, 0.147, 0.872, 1.0))
            transparent.inputs["Color"].default_value = (0.94, 0.388, 0.958, 1.0)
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
