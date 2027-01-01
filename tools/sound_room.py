"""Assemble the portable, offline audio player and the studio WAV pack."""

import argparse
import base64
import csv
import json
import wave
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image
from score import OUT, RECORD, ROOT, SCORE
from soundkit import ASSETS, SR, digest
from stems import CHANNELS

SOURCE = ROOT / "tools/deck"
PAGE = "Floor It Sound Room.html"
GROUPS = (
    (
        "button",
        "Button",
        "Short four-cylinder bark, narrow tyres and loose rally lamps.",
    ),
    (
        "parcel",
        "Special Delivery",
        "A muffled four under a van full of parcels, with a rocket on the roof.",
    ),
    (
        "comet",
        "Red Racer",
        "A straight-six with open pipes and skinny, exposed wheels.",
    ),
    (
        "grape",
        "Grape Stomper",
        "A lazy V8, big tread blocks, long springs and a rattling tailgate.",
    ),
    ("tango", "Tangerine", "A fast V6, a tight gear change and short, sticky tyres."),
    ("frank", "Top Dog", "A wind-up ratchet, brass gears and a serious mustard habit."),
)
HOUSE = (
    (
        "air",
        "Room tone",
        "The five stereo backgrounds. Listen for the outside air in the bedroom.",
    ),
    ("bench", "Workshop", "Latches, springs, hinges and little switches on the bench."),
    ("world", "Around the house", "Surfaces, toys, shortcuts, race cues and tricks."),
    ("circuit", "Signals", "The start speaker and the rush over a ramp."),
)
MIX = (
    "Starts, revs and shifts",
    "Tyres, contact and boost",
    "Bedroom ambience",
    "Items, cat and race cues",
    "Countdown and ramp air",
    "Two More Minutes into Pocket Rockets",
)


def data(path):
    return json.loads(path.read_text())


def wav(path):
    with wave.open(str(path), "rb") as f:
        assert f.getframerate() == SR and f.getsampwidth() == 2
        n = f.getnframes()
        return (
            np.frombuffer(f.readframes(n), dtype="<i2")
            .astype(float)
            .reshape(-1, f.getnchannels())
            / 32768.0
        )


def image(path):
    dest = BytesIO()
    with Image.open(path) as x:
        x.thumbnail((1140, 838), Image.Resampling.LANCZOS)
        x.convert("RGB").save(dest, format="JPEG", quality=92, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(dest.getvalue()).decode()


def shape(samples):
    peaks = np.max(abs(samples), axis=1)
    n = 460
    peaks = np.pad(peaks, (0, (-len(peaks)) % n)).reshape(n, -1).max(1)
    return np.rint(100.0 * np.sqrt(peaks / (1.0e-6 + peaks.max()))).astype(int).tolist()


def library():
    rows = []
    for group in ["motors", "contact", "roomsound", "course", "sounds"]:
        for item in data(ROOT / "evidence" / (group + ".json")):
            path = ASSETS / item["asset"]
            assert item["sha256"] == digest(path), path
            owner = next(
                (key for key, _, _ in GROUPS if path.stem.startswith(key + "_")), None
            )
            owner = (
                owner
                or {
                    "contact": "bench",
                    "course": "world",
                    "roomsound": "air",
                    "sounds": "circuit",
                }[group]
            )
            why = item["purpose"].split(" • ")
            if len(why) > 1 and why[0] in [name for _, name, _ in GROUPS]:
                why.pop(0)
            title = why[0]
            title = title[:1].upper() + title[1:]
            rows.append(
                dict(
                    name=title,
                    extra=" · ".join(why[1:]),
                    bank=owner,
                    path=path,
                    loop=item["loop"],
                )
            )
    return rows


def player(dest, source, folder):
    db = {
        "album": [],
        "stems": [],
        "clips": [],
        "cars": GROUPS,
        "house": HOUSE,
        "art": {},
    }
    media = []

    def add(section, path, **options):
        samplefile = options.pop("samples", path)
        x = wav(samplefile)
        entry = dict(
            id=len(media),
            name=path.stem,
            filename=path.name,
            sec=round(len(x) / SR, 5),
            wave=shape(x),
        )
        entry.update(options)
        db[section].append(entry)
        media.append(path)

    db["art"]["minutes"] = image(ROOT / "captures/toybox.png")
    db["art"]["duo"] = image(OUT / "Sleeves/duo.jpg")
    for key, _, _ in GROUPS:
        db["art"][key] = image(ROOT / "captures/portraits" / (key + ".png"))
    for i, t in enumerate(SCORE, 1):
        if i > 1:
            db["art"][t.key] = image(OUT / "Sleeves" / (t.key + ".jpg"))
        path = RECORD / (f"{i:02} " + t.title + ".mp3")
        add(
            "album",
            path,
            samples=path.with_suffix(".wav"),
            key=t.key,
            name=t.title,
            detail=t.summary,
            where=t.home,
            bpm=t.bpm,
        )
    for (channel, _), detail in zip(CHANNELS, MIX, strict=True):
        add("stems", folder / (channel + ".wav"), detail=detail)
    db["wave"] = shape(wav(folder / "Mix.wav"))
    for row in library():
        path = row.pop("path")
        add("clips", path, **row)
    assert len({str(x) for x in media}) == len(media)
    html = (
        (source / "deck.html")
        .read_text()
        .replace("/*THEME*/", (source / "deck.css").read_text())
        .replace("/*PLAYER*/", (source / "deck.js").read_text())
    )
    html = html.replace(
        "<!--INFO-->",
        json.dumps(db, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
    )
    start, end = html.split("<!--DATA-->")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with dest.open("wb") as file:
        file.write(start.encode())
        for i, path in enumerate(media):
            file.write(
                f'<script type="application/octet-stream" id="sound{i}">'.encode()
            )
            file.write(base64.b64encode(path.read_bytes()))
            file.write(b"</script>\n")
        file.write(end.encode())
    print(dest, len(media), dest.stat().st_size, flush=True)


def publish(outfile, label, entries):
    with ZipFile(
        outfile.with_suffix(".building"),
        "w",
        ZIP_DEFLATED,
        compresslevel=3,
        allowZip64=True,
    ) as z:
        for name, value in entries.items():
            dest = label + "/" + name
            if isinstance(value, Path):
                z.write(value, dest)
            else:
                z.writestr(dest, value)
    with ZipFile(outfile.with_suffix(".building")) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == len(entries)
        assert not z.testzip()
        assert all(
            "/." not in k and ".." not in k and not k.endswith((".dat", ".log", ".env"))
            for k in z.namelist()
        )
    outfile.with_suffix(".building").replace(outfile)
    return dict(
        name=outfile.name,
        sha256=digest(outfile),
        bytes=outfile.stat().st_size,
        files=len(entries),
    )


def studio(folder):
    """The listening release, game WAVs and reproduction data. No service state."""
    album = {}
    lines = [
        "Floor It!   /   Saturday Morning",
        "",
        "Six original instrumental tracks from the game.",
        "The longer listening arrangements are here as WAV and MP3 files.",
        "",
    ]
    score = data(ROOT / "evidence/score.json")
    up = data(folder / "print.json")
    assert up["residual"]["rms_db"] < -86.0
    session = {
        "Recording sheet.md": ROOT / "docs/SOUND.md",
        "Score.json": ROOT / "evidence/score.json",
    }
    for index, t in enumerate(SCORE, 1):
        for extension in ("mp3", "wav"):
            path = RECORD / (f"{index:02} " + t.title + "." + extension)
            album[extension.upper() + "/" + path.name] = path
        lines += [f"{index:02}   {t.title}    /    {t.home}", t.summary, ""]
        if index > 1:
            album["Sleeves/" + t.title + ".jpg"] = OUT / "Sleeves" / (t.key + ".jpg")
        info = score[index - 1]
        assert info["cue"] == t.key
        for a in info["assets"]:
            path = ASSETS / a["asset"]
            assert digest(path) == a["sha256"]
            session[a["asset"]] = path
        session[f"music/{t.key}.music.ron"] = ASSETS / f"music/{t.key}.music.ron"
    lines += [
        "Original audio created for Floor It! with OpenAI Sound.",
        "Edited and mastered for this game at 48 kHz.",
        "",
    ]
    album["Liner notes.txt"] = "\n".join(lines)
    album["Sleeves/Two More Minutes.png"] = ROOT / "captures/toybox.png"
    album["Saturday Morning.m3u8"] = (
        "\n".join(["#EXTM3U"] + [k for k in album if k.startswith("MP3/")]) + "\n"
    )
    album_file = publish(
        ROOT / "Floor It - Saturday Morning.zip", "Saturday Morning", album
    )
    index = StringIO()
    w = csv.writer(index)
    w.writerow(
        [
            "Collection",
            "File",
            "Sound",
            "Detail",
            "Use",
            "Seconds",
            "Channels",
            "Sample rate",
            "SHA-256",
        ]
    )
    effects = library()
    for item in effects:
        path = item["path"]
        rel = str(path.relative_to(ASSETS))
        owner = next(
            label for key, label, _ in (*GROUPS, *HOUSE) if key == item["bank"]
        )
        with wave.open(str(path), "rb") as f:
            w.writerow(
                [
                    owner,
                    rel,
                    item["name"],
                    item["extra"],
                    "Loop" if item["loop"] else "One shot",
                    round(f.getnframes() / SR, 5),
                    f.getnchannels(),
                    SR,
                    digest(path),
                ]
            )
        session[rel] = path
    session["Sounds.csv"] = index.getvalue()
    for ch in up["channels"].values():
        file = ch["file"]
        assert ch["sha256"] == digest(folder / file)
        session["Race/" + file] = folder / file
    for name in ("clock.json", "pads.json", "print.json"):
        session["Race/" + name] = folder / name
    session["Read me.txt"] = f"""Floor It!   /   The 48 kHz studio pack

Load the six channels in Race at time zero with all faders at unity. Mix.wav
is a reference bounce. Mute it to hear the six separate recordings together.
They share a clock and the same two-controller drive through Pillow Fort.
Print.json gives the measured difference, in dB relative to full scale.

Sounds.csv lists {len(effects)} source sounds. The motors and contact folders have
the individual vehicles. Room sound, course and signals cover the house,
racing and controls. The recording sheet describes when each sound plays.

Music contains two synchronised stereo layers for each of the six cues.
Add rhythm and tune at the same sample offset. They were separated from
a single performance. A little sound from one is audible in the other.
For exact loop starts in samples at 48 kHz see Score.json, using loop_from.
All game loops run to the end of the file. The RON files are for Thrum.

Original sound sources created for Floor It! with OpenAI Sound and local
synthesis, then edited, combined and mixed for this project.
"""
    pack = publish(ROOT / "Floor It - Audio stems.zip", "Floor It Audio", session)
    report = dict(
        album=album_file,
        stems=pack,
        room={"name": PAGE, "sha256": digest(ROOT / PAGE)},
        effects=len(effects),
        demo=up,
    )
    (ROOT / "evidence/recordings.json").write_text(json.dumps(report, indent=2) + "\n")
    print(pack["name"], pack["bytes"], album_file["name"], album_file["bytes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "target/listening/stems")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    player(ROOT / PAGE, SOURCE, args.folder)
    if args.pack:
        studio(args.folder)


if __name__ == "__main__":
    main()
