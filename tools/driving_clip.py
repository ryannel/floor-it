"""Compare first-player views on the same timeline. Only the new game supplies audio."""

import json
import subprocess as sp
import tempfile
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
review = root / "docs/game-reviews/2027-01-01-house"
font = (
    root.parents[1]
    / "thrum-studio/engine/tests/crowd-2d-status/assets/type/Roboto-Regular.ttf"
)


def compare(after):
    before = review / "before.mp4"
    out = after.with_name("driving.mp4")
    a, b = (cv2.VideoCapture(str(movie)) for movie in (before, after))
    n = 338
    for v in (a, b):
        assert v.isOpened() and abs(v.get(cv2.CAP_PROP_FPS) - 60) < 0.001
        assert int(v.get(cv2.CAP_PROP_FRAME_COUNT)) == n
    base = Image.new("RGB", (960, 688), "#0d1a26")
    label = ImageFont.truetype(str(font), 26)
    sub = ImageFont.truetype(str(font), 19)
    ink, ivory, gold = "#0d1a26", "#fff8e9", "#ffcf7e"
    draw = ImageDraw.Draw(base)
    for x, name, c in [(240, "Before", ivory), (720, "Now", gold)]:
        draw.text((x, 25), name, font=label, fill=c, stroke_width=1, anchor="mm")
        draw.line((x - 238, 50, x + 237, 50), fill=c, width=3)
    draw.text((23, 651), "P1    /    Button", font=sub, anchor="lm", fill=ivory)
    draw.text((935, 651), "Same inputs", font=sub, anchor="rm", fill=ivory)
    # The source clips both begin at frame 199. The first pad presses X
    # twice on the floor, hits the first ramp and taps A for four frames.
    marks = [
        (0, "Start straight"),
        (63, "Two X taps"),
        (142, "Cardboard ramp"),
        (174, "Tap A"),
        (201, "A released"),
        (275, "Recharging"),
    ]
    with tempfile.TemporaryDirectory(dir=after.parent, prefix="comparison-") as tmp:
        path = Path(tmp) / "measured.mp4"
        proc = sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "960x688",
                "-r",
                "60",
                "-i",
                "pipe:0",
                "-i",
                after,
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-threads",
                "4",
                "-crf",
                "16",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                path,
            ],
            stdin=sp.PIPE,
        )
        try:
            with proc.stdin:
                for frame in range(n):
                    sheet = base.copy()
                    draw = ImageDraw.Draw(sheet)
                    caption = [text for start, text in marks if start <= frame][-1]
                    draw.text((480, 651), caption, font=label, fill=gold, anchor="mm")
                    if 63 <= frame < 142:
                        for x, t in ((368, 63), (592, 72)):
                            if frame >= t:
                                r = 19 if frame - t < 6 else 15
                                draw.ellipse(
                                    (x - r, 650 - r, x + r, 650 + r), fill="#287bee"
                                )
                                draw.text(
                                    (x, 650),
                                    "X",
                                    font=sub,
                                    stroke_width=1,
                                    fill=ivory,
                                    anchor="mm",
                                )
                    elif 174 <= frame < 275:
                        draw.ellipse(
                            (365, 634, 397, 666),
                            fill="#94da64" if frame < 178 else "#38563f",
                        )
                        draw.text(
                            (381, 650),
                            "A",
                            font=sub,
                            stroke_width=1,
                            fill=ink if frame < 178 else ivory,
                            anchor="mm",
                        )
                    pixels = np.array(sheet)
                    for x, video in ((0, a), (480, b)):
                        ok, rgb = video.read()
                        assert ok and rgb.shape == (564, 960, 3)
                        pixels[52:616, x : x + 480] = rgb[:, :480, ::-1]
                    pixels[52:616, 479:481] = [13, 26, 38]
                    proc.stdin.write(pixels.tobytes())
        finally:
            a.release()
            b.release()
            result = proc.wait()
        if result:
            raise RuntimeError(f"Comparison encoder returned {result}")
        video, audio = json.loads(
            sp.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
            )
        )["streams"]
        assert (
            int(video["nb_frames"]) == n
            and int(audio["channels"]) == 2
            and abs(float(video["duration"]) - float(audio["duration"])) < 0.03
        )
        path.replace(out)
    return sha256(out.read_bytes()).hexdigest()
