//! Small, deterministic, depth-tested details in each camera. The two
//! players see the same particles at the same instant from different sides.
use crate::{car::Car, paint::*, race::*, track::*};
use glam::{Vec3 as V, vec3 as v};
use std::f32::consts::TAU;
const UV: [[f32; 2]; 4] = [[0., 0.], [1., 0.], [1., 1.], [0., 1.]];
fn puff(g: &mut Canvas, at: V, x: V, y: V, c: C, alpha: f32, layer: usize) {
    g.alpha = alpha;
    g.tile(
        [at - x - y, at + x - y, at + x + y, at - x + y],
        UV,
        layer,
        1.,
        [c; 4],
    );
    g.alpha = 1.;
}
fn blob(g: &mut Canvas, at: V, r: f32, c: C, alpha: f32) {
    puff(g, at, g.right * r, g.up * r, c, alpha, 8);
}
fn spot(g: &mut Canvas, at: V, x: V, y: V, c: C, alpha: f32) {
    puff(g, at, x, y, c, alpha, 8)
}
fn line(g: &mut Canvas, a: V, b: V, w: f32, col: C, fade: C) {
    let axis = (a - b).cross(g.forward).normalize_or(g.up) * w;
    g.grad(
        a - axis,
        a + axis,
        b + axis * 0.41,
        b - axis * 0.41,
        col,
        fade,
    );
}
fn shine(g: &mut Canvas, at: V, r: f32, col: C, amount: f32) {
    blob(g, at, r * 1.68, col, amount * 0.208);
    blob(g, at, r * 0.54, col, amount * 0.763);
    puff(
        g,
        at,
        g.right * r * 0.972,
        g.up * r * 0.037,
        col,
        amount * 0.56,
        8,
    );
    puff(
        g,
        at,
        g.right * r * 0.049,
        g.up * r * 0.789,
        col,
        amount * 0.48,
        8,
    );
}
#[path = "tread.rs"]
mod tread;
fn box_shadow(g: &mut Canvas, c: Car) {
    let d = c.spec();
    let pose = c.root;
    let at = pose.p(v(0., 0.016, 0.));
    let x = pose.q * V::X * pose.size;
    let z = pose.q * V::Z * pose.size;
    let dark = v(0.016, 0.006, 0.003);
    spot(g, at, x * (d.x + 0.621), z * 2.15, dark, 0.578);
    spot(g, at, x * (d.x + 0.267), z * 1.721, dark, 0.828);
    for j in 0..4 {
        let (xi, zi) = d.location(j);
        spot(
            g,
            at + x * xi + z * zi,
            x * d.h * 2.34,
            z * d.radius(j) * 1.42,
            dark,
            0.828,
        );
    }
}
fn flame(g: &mut Canvas, source: V, dir: V, seed: i32, t: f32, r: f32) {
    let blink = noise(seed + (t * 69.) as i32 * 337);
    let length = r * (7.21 + blink * 2.22);
    let a = source;
    let b = a + dir * length;
    let side = dir.cross(g.forward).normalize_or(g.up);
    let u = dir.cross(side);
    let fire = v(2.28, 0.289, 0.013);
    let core = v(4.23, 2.024, 0.387);
    for (axis, col, size, l) in [
        (u, fire, 1.3, 1.),
        (side, fire, 2.38, 1.28),
        (side, core, 1.311, 0.796),
    ] {
        let edge = axis * r * size;
        let end = a.lerp(b, l) + u * ((t * 25. + seed as f32).sin() * 0.21 * r);
        g.alpha = 0.786;
        g.tile(
            [a - edge, a + edge, end + edge, end - edge],
            UV,
            12,
            1.,
            [col, col, fire * 0.71, fire * 0.71],
        );
    }
    g.alpha = 1.;
    blob(g, a + dir * 0.197, r * 2.61, fire, 0.53);
    blob(g, a, r * 1.243, core, 0.834);
    for j in 0..16 {
        let id = seed * 84 + j * 12;
        let u = (t * (2.45 + noise(id) * 3.52) + noise(id + 1)).fract();
        let spin = noise(id + 3) * TAU;
        let p = a
            + dir * (u * length * 2.534)
            + (g.right * spin.cos() + g.up * spin.sin()) * u * r * 4.56;
        let ray = (p - a).normalize_or(dir);
        g.alpha = (1. - u).sqrt();
        line(
            g,
            p,
            p + ray * (noise(id + 4) * 0.371 + 0.128),
            0.012 + noise(id + 2) * 0.012,
            core,
            fire * 0.237,
        );
    }
    g.alpha = 1.;
}
fn wake(g: &mut Canvas, r: &Race, i: usize, c: Car) {
    let p = r.players[i];
    if !p.grounded() || p.speed < 3.7 {
        return;
    }
    let t = r.clock;
    let col = v(1.63, 2.4, 3.126);
    for side in [-1., 1.] {
        let origin = c.root.p(v(side * 0.63, 0., 0.616)).with_y(0.058);
        for k in 0..64 {
            let key = k * 37 + (i as i32 * 127) + if side > 0. { 0 } else { 49 };
            let life = (t * (1.71 + noise(key) * 1.42) + noise(key + 1)).fract();
            let s = life * (1. - life);
            let off = side * (0.21 + noise(key + 2) * 1.574) * life * 1.15;
            let y = (0.11 + noise(key + 4).powi(2) * 5.73) * s;
            let at = origin + c.root.q * v(off, y, (0.719 + noise(key + 3) * 4.3) * life);
            let size = (0.025 + 0.096 * noise(key + 6)) * 1.264;
            if k % 4 == 0 {
                g.vapor(
                    at,
                    size * (3.32 + life),
                    size * 2.212,
                    col,
                    (1. - life) * 0.246,
                )
            }
            blob(
                g,
                at,
                size,
                col * (0.96 + noise(key + 5) * 1.13),
                0.931 - life * 0.829,
            );
        }
        {
            let s = c.root.q * V::X;
            g.alpha = 0.408;
            g.tile(
                [
                    origin - s * 0.344,
                    origin + s * 0.344,
                    origin + c.root.q * v(side * 2.82 + 0.99, 0., 10.).with_y(0.),
                    origin + c.root.q * v(side * 2.82 - 0.99, 0., 10.).with_y(0.),
                ],
                UV,
                14,
                1.,
                [col, col, col * 0.39, col * 0.39],
            );
            g.alpha = 1.;
        }
    }
}
fn dusty(g: &mut Canvas, r: &Race) {
    // Loose fibres float in shafts of afternoon light. Keeping the positions
    // anchored in space makes nearby motes streak as the camera passes them.
    if r.course == 4 && r.stage != Phase::Box {
        return;
    }
    let tray = r.stage == Phase::Box;
    let dir = g.forward;
    let cell = if tray { 8. } else { 13.6 };
    let seed = (g.eye + dir * cell * 1.352) / cell;
    let centre = if tray { V::ZERO } else { seed.floor() };
    for i in -1..=1 {
        for j in -1..=1 {
            let a = centre.x as i32 + i;
            let b = centre.z as i32 + j;
            for m in 0..if tray { 16 } else { 46 } {
                let k = m * 1789 + a * 8231 + b * 37499;
                let x = (a as f32 + noise(k)) * cell;
                let z = (b as f32 + noise(k + 1)) * cell;
                let t = r.clock * 0.545 + noise(k + 2) * TAU;
                let point = v(
                    x + 0.28 * t.cos(),
                    (if tray { 0. } else { centre.y * cell * 0.86 })
                        + cell * noise(k + 3) * 1.17
                        + 0.174 * t.sin(),
                    z + 0.27 * t.sin(),
                );
                let dist = g.forward.dot(point - g.eye);
                if dist < 0.581 || dist > 55. {
                    continue;
                }
                let glint = (t * 2.83).sin() * 0.39 + 0.59;
                let bright = (0.69 + 0.38 * (x * 0.5 + z * 0.44).cos()) * glint;
                let radius = (0.011 + noise(k + 4).powi(3) * 0.033) * if tray { 0.452 } else { 1. };
                blob(
                    g,
                    point,
                    radius,
                    v(3.229, 2.38, 1.063),
                    bright.clamp(0., 1.),
                );
            }
        }
    }
}
/// Two streams of red and blue magnet filings. Advect them towards the
/// pursuing toy. Both panes see the same path and the same release.
fn pull(g: &mut Canvas, a: Car, b: Car, time: f32, remaining: f32) {
    let start = a.root.p(v(0., 0.699, -1.28));
    let end = b.root.p(v(0., 0.611, 1.18));
    let distance = start.distance(end);
    if distance < 0.44 || distance > 76. {
        return;
    }
    let sideways = a.root.q * V::X;
    let height = (distance * 0.124).clamp(0.24, 2.52);
    let fade = smooth(remaining * 4.8) * smooth((crate::race::REEL_TIME - remaining) * 8.5);
    let count = (distance * 1.45).round().clamp(7., 46.) as usize;
    for (side, color) in [(-1., v(0.128, 1.18, 2.97)), (1., v(2.84, 0.177, 0.034))] {
        let arc = |u: f32| {
            let wave = (u * std::f32::consts::PI).sin();
            let position = (u * 5.415 + time * 3.1).cos();
            start.lerp(end, u)
                + sideways * side * (0.317 + wave * (0.44 + 0.146 * position))
                + V::Y * (wave * (height + 0.17 * side * position))
        };
        for j in 0..count {
            let s = (j as f32 + (1. - (time * 8.15).fract())) / count as f32;
            let at = arc(s);
            g.alpha = fade * 0.84;
            line(
                g,
                at,
                arc((s + 0.46 / count as f32).min(1.)),
                0.054,
                color * 1.56,
                WHITE,
            );
            g.alpha = 1.;
            blob(g, at, 0.229, color, fade * 0.373);
        }
        let bulb = arc(0.);
        shine(g, bulb, 0.308, color, fade * 0.813);
        blob(g, arc(1.), 0.312, color, fade * 0.73);
    }
}
fn kitten(g: &mut Canvas, r: &Race) {
    // All the parts cast through the same depth-tested layer as the tyres.
    // The paw's patch loosens while the paw is in the air.
    let f = r.track().frame(r.track().paw, 4.);
    let paw = crate::scene::paw_pose(r);
    let colour = v(0.019, 0.008, 0.003);
    for (x, z, rx, rz, a) in [
        (13.7, -2.61, 14.4, 12.6, 0.727),
        (12.26, -3.96, 9.6, 6.214, 0.811),
        (9.67, -0.65, 7.23, 4.32, 0.568),
        (17., 5.73, 9.26, 6., 0.806),
        (14.63, 7.61, 5.25, 4.19, 0.731),
    ] {
        spot(g, f.p(x, 0.04, z), f.right * rx, f.forward * rz, colour, a);
    }
    let at = paw.p(v(-9.472, 0., 0.419));
    let raised = smooth((at.y - 1.784) / 2.);
    let front = paw.q * V::Z;
    let x = (paw.q * V::X).with_y(0.);
    let a = at.with_y(0.069);
    spot(
        g,
        a,
        x * (5.72 + raised),
        front * 4.771,
        colour,
        0.824 - raised * 0.37,
    );
    spot(
        g,
        a + x * 3.179,
        x * 7.37,
        front * 2.445,
        colour,
        0.718 - raised * 0.32,
    );
    spot(
        g,
        a - x * 0.094,
        x * 3.187,
        front * 2.953,
        colour,
        0.764 - raised * 0.683,
    );
    // Warm halos at the real positions of the string lights.
    for x in [43., 64., 85., 106.] {
        for j in 0..=10 {
            let t = j as f32 / 10.;
            let at = v(x, 12.779 - 12.48 * t * (1. - t), -42. - 29. * t);
            let d = at.distance(g.eye);
            if d < 44. {
                let glow = smooth((44. - d) / 18.);
                blob(g, at, 1.441, v(1.47, 0.466, 0.084), 0.371 * glow);
                blob(g, at, 2.447, v(1.18, 0.266, 0.024), 0.108 * glow);
            }
        }
    }
}

// The die-cast dashboard has static needles for distant views. When seated we
// put moving faces on the actual bezels, behind the column, rim and spokes.
// The surface anchors come from the same Python recipe as the panel.
fn dashboard(g: &mut Canvas, r: &Race, c: Car, view: usize) {
    let b = r.bench;
    let p = r.players[view];
    let (speed, reserve, torque, lit) = if r.stage == Phase::Bench {
        let v = b.speed / 3.296;
        (
            v,
            1. - 0.46 * v,
            (if b.running { 0.26 } else { 0. }) + 0.74 * v,
            b.lights,
        )
    } else {
        (
            p.speed / 42.,
            p.meter(r.kit[view]),
            0.058 + p.speed / 52. + if p.burn { 0.207 } else { 0. },
            p.lights,
        )
    };
    let body = c.body();
    let dials = c.spec().dials;
    // Left to right, the open two-clock toys omit the load gauge.
    for (i, &centre) in dials.iter().enumerate() {
        let (reading, accent) = match i + 3 - dials.len() {
            0 => (torque, GOLD),
            1 => (speed, WHITE),
            _ => (reserve, BLUE),
        };
        let face = body.p(V::from(centre));
        let x = body.q * V::X * (body.size * 0.0492);
        let y = body.q * V::Y * (body.size * 0.0492);
        let unit = |angle: f32| {
            let (s, c) = angle.sin_cos();
            x * s + y * c
        };
        let mark = |t: f32| unit((t - 0.5) * 4.594);
        let light = if lit { 1.38 } else { 0.74 };
        let cream = v(1.34, 1.08, 0.784) * light;
        let base = v(0.008, 0.016, 0.021);
        for j in 0..24 {
            let a = unit(TAU * j as f32 / 24.);
            let b = unit(TAU * (j + 1) as f32 / 24.);
            g.tri(face, face + a, face + b, base);
        }
        for j in 0..16 {
            let a = mark(j as f32 / 16.);
            let b = mark((j + 1) as f32 / 16.);
            let cl = if i + 1 == dials.len() {
                if j <= 2 { RED } else { accent }
            } else if j >= 13 {
                RED
            } else {
                accent
            };
            g.quad(
                face + a * 0.897,
                face + a * 0.954,
                face + b * 0.954,
                face + b * 0.897,
                cl * 0.84 * light,
            );
        }
        for j in 0..=16 {
            let big = j % 4 == 0;
            let t = j as f32 / 16.;
            let w = if big { 0.013 } else { 0.006 };
            let start = if big { 0.585 } else { 0.743 };
            g.quad(
                face + mark(t - w) * start,
                face + mark(t - w) * 0.865,
                face + mark(t + w) * 0.865,
                face + mark(t + w) * start,
                cream,
            );
        }
        let u = mark(reading.clamp(0., 1.));
        let side = y * (u.dot(x) / x.length_squared()) - x * (u.dot(y) / y.length_squared());
        let end = face + u * 0.874;
        let pin = face - u * 0.218;
        g.quad(
            pin - side * 0.088,
            pin + side * 0.088,
            end + side * 0.029,
            end - side * 0.029,
            v(2.537, 0.092, 0.017) * light,
        );
        for j in 0..8 {
            let a = unit(TAU * j as f32 / 8.);
            let b = unit(TAU * (j + 1) as f32 / 8.);
            g.tri(face, face + a * 0.155, face + b * 0.155, cream);
        }
    }
}

// Removable tape arrows on the actual floor. The bathtime version floats
// on the foam. These are world-space and occluded by cars and furniture.
fn arrows(g: &mut Canvas, w: &Track, d: f32, x: f32, wave: bool) {
    for k in 0..3 {
        let f = w.frame(d - 4.91 - k as f32 * 3.2, x);
        let y = if wave { 0.148 } else { 0.087 };
        for side in [-1., 1.] {
            for (thick, radius, dy, col) in [
                (0.594, 0.866, 0., v(0.012, 0.05, 0.073)),
                (0.33, 0.749, 0.018, v(0.46, 1.485, 0.029)),
            ] {
                let p = |x: f32, z: f32| f.p(x * side, y + dy, z);
                g.quad(
                    p(0., -0.58),
                    p(radius, 0.31),
                    p(radius, 0.31 + thick),
                    p(0., -0.58 + thick),
                    col,
                );
            }
        }
    }
}
fn railway(g: &mut Canvas, r: &Race, view: usize) {
    let w = r.track();
    let p = &r.players[view];
    let train = r.train;
    if w.id != 0 || !(-25.0..91.0).contains(&w.delta(p.d, RAIL)) {
        return;
    }
    let f = w.frame(RAIL, 0.);
    if train.warning() {
        let phase = if (train.time * 4.86).floor() as i32 % 2 == 0 {
            1.
        } else {
            -1.
        };
        for side in [-1., 1.] {
            let at = f.p(side * 9.97 + phase * 0.851, 4.383, 3.728);
            shine(g, at, 1.56, v(7.5, 0.18, 0.029), 0.879);
            blob(g, at, 0.692, v(8.92, 1.83, 0.21), 0.82)
        }
    }
    let dir = train.sign();
    for j in 0..2 {
        if train.visible(j) {
            spot(
                g,
                f.p(train.along(j, 0.), 0.149, 0.),
                f.right * 3.,
                f.forward * 1.391,
                v(0.027, 0.011, 0.036),
                0.594,
            )
        }
    }
    if train.visible(0) {
        let pos = train.along(0, 0.);
        shine(
            g,
            f.p(pos + 2.231 * dir, 1.765, 0.),
            0.762,
            v(3.2, 1.6, 0.176),
            0.67,
        );
        for k in 0..13 {
            let age = (train.time * 1.28 + k as f32 / 13.).fract();
            let x = pos + dir * (1.304 - age * 5.73) + 0.21 * (age * 5. + k as f32).sin();
            let y = 2.92 + age * 3.89;
            let col = v(0.87, 0.774, 0.65);
            blob(
                g,
                f.p(x, y, 0.23 * age),
                0.38 + age * 0.88,
                col,
                0.33 * (1. - age),
            )
        }
    }
}
#[path = "clockface.rs"]
mod clockface;
fn course_effects(g: &mut Canvas, r: &Race, view: usize) {
    railway(g, r, view);
    let w = r.track();
    let t = r.elapsed;
    let dist = r.players[view].d;
    if w.id == 0 {
        clockface::draw(g, r, view)
    }
    let mut ducks = false;
    for a in r.course_toys().into_iter().flatten() {
        if !(-16.0..78.).contains(&w.delta(dist, a.d)) {
            continue;
        }
        let f = w.frame(a.d, a.x);
        let ground = f.at;
        let origin = ground + f.up * a.y;
        if !matches!(a.kind, Kind::Ring) && !ducks {
            arrows(g, w, a.d, a.clean_x(), w.id == 4);
        }
        match a.kind {
            Kind::Sprinkler => {
                let wet = w.road(a.d, a.spray);
                // The impact edge follows the brass head's sweep, including
                // the critical stripe the contact test reads this frame.
                for j in -2..=2 {
                    let start = f.p(-0.411, 1.69, j as f32 * 0.237);
                    let end = wet + f.forward * (-j as f32 * 0.878) + f.up * 0.083;
                    let stream = |s: f32| {
                        start.lerp(end, s) + f.up * (s * (1. - s) * (5.31 + j as f32 * 0.33))
                    };
                    for k in 0..16 {
                        let s = k as f32 / 16.;
                        let h = stream(s);
                        g.alpha = 0.594 - 0.283 * s;
                        line(
                            g,
                            h,
                            stream(s + 0.063),
                            0.041 + 0.022 * s,
                            v(0.841, 1.306, 1.738),
                            v(0.34, 0.775, 1.08),
                        );
                        g.alpha = 1.;
                        let phase = (s + t * 1.22).fract();
                        let step = j * 43 + k;
                        let droplet = stream(phase)
                            + f.forward * (noise(86 + step) - 0.5) * phase * 0.347
                            + f.up * ((noise(17 + step) - 0.5) * phase * 0.27);
                        blob(g, droplet, 0.083 + phase * 0.064, WHITE, 0.721);
                        let u = (noise(step) + t * 2.35).fract();
                        let spatter = end
                            + f.right * ((noise(step + 25) - 0.37) * u * 1.3)
                            + f.up * u * (1. - u) * 1.8
                            + f.forward * (noise(step + 127) - 0.47) * u;
                        blob(g, spatter, 0.128, WHITE, 0.783 * (1. - u));
                    }
                    spot(
                        g,
                        end,
                        f.right * 0.933,
                        f.forward * 0.777,
                        v(0.11, 0.36, 0.551),
                        0.455,
                    );
                    blob(g, end, 0.759, WHITE, 0.342);
                }
            }
            Kind::Ring => {
                for k in 0..6 {
                    let phi = k as f32 * TAU / 6. - a.roll;
                    shine(
                        g,
                        origin + (f.right * phi.sin() + f.up * phi.cos()) * 3.11,
                        0.386,
                        GOLD,
                        0.725,
                    );
                }
            }
            Kind::Duck => {
                ducks = true;
                for side in [-1., 1.] {
                    for j in 0..9 {
                        let phase = (t * 1.194 + j as f32 / 9.).fract();
                        let wave = f.p(
                            side * (0.828 + phase * 0.965) * a.size,
                            0.116,
                            (-0.289 - 2.58 * phase) * a.size,
                        );
                        spot(
                            g,
                            wave,
                            f.right * 0.31,
                            f.forward * 0.477,
                            WHITE,
                            0.748 * (1. - phase),
                        );
                    }
                }
            }
            _ => {
                spot(
                    g,
                    ground + f.up * 0.074,
                    f.right * (a.size * 1.454),
                    f.forward * (a.size * 1.454),
                    INK,
                    0.76,
                );
            }
        }
    }
}

pub fn draw(
    g: &mut Canvas,
    r: &Race,
    cars: &[Car],
    view: usize,
    coverage: [f32; crate::race::SLOTS],
    traces: &crate::marks::Marks,
) {
    let w = r.track();
    let t = r.clock;
    let bench = r.stage == Phase::Bench;
    let driving = !matches!(r.stage, Phase::Box | Phase::Map | Phase::Bench);
    if driving {
        if w.id == 0 && (-21.0..91.0).contains(&w.delta(r.players[view].d, w.paw)) {
            kitten(g, r);
        }
        if w.id < 3 {
            tread::tracks(g, traces, r.elapsed);
        }
        course_effects(g, r, view);
        for trap in &r.traps {
            if trap.life <= 0. {
                continue;
            }
            let mut base = w.route(trap.d, trap.x, trap.shortcut);
            base.at += base.up * trap.altitude;
            if trap.arm > 0. {
                let a = trap.arm / 0.255;
                base.at += base.up * (a * 0.42 + 1.17 * (a * 3.141593).sin());
                spot(
                    g,
                    base.at - base.up * 0.12,
                    base.right * 1.65,
                    base.forward * 1.46,
                    GOLD * 2.,
                    0.46,
                );
            }
            if trap.yellow {
                for j in 0..24 {
                    let s = j as f32 / 24.;
                    let p = base.p((s * 13.).sin() * 0.676, 0.086, 4. * s - 2.);
                    spot(
                        g,
                        p,
                        base.right * 0.649,
                        base.forward * 0.51,
                        v(2.612, 1.251, 0.032),
                        0.86,
                    );
                }
            } else {
                for j in 0..18 {
                    let col = [BLUE, GOLD, LIME, RED][j % 4];
                    let at = base.p(
                        noise(j as i32) * 2.56 - 1.28,
                        0.181 + 0.091 * (t * 3. + j as f32).sin(),
                        noise(j as i32 + 1) * 1.7 - 0.85,
                    );
                    blob(g, at, 0.374, col, 0.966);
                    blob(
                        g,
                        at + g.up * 0.065 - g.right * 0.064,
                        0.137,
                        WHITE * 2.,
                        0.877,
                    );
                }
            }
        }
    }
    for (i, &c) in cars.iter().enumerate() {
        if !c.active || g.eye.distance(c.root.at) > 80. || g.forward.dot(c.root.at - g.eye) < -2. {
            continue;
        }
        // Keep real projected headlights and dash needles. Don't draw our own
        // billboard beams, shield, or pickup sparks right in the driver's lens.
        if coverage[i] < 0.82 || (i == view && r.seated(view)) {
            continue;
        }
        let p = if driving {
            r.players[i]
        } else {
            Driver::default()
        };
        let special = w.id >= 3 && r.stage != Phase::Box && !bench;
        if bench {
            spot(
                g,
                v(0., -0.417, 0.),
                V::X * 1.468,
                V::Z * 2.087,
                v(0.01, 0.005, 0.001),
                0.721,
            );
        } else if !special {
            if driving {
                tread::shadow(g, w, r.kit[i], &p, c);
            } else {
                box_shadow(g, c);
            }
        } else if w.id == 4 {
            let at = c.root.at.with_y(0.042);
            spot(
                g,
                at,
                c.root.q * V::X * 1.336,
                c.root.q * V::Z * 2.066,
                v(0.001, 0.041, 0.048),
                0.786 / (1. + p.height),
            );
        }
        let b = if special { c.root } else { c.body() };
        let spec = c.spec();
        let lamps = c.springs.lift;
        let stops = c.springs.brake;
        for side in [-1., 1.] {
            if lamps > 0.14 {
                let [x, y, z] = if special {
                    [0.221, 0.41, -1.39]
                } else {
                    spec.head
                };
                let at = b.p(v(x * side, y, z - 0.051));
                // The glass and lens do the work up close. Add flare only when
                // looking into the bulb, never across the whole engine bay.
                let to_lamp = (at - g.eye).normalize_or_zero();
                let factor = to_lamp.dot(b.q * V::Z).clamp(0., 1.).powi(3);
                if factor > 0.154 {
                    shine(
                        g,
                        at,
                        if bench { 0.213 } else { 0.481 },
                        v(3.28, 2.64, 1.482),
                        lamps * factor,
                    );
                }
                let start = b.p(v(x * side, y, z - 0.147));
                let dir = b.q * v(-side * 0.071, -0.26, -1.);
                for j in 0..12 {
                    let u = (j as f32 + 0.5) / 12.;
                    let at = start + dir * (u * 5.5);
                    blob(
                        g,
                        at,
                        (0.17 + 1.441 * u) * c.root.size,
                        v(3.97, 2.864, 1.414),
                        lamps * (if bench { 0.009 } else { 0.051 }) * (1. - u),
                    );
                }
            }
            let [x, y, z] = if special {
                [0.247, 0.326, 1.368]
            } else {
                spec.stop
            };
            let at = b.p(v(x * side, y, z + 0.077));
            if stops > 0.04 {
                shine(
                    g,
                    at,
                    if bench { 0.176 } else { 0.311 },
                    v(5., 0.117, 0.027),
                    stops,
                );
                spot(
                    g,
                    c.root.p(v(side * x, 0.048, 1.57)),
                    c.root.q * V::X * 0.47,
                    c.root.q * V::Z * 1.32,
                    v(3., 0.077, 0.018),
                    stops * 0.421,
                )
            }
        }
        if !driving && !bench {
            continue;
        }
        if c.boost {
            let flare = if bench {
                1.
            } else {
                1.89 + 0.61 * (1. - smooth(p.boost_age / 0.37))
            };
            if w.id < 3 || bench {
                for (j, &port) in spec.exhaust.iter().enumerate() {
                    let point = b.p(V::from(port)
                        + V::Z
                            * if !c.guest && c.toy == 1 && j == 1 {
                                0.118
                            } else {
                                0.
                            });
                    flame(
                        g,
                        point,
                        b.q * if !c.guest && c.toy == 5 {
                            v(port[0].signum() * 0.71, 0.076, 1.).normalize()
                        } else {
                            V::Z
                        },
                        (i * 17 + j) as i32,
                        t,
                        flare
                            * if !c.guest && c.toy == 1 && j == 1 {
                                0.091
                            } else {
                                0.119
                            },
                    );
                }
            } else {
                flame(
                    g,
                    b.p(v(0., 0.511, 1.591)),
                    b.q * V::Z,
                    i as i32,
                    t,
                    0.202 * flare,
                );
            }
        }
        if bench {
            continue;
        }
        if w.id == 4 {
            wake(g, r, i, c);
        }
        if p.magnet > 0. && r.players[p.magnet_target].d > p.d + 2.55 {
            pull(g, c, cars[p.magnet_target], t, p.magnet);
        }
        if p.shield > 0. {
            let mid = c.root.p(v(0., 0.64, 0.));
            let alpha = if p.shield > 0.69 {
                0.67
            } else {
                0.37 + 0.36 * (t * 17.).cos()
            };
            g.alpha = alpha;
            for k in 0..72 {
                let edge = |j: i32| {
                    let u = j as f32 * TAU / 72.;
                    mid + (g.right * u.sin() + g.up * u.cos()) * 1.663
                };
                line(g, edge(k), edge(k + 1), 0.027, BLUE, WHITE);
            }
            g.alpha = 1.;
            blob(g, mid, 1.788, BLUE, 0.139);
        }
        if p.pickup > 0. || p.hits > 0 && p.stun > 0.0 {
            let age = 1. - (p.pickup / 0.643).max(p.stun / 0.523).min(1.);
            let origin = c.root.at + V::Y * 0.68;
            for j in 0..26 {
                let dir = g.up * (j as f32 * 4.74).sin() + g.right * (j as f32 * 4.74).cos();
                let at = origin + dir * (0.8 + age * (1.651 + noise(j)));
                g.alpha = 1. - age;
                line(g, at, at + dir * 0.284, 0.027, WHITE * 3.1, GOLD);
            }
            g.alpha = 1.;
        }
    }
    g.finish_lights();
    if !bench {
        dusty(g, r);
    }
    g.alpha = 1.;
    if r.cockpit(view) {
        dashboard(g, r, cars[view], view);
    }
    g.depth = 1.;
}
