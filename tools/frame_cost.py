"""Summarise native Thrum frames. GPU counters can overlap, so they are not added."""

import argparse
import gzip
import json
from pathlib import Path
import statistics

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument("--out", type=Path)
args = parser.parse_args()
# The launcher can close the process during its last write. Only a partial
# record after the measured interval is safe to ignore. Fail on any other damage.
log = args.folder / "samples.jsonl"
if log.is_file():
    raw = log.read_bytes()
else:
    with gzip.open(log.with_suffix(".jsonl.gz"), "rb") as stream:
        raw = stream.read()
lines = raw.splitlines()
samples = []
incomplete = False
for i, line in enumerate(lines):
    try:
        samples.append(json.loads(line))
    except ValueError:
        if (
            i != len(lines) - 1
            or raw.endswith(b"\n")
            or not samples
            or samples[-1]["elapsed"] < 38
        ):
            raise
        incomplete = True
if not samples or samples[0]["elapsed"] > 4 or samples[-1]["elapsed"] < 38:
    raise ValueError("the profile does not span seconds 4 through 38")
frames = {
    row["submission"]: row for s in samples for row in s["frames"] if row.get("gpu")
}
presented = [time for sample in samples for time in sample["presents"]]
# Match the race-only interval in the window check. Empty profile brackets
# on cold start and the finished standings otherwise distort both counters.
measured = [sample for sample in samples if 4 <= sample["elapsed"] < 38]
first, last = measured[0], measured[-1]
duration = last["elapsed"] - first["elapsed"]
data = [
    (i, frame) for i, frame in sorted(frames.items()) if 240 <= frame["tick"] < 2280
]


def summary(values):
    values = sorted(values)
    return dict(
        n=len(values),
        p50=round(statistics.median(values), 3),
        p95=round(values[int(len(values) * 0.95)], 3),
    )


gpu = {}
for i, frame in data:
    for label, ms in frame["gpu"]:
        gpu.setdefault(label, []).append(ms)
batches = {}
timings = sorted([(k, summary(v)) for k, v in gpu.items()], key=lambda p: -p[1]["p50"])
for i in range(5, 38, 5):
    rows = [f for _, f in data if 60 * i <= f["tick"] < 60 * (i + 5)]
    if not rows:
        continue
    cpu = summary([r["render_us"] / 1e3 for r in rows])["p50"]
    counts = [r["uploaded_bytes"] for r in rows]
    print(i, len(rows), cpu, int(statistics.median(counts)))
    batches[i] = dict(
        rows=len(rows),
        median_render_ms=cpu,
        median_upload_bytes=int(statistics.median(counts)),
    )
result = dict(
    source=args.folder.name,
    incomplete_final_write_after_measurement=incomplete,
    frames=len(data),
    seconds=round(duration, 3),
    per_second={
        key: round((last[key] - first[key]) / duration, 2)
        for key in (
            "display_link_callbacks",
            "render_callbacks",
            "drawable_acquisitions",
            "present_calls",
        )
    },
    present=summary(
        [(v - u) * 1000 for u, v in zip(presented, presented[1:]) if 4 < v < 38]
    ),
    cpu_ms={
        k[:-3]: summary([f[k] / 1e3 for _, f in data])
        for k in ["tick_us", "encode_us", "extract_us", "upload_us", "render_us"]
    },
    gpu_overlapping_ms=dict(timings),
    intervals=batches,
)
if args.out:
    args.out.write_text(json.dumps(result, indent=2) + "\n")
print(result["cpu_ms"])
print(result["present"])
for k, v in timings[:20]:
    print(k, v["p50"], v["p95"], v["n"])
