"""Exercise true one-frame A taps and a single very long hold in two seats.

Fixed clock, not a throughput or controller latency test. Seats alternate
tapping and holding at the different display cadences. Leave time for a
completely empty meter to refill on the base rate with no assists.
"""

import json
import subprocess as sp
import sys
from hashlib import sha256

from drive_check import on_track
from verify import BIN, ROOT, check_signature

dev = "--dev" in sys.argv
folder = ROOT / "target" / ("cadence-dev" if dev else "cadence")
folder.mkdir(exist_ok=True, parents=True)


def drive(hz, tapper):
    script = []
    for pad in (1, 2):

        def push(frame, button="", length=1, seat=pad):
            script.append(
                {"frame": frame, "pad": seat, "buttons": [button] if button else []}
            )
            if button:
                script.append({"frame": frame + length, "pad": seat, "buttons": []})

        push(0)
        if pad == 1:
            push(1, "NORTH")
        push(round((0.2 * pad) * hz), "SOUTH")
        if pad == 1:
            push(round(0.75 * hz), "SOUTH")
        push(round(4.4 * hz), "WEST")
        push(round(4.55 * hz), "WEST")
        # Intentionally unaligned with the 120 Hz physics clock.
        start = round(4.9 * hz) + 1
        push(start, "SOUTH", 1 if tapper == pad else 14 * hz)
    script.sort(key=lambda row: (row["frame"], row["pad"]))
    padfile = folder / f"pads-{hz}.json"
    trace = folder / f"trace-{hz}.jsonl"
    pic = folder / f"race-{hz}.png"
    plan = folder / f"clock-{hz}.json"
    padfile.write_text(json.dumps({"steps": script}))
    plan.write_text(json.dumps({"rate": hz, "seconds": 19}))
    sp.run(
        [
            BIN,
            "--thrum-shot",
            pic,
            "--thrum-shot-size",
            "800x470",
            "--thrum-pad-script",
            padfile,
            "--thrum-pad-trace",
            trace,
            "--thrum-capture-plan",
            plan,
        ],
        check=True,
    )
    view = on_track(pic)
    signals = [json.loads(line) for line in trace.read_text().splitlines()]
    burst = []
    ready = []
    for pad in (1, 2):
        frames = [
            row["frame"]
            for row in signals
            if row["pad"] == pad
            and round(row.get("rumble", {}).get("strength", 0), 3) == 0.63
        ]
        assert len(frames) == 1 and 0 <= frames[0] - start <= 2, (
            hz,
            pad,
            frames,
            start,
        )
        assert any(
            row["pad"] == pad
            and row["frame"] == start
            and row.get("buttons") == ["SOUTH"]
            for row in signals
        )
        assert (
            sum(
                row["pad"] == pad and "WEST" in row.get("buttons", [])
                for row in signals
            )
            == 2
        )
        release = start + (1 if pad == tapper else 14 * hz)
        assert any(
            row["pad"] == pad and row["frame"] == release and row.get("buttons") == []
            for row in signals
        )
        refills = [
            row["frame"]
            for row in signals
            if row["pad"] == pad
            and round(row.get("rumble", {}).get("strength", 0), 3) == 0.166
        ]
        # A long hold is only meaningful if the meter is full again before release.
        assert len(refills) == 1 and frames[0] < refills[0] < start + 14 * hz, (
            hz,
            pad,
            refills,
        )
        ready.append(refills[0])
        burst.append(frames[0])
    print(
        f"{hz} Hz, P{tapper} taps for one frame, P{3 - tapper} holds for 14s, both press at {start}, burst cues {burst}",
        flush=True,
    )
    return {
        "hz": hz,
        "taps": tapper,
        "press": start,
        "cues": burst,
        "refill": ready,
        "hud": view,
        "frame": sha256(pic.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    check_signature()
    data = [drive(hz, 1 + i % 2) for i, hz in enumerate((20, 30, 60, 144))]
    out = folder if dev else ROOT / "evidence"
    (out / "cadence.json").write_text(
        json.dumps(
            {"app_sha256": sha256(BIN.read_bytes()).hexdigest(), "rates": data},
            indent=2,
        )
        + "\n"
    )
