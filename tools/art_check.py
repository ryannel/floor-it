"""Audit every GLB in the game and flag thinly mapped hero surfaces.

Report area-weighted colour density in texels per game unit. At 2160p,
a front-facing square at distance z projects to (height / 2) / tan(fov / 2)
pixels per unit divided by z. The reported distance is where that matches
the source density. Grazing angles, mip selection, small features and
oblique surfaces still need inspection on the actual driving camera.
"""

import argparse
import json
import math
import struct
from collections import Counter
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

GAME = Path(__file__).resolve().parents[1]
# Cost of the whole authored file, including the hidden faces. Independent
# of per-camera culling, instancing, passes, the number of seats and LODs.
LIMITS = {
    "places/bedroom": 1_000_000,
    "places/tray": 360_000,
    "places/fort": 540_000,
    "places/teddy": 260_000,
    "places/marmalade": 200_000,
    "places/moon": 240_000,
    "moving/stand": 330_000,
    "moving/paw": 55_000,
}


# Minimum area-equivalent density on the largest visible surfaces.
# Use the actual UV coverage, including repeats. A 611px tile can put more
# detail under a wheel than a 4K sheet wrapped around the whole bedroom.
# One unit is about one third of the length of Button.
DETAIL = {
    # model: (material, minimum colour texels per unit, minimum normal texels)
    "places/bedroom": (
        ("Worn shellac", 125, 125),
        ("Track / Pressed board", 150, 150),
        ("Track / School ruler", 160, 160),
        ("Saturday knits", 33, 33),
        ("Track / Pit tape 1174d3", 110, 75),
    ),
    "places/fort": (("Cotton stars", 47, 47),),
    "places/alarm": (("Overnight bag", 34, 34),),
    "places/arcade": (("Seaside circuit", 26, 0),),
    "places/mixtape": (("Rocket kids", 58, 58),),
    "places/moon": (
        ("Track / Stars underfoot", 168, 168),
        ("Stars underfoot", 110, 110),
        ("Stamp MOON", 120, 0),
        ("Stamp EXPRESS", 120, 0),
    ),
    "places/shortcut": (("School ruler", 190, 190),),
    "moving/bridge": (("School ruler", 190, 190),),
    "places/station": (("Rolled tin", 215, 215),),
    "places/town": (("Town rug", 139, 139),),
    "places/tray": (("Kraft fibres", 210, 185), ("Star pile", 116, 116)),
    "places/marmalade": (("Ginger blaze", 90, 90),),
    "places/teddy": (("Straw mohair", 160, 160),),
    "moving/stand": (("Chestnut oak", 95, 78), ("Star pile", 116, 116)),
    "moving/paw": (("Ringed socks", 60, 60),),
}
# Hero castings in the toy box and the separate driveable bodies.
for index, (car, enamel) in enumerate(
    zip(
        ("button", "parcel", "comet", "grape", "tango", "frank"),
        ("Lagoon", "Sunflower", "Vermilion", "Blackberry", "Citrus", "Cherry"),
    )
):
    DETAIL[f"toys/{car}"] = DETAIL[f"toys/shell{index}"] = (
        (f"Enamel / {enamel}", 450, 380),
    )


def density_errors(assets):
    for name, rules in DETAIL.items():
        parts = assets.get(name, {}).get("materials", [])
        for material, base, bump in rules:
            # Separately generated strips of one floor use the same material.
            matching = [m for m in parts if m["material"] == material]
            if not matching:
                yield f"Missing {name} / {material}"
            for channel, minimum in (("colour", base), ("normal", bump)):
                if not minimum:
                    continue
                for m in matching:
                    actual = m.get("density", {}).get(channel, 0)
                    if actual < minimum:
                        yield f"{name} / {material}: {channel} density {actual}, need {minimum} texels per unit"


def inspect(path, focal, visit=None):
    with path.open("rb") as src:
        head = src.read(20)
        magic, version, size, length, kind = struct.unpack("<4sIII4s", head)
        if (magic, version, kind, size) != (b"glTF", 2, b"JSON", path.stat().st_size):
            raise ValueError(f"{path} needs a complete GLB 2.0 file (check LFS)")
        doc = json.loads(src.read(length))
        length, kind = struct.unpack("<I4s", src.read(8))
        data = memoryview(src.read(length))
        if kind != b"BIN\0" or len(data) != length:
            raise ValueError(f"Truncated binary payload in {path}")

    def view(i):
        record = doc["bufferViews"][i]
        offset = record.get("byteOffset", 0)
        return data[offset : offset + record["byteLength"]]

    def array(i, count):
        field = doc["accessors"][i]
        dtype = np.dtype(
            {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[field["componentType"]]
        )
        stride = doc["bufferViews"][field["bufferView"]].get(
            "byteStride", dtype.itemsize * count
        )
        return np.ndarray(
            (field["count"], count),
            dtype=dtype,
            buffer=view(field["bufferView"]),
            offset=field.get("byteOffset", 0),
            strides=(stride, dtype.itemsize),
        )

    images = []
    for image in doc.get("images", []):
        encoded = view(image["bufferView"])
        with Image.open(BytesIO(encoded)) as source:
            width, height = source.size
        if min(width, height) == 0:
            raise ValueError(f"Empty map in {path}")
        images.append((width, height))

    def dims(info):
        if info is not None:
            return images[doc["textures"][info["index"]]["source"]]
        return None

    parts = []
    if visit and (
        len(doc["nodes"]) != 1
        or len(doc["meshes"]) != 1
        or set(doc["nodes"][0]) - {"name", "mesh"}
    ):
        raise ValueError(
            f"{path} needs world-space vertex positions for the camera audit"
        )
    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            if part.get("mode", 4) != 4:
                raise ValueError(f"Expected triangles in {path}")
            attrs = part["attributes"]
            pos = array(attrs["POSITION"], 3)
            faces = array(part["indices"], 1).reshape(-1, 3)
            mat = doc["materials"][part["material"]]
            paint = mat["pbrMetallicRoughness"]
            colour = dims(paint.get("baseColorTexture"))
            normal = dims(mat.get("normalTexture"))
            orm = dims(paint.get("metallicRoughnessTexture"))
            row = {
                "material": mat["name"],
                "triangles": len(faces),
                "colour": colour,
                "normal": normal,
                "orm": orm,
            }
            if visit:
                uv = array(attrs["TEXCOORD_0"], 2) if colour else None
                visit(pos, faces, mat["name"], uv, colour)
            if colour or normal or orm:
                uv = array(attrs["TEXCOORD_0"], 2)
                if len(uv) != len(pos) or not np.isfinite(uv).all():
                    raise ValueError(f"Invalid UVs on {mat['name']} in {path}")
                area, used = 0.0, 0.0
                for start in range(0, len(faces), 65536):
                    ix = faces[start : start + 65536]
                    a, b, c = pos[ix].transpose(1, 0, 2)
                    u, v, w = uv[ix].transpose(1, 0, 2)
                    area += np.linalg.norm(np.cross(b - a, c - a), axis=1).sum(
                        dtype=float
                    )
                    x, y = (v - u).T
                    p, q = (w - u).T
                    used += np.abs(x * q - y * p).sum(dtype=float)
                row["area"] = round(float(area * 0.5), 3)
                if area > 0 and used > 0:
                    row["density"] = {
                        channel: round(math.sqrt(used * math.prod(dims) / area), 2)
                        for channel, dims in (
                            ("colour", colour),
                            ("normal", normal),
                            ("orm", orm),
                        )
                        if dims
                    }
                    density = math.sqrt(
                        used * math.prod(colour or normal or orm) / area
                    )
                    row["texels_per_unit"] = round(density, 2)
                    row["distance"] = round(focal / density, 2)
            parts.append(row)
    return {
        "triangles": sum(row["triangles"] for row in parts),
        "bytes": size,
        "images": Counter(f"{w}x{h}" for w, h in images),
        "materials": parts,
    }


def print_errors():
    """Check the 32 native sheets and glyph gutters read by the dashboard."""
    atlas = np.fromfile(GAME / "src/surface.rgba", np.uint8)
    metrics = np.fromfile(GAME / "src/letters.bin", "<f4")
    if atlas.size != 32 * 512 * 512 * 4 or metrics.size != 2 * 95 * 5:
        yield "Rebuild the complete 512px sheets and type metrics with tools/letters.py"
        return
    sheets = atlas.reshape(32, 512, 512, 4)
    for i, pixels in enumerate(sheets):
        if not pixels[:, :, 3].any():
            yield f"Empty ink sheet {i}"
    for table, rows, base in zip(metrics.reshape(2, 95, 5), (6, 4), (25, 2)):
        if not np.isfinite(table).all() or np.any(table[:, 0] <= 0):
            yield f"Invalid type metrics at layer {base}"
            continue
        pitch = 512 // rows
        for code, record in enumerate(table[1:], 1):
            index = base + code // (rows * rows)
            x, y = code % rows * pitch, code // rows % rows * pitch
            cell = sheets[index, y : y + pitch, x : x + pitch, 3]
            if record[4] != index or record[3] <= 0 or not cell.any():
                yield f"Missing glyph {code + 32} on sheet {index}"
            elif (
                cell[:4].any()
                or cell[-4:].any()
                or cell[:, :4].any()
                or cell[:, -4:].any()
            ):
                yield f"Bleeding glyph {code + 32} on sheet {index}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--height", type=int, default=2160)
    parser.add_argument("--fov", type=float, default=60.0)
    args = parser.parse_args()
    focal = (args.height * 0.5) / math.tan(math.radians(args.fov * 0.5))
    base = GAME / "assets"
    assets = {
        file.relative_to(base).with_suffix("").as_posix(): inspect(file, focal)
        for file in sorted(base.rglob("*.glb"))
    }
    sizes = Counter()
    for data in assets.values():
        sizes.update(data["images"])
    print(
        f"{len(assets)} GLBs, {sum(sizes.values())} embedded maps including repeated images"
    )
    print(f"{sum(a['triangles'] for a in assets.values()):,} source triangles")
    print(f"{sum(a['bytes'] for a in assets.values()) / 1e6:.1f} MB")
    for name in sorted(assets, key=lambda k: -assets[k]["triangles"])[:16]:
        row = assets[name]
        largest = max(row["materials"], key=lambda m: m["triangles"])
        print(
            f"{name:25} {row['triangles']:9,}  {largest['material']} ({largest['triangles']:,})"
        )
    if args.out:
        args.out.write_text(
            json.dumps(
                {"height": args.height, "fov": args.fov, "assets": assets}, indent=2
            )
            + "\n"
        )
    if args.check:
        errors = [f"Missing {name}" for name in LIMITS if name not in assets]
        for name, row in assets.items():
            limit = LIMITS.get(name, 500_000)
            if not 0 < row["triangles"] <= limit:
                errors.append(
                    f"{name} has {row['triangles']:,} triangles (budget {limit:,})"
                )
        errors.extend(density_errors(assets))
        errors.extend(print_errors())
        if errors:
            raise SystemExit("\n".join(errors))
        print(
            f"Triangle budgets and {sum(map(len, DETAIL.values()))} material checks passed. Verified 32 sheets and both typefaces."
        )


if __name__ == "__main__":
    main()
