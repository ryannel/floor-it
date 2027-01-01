"""One uninterrupted two-pad input recording. Player one demonstrates the bench."""

from pathlib import Path
from hashlib import sha256
import json
import subprocess as sp
import sys
import tempfile

from record import take, capture, ROOT
from verify import BIN

rate = 30
frames = 960
dev = "--dev" in sys.argv
proof = "--preview" in sys.argv
step = 10 if proof else 1
scratch = ROOT / "target" / ("demonstration-dev" if dev else "demonstration")
scratch.mkdir(parents=True, exist_ok=True)
(scratch / "plan.json").write_text(
    json.dumps({"rate": rate, "frames": frames, "every": step})
)
# One code path for the proof sheets and the picture-by-picture production take.
steps = [dict(frame=0, pad=2)]
previous = None

# Drive the real analogue stick through shallow arcs. Account for the radial
# dead zone and travel stops in the same units as a pad. No camera override.
moves = [
    (37, 85, 0.43, 0.174),
    (181, 233, 1.05, 0.465),
    (237, 296, 2.638, 0.30),
    (311, 408, 0.477, 0.463),
    (419, 459, 1.04, 0.175),
    (499, 554, 2.496, 0.254),
    (563, 622, 0.691, 0.367),
    (655, 710, -0.442, 0.218),
    (805, 860, -1.12, 0.577),
    (875, 923, -0.637, 0.318),
]
pose = [0.919, 0.34]
arc_start = pose.copy()


def orbit(frame, axes):
    for first, last, yaw, pitch in moves:
        if first <= frame < last:
            if frame == first:
                arc_start[:] = pose
            u = (frame - first + 1) / (last - first)
            ease = u * u * (3.0 - 2.0 * u)
            travel = []
            for j, (end, speed) in enumerate(((yaw, 2.591), (pitch, 1.288))):
                delta = arc_start[j] + ease * (end - arc_start[j]) - pose[j]
                demand = delta * rate / speed
                travel.append(demand if abs(demand) > 0.118 else 0.0)
            length = (travel[0] ** 2 + travel[1] ** 2) ** 0.5
            if not length:
                return
            for j, key in enumerate(("LEFT_STICK_X", "LEFT_STICK_Y")):
                post = travel[j] / max(1.0, length)
                raw = post * (0.85 + 0.15 / min(1.0, length))
                if raw:
                    axes[key] = round(raw, 5)
                    pose[j] += post * (2.591 if j == 0 else 1.288) / rate
            return


for f in range(frames):
    buttons = []
    axes = {}
    orbit(f, axes)

    def button(start, end, name):
        if start <= f < end:
            buttons.append(name)

    def axis(start, end, name, value):
        if start <= f < end:
            axes[name] = value

    # Button. Open the garage. Lower the camera and move into the seat.
    axis(30, 34, "RIGHT_TRIGGER", 1.0)
    button(54, 91, "SOUTH")
    button(62, 84, "WEST")
    axis(103, 106, "LEFT_TRIGGER", 1.0)
    axis(118, 135, "LEFT_STICK_X", -0.619)
    axis(118, 132, "LEFT_STICK_Y", 0.272)
    button(109, 147, "SOUTH")
    axis(158, 161, "LEFT_TRIGGER", 1.0)

    # Van. Orbit the rocket and catch the brake lights.
    for start in [177, 306, 435, 606, 801]:
        button(start, start + 3, "RIGHT_SHOULDER")
    button(204, 292, "SOUTH")

    # Red Racer. Look over the open cockpit and around to the chrome grille.
    button(339, 412, "SOUTH")

    # Grape Stomper. Lift one front and one rear wheel.
    button(459, 574, "SOUTH")
    button(470, 500, "WEST")
    button(512, 516, "WEST")
    button(541, 557, "WEST")

    # Tangerine. Dusk, then deploy the pop-ups and change seats.
    button(628, 633, "RIGHT_STICK_CLICK")
    button(661, 664, "NORTH")
    button(685, 728, "SOUTH")
    axis(720, 723, "LEFT_TRIGGER", 1.0)
    axis(753, 756, "LEFT_TRIGGER", 1.0)
    button(766, 770, "RIGHT_STICK_CLICK")
    button(784, 787, "NORTH")

    # Top Dog. Spin the wheels, then pack it away.
    button(831, 897, "SOUTH")
    button(931, 934, "EAST")
    state = dict(buttons=buttons, axes=axes)
    if state != previous:
        steps.append(dict(frame=f, pad=1, **state))
        previous = state
(scratch / "pads.json").write_text(json.dumps({"steps": steps}, indent=2) + "\n")
with tempfile.TemporaryDirectory(prefix="garage-", dir=scratch) as tmp:
    folder = Path(tmp)
    audio = take(
        scratch,
        folder,
        frames // step,
        rate // step,
        "800x468" if proof else "1536x900",
    )
    trace = [
        json.loads(line)
        for line in (scratch / "readings.jsonl").read_text().splitlines()
    ]
    assert any("RIGHT_STICK_CLICK" in r.get("buttons", []) for r in trace)
    assert not any(r.get("buttons") for r in trace if r["pad"] == 2)
    if proof:
        for i in range(frames // step):
            (scratch / f"preview-{(i + 1) * step:04d}.png").write_bytes(
                (folder / f"{i:04d}.png").read_bytes()
            )
        print("Review frames in", scratch, flush=True)
    else:
        take_path = scratch / "demonstration.mp4"
        sp.run(
            [
                "ffmpeg",
                "-v",
                "warning",
                "-nostdin",
                "-y",
                "-framerate",
                str(rate),
                "-i",
                folder / "%04d.png",
                "-i",
                audio,
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                take_path,
            ],
            check=True,
        )
        tracks = json.loads(
            sp.check_output(
                ["ffprobe", "-v", "error", "-of", "json", "-show_streams", take_path]
            )
        )["streams"]
        video, sound = tracks
        assert int(video["nb_frames"]) == frames and sound["channels"] == 2
        assert abs(float(video["duration"]) - float(sound["duration"])) < 0.04
        name = "Floor It - Test bench.mp4"
        report = dict(
            movie=name,
            frames=frames,
            rate=rate,
            bytes=take_path.stat().st_size,
            sha256=sha256(take_path.read_bytes()).hexdigest(),
            app_sha256=sha256(BIN.read_bytes()).hexdigest(),
            pad_script=steps,
            proofs={},
        )
        for label, f in [
            ("button", 73),
            ("dashboard", 111),
            ("parcel", 221),
            ("comet", 404),
            ("grape", 489),
            ("tango", 678),
            ("frank", 840),
        ]:
            still = (folder / f"{f:04d}.png").read_bytes()
            destination = capture / "test-bench" / (label + ".png")
            destination.parent.mkdir(exist_ok=True)
            destination.write_bytes(still)
            report["proofs"][label] = dict(frame=f, sha256=sha256(still).hexdigest())
        (ROOT / "evidence/garage-film.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )
        take_path.replace(capture / name)
        print(name, frames, "frames", report["sha256"], flush=True)
