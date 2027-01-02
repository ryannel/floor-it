"""Sewn toys and the much larger creature that thinks they're hers."""

from bear import teddy
from marmalade import kitten, paw
from paths import WAYS
from shop import Assembly, part, rot_y, save


if __name__ == "__main__":
    save(paw(), "moving", "paw")
    a = Assembly("Snoozing kitten")
    w = WAYS[0]
    part(a, kitten, w.point(w.cat, 4.0), w.frame(w.cat, 4.0))
    save(a, "places", "marmalade")
    a = Assembly("Teddy")
    part(a, teddy, (19.087, 0.0, -46.41), rot_y(-0.449) * 0.85)
    save(a, "places", "teddy")
