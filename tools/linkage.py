"""Panel names, normalized controls and the isolated four-second demonstration."""


def describe(p):
    return dict(
        key=p.key,
        name=p.name,
        pivot=p.hinge.pivot.tolist(),
        turns=[
            dict(axis=t.axis.tolist(), radians=t.travel, start=t.start, end=t.end)
            for t in p.hinge.turns
        ],
        ratio=getattr(p, "ratio", 0.0),
    )


def opening(t):
    x = min(1.0, max(0.0, (min(t, 4.0 - t) - 0.24) / 1.16))
    return x * x * (3 - 2 * x)
