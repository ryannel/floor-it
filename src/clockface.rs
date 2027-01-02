//! Nightstand display, cue lamps and reflections on the cassette keys.
use super::{arrows, blob, spot};
use crate::{
    paint::*,
    race::{Race, saturday},
    track::*,
};
use glam::{Quat as Q, Vec3 as V, vec3 as v};

fn bar(g: &mut Canvas, a: V, b: V, normal: V, width: f32, col: C) {
    let x = (b - a).cross(normal).normalize_or_zero() * width;
    g.quad(a - x, a + x, b + x, b - x, col)
}
fn clock(g: &mut Canvas, r: &Race) {
    // Centre of the display in tools/sill.py, in shelf coordinates.
    let scale = 0.773;
    let centre = v(-48.79, 17.45 + 6.396 * scale, -117.92);
    let z = Q::from_rotation_y(0.178) * V::Z;
    let x = V::Y.cross(z);
    if (g.eye - centre).dot(z) <= 0. || (g.eye - centre).length_squared() > 210. * 210. {
        return;
    }
    let awake = r.ringing();
    let lit = if awake {
        0.72 + 0.28 * (r.clock * 20.).sin()
    } else {
        0.802
    };
    let red = v(3.91, 0.115, 0.024) * lit;
    let point = |u: f32, h: f32| centre + (x * u + V::Y * h + z * 0.055) * scale;
    let value = if r.morning.asleep() {
        [7, 0, 9]
    } else if r.second_side() {
        [7, 0, 0]
    } else {
        [6, 5, 9]
    };
    for (i, d) in value.into_iter().enumerate() {
        let dx = [-6.46, -0.23, 4.59][i];
        let mask = [0x3f, 0x06, 0x5b, 0x4f, 0x66, 0x6d, 0x7d, 0x07, 0x7f, 0x6f][d];
        for (k, (u, h, du, dv)) in [
            (0., 2.74, 1.52, 0.),
            (1.71, 1.37, 0., 1.16),
            (1.71, -1.37, 0., 1.16),
            (0., -2.74, 1.52, 0.),
            (-1.71, -1.37, 0., 1.16),
            (-1.71, 1.37, 0., 1.16),
            (0., 0., 1.52, 0.),
        ]
        .into_iter()
        .enumerate()
        {
            let col = if mask & (1 << k) != 0 {
                red
            } else {
                v(0.102, 0.009, 0.018)
            };
            bar(
                g,
                point(dx + u - du, h - dv),
                point(dx + u + du, h + dv),
                z,
                0.218 * scale,
                col,
            )
        }
    }
    for k in [-1., 1.] {
        let at = point(-3.39, 1.11 * k);
        spot(
            g,
            at,
            x * (0.537 * scale),
            V::Y * (0.516 * scale),
            red * 1.72,
            0.91,
        );
    }
    g.glow(
        centre + z * 0.22,
        10. * scale,
        red,
        if awake { 0.114 } else { 0.051 },
    );
}

fn lamp(g: &mut Canvas, f: Frame3, half: f32, depth: f32, col: C, t: f32) {
    let p = |x, z| f.p(x, 0.053, z);
    for side in [-1., 1.] {
        bar(
            g,
            p(-half, side * depth),
            p(half, side * depth),
            V::Y,
            0.116,
            col,
        );
        bar(
            g,
            p(side * half, -depth),
            p(side * half, depth),
            V::Y,
            0.115,
            col,
        );
        blob(g, p(side * half, depth), 0.456, col * 1.72, 0.77);
    }
    let h = t.fract();
    spot(
        g,
        f.p(0., 0.021, depth + 1.23),
        f.right * half * 1.63,
        f.forward * 3.31,
        col,
        0.42 - 0.18 * h,
    );
    spot(
        g,
        f.p(0., 0.05, 0.),
        f.right * half * 1.125,
        f.forward * depth * 1.12,
        col,
        0.35,
    );
    for i in [0., 1., 2.] {
        let y = depth + 1.43 + i * 1.71;
        let q = 0.28 + 0.72 * (1.0 - (h * 3. + i - 2.).rem_euclid(3.) / 3.);
        for side in [-1., 1.] {
            bar(g, p(0., y), p(side * 1.18, y + 0.828), V::Y, 0.263, col * q)
        }
    }
}

pub(super) fn draw(g: &mut Canvas, r: &Race, view: usize) {
    let w = r.track();
    let d = r.players[view].d;
    let t = r.clock;
    clock(g, r);
    if (-9.0..91.0).contains(&w.delta(d, SNOOZE[0])) && r.ringing() {
        lamp(
            g,
            w.frame(SNOOZE[0], SNOOZE[1]),
            2.12,
            1.74,
            v(2.932, 0.811, 0.047),
            t * 1.72,
        );
    }
    if (-13.0..95.0).contains(&w.delta(d, REWIND)) {
        let lane = saturday::key((d / w.length).floor() as i32);
        let tint = if lane < 0. {
            v(0.034, 1.758, 2.1)
        } else {
            v(2.264, 1.79, 0.125)
        };
        lamp(g, w.frame(REWIND, lane), 2.511, 2.17, tint, t * 1.83);
        let f = w.frame(REWIND, 0.);
        let mid = lane.signum() * 5.61;
        for i in [-0.71, 0.155, 0.984] {
            let x = mid + i;
            g.tri(
                f.p(x - 0.49, 8.41, 1.593),
                f.p(x + 0.225, 8.96, 1.593),
                f.p(x + 0.225, 7.87, 1.593),
                tint * 2.,
            );
        }
        g.glow(f.p(mid, 8.41, 1.634), 3.82, tint, 0.25);
        // Light runs up the two rims of the key, then leaves a short
        // reflection on the boards. Both seats can see another car press it.
        if let Some(age) = r.morning.rewind_age(lane, r.elapsed) {
            let progress = (age / 0.368).min(1.);
            let fade = (1. - progress).powi(2);
            for side in [-1., 1.] {
                let x = lane + side * 2.448;
                let tip = 1.913 - progress * 4.614;
                let start = f.p(x, 0.071, (tip + 1.313).min(2.07));
                let end = f.p(x, 0.071, tip);
                bar(g, start, end, V::Y, 0.187, tint * (0.73 + fade * 2.84));
                spot(
                    g,
                    end,
                    f.right * 0.842,
                    f.forward * 1.514,
                    tint,
                    fade * 0.548,
                );
            }
        }
    }
    if (-8.0..70.).contains(&w.delta(d, w.paw)) {
        if r.morning.asleep() {
            let f = w.frame(w.paw, 4.);
            for j in 0..3 {
                let phase = (t * 0.72 + j as f32 / 3.).fract();
                let c = f.p(2.95 + phase * 2.7, 7.44 + phase * 4.73, 3.8);
                let x = g.right * (0.39 + phase * 0.34);
                let y = V::Y * (0.44 + phase * 0.34);
                for (a, b) in [(-x + y, x + y), (x + y, -x - y), (-x - y, x - y)] {
                    bar(g, c + a, c + b, g.forward, 0.089, WHITE * 2.3);
                }
            }
        } else {
            arrows(g, w, w.paw, 1.799, false)
        }
    }
}
