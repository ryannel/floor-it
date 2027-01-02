//! Cut paper and felt tip, shared between the box, route, pause and results.
//! Text stays in screen space. A whole note can be tilted once the ink is dry.
use super::{stationery as paper, *};

pub(super) const CAR: f32 = 25.;
pub(super) const PIN: f32 = 31.;
pub(super) const TICK: f32 = 33.;
const TITLE: f32 = 35.;
const SLIP: f32 = 38.;
const OUTLINE: f32 = 39.;
const LETTERS: f32 = 40.;
pub(super) const BLUE_PEN: C = V::new(0.009, 0.105, 0.518);
pub(super) const RED_PEN: C = V::new(0.728, 0.034, 0.015);
pub(super) const GREEN_PEN: C = V::new(0.004, 0.287, 0.094);
pub(super) const PENS: [C; 2] = [BLUE_PEN, RED_PEN];

fn print(g: &mut Canvas, layer: f32, rect: [f32; 4], uv: [f32; 4], c: C, bottom: C) {
    let [x, y, w, h] = rect;
    let [s, t, ds, dt] = uv;
    let point = |u: f32, v: f32| {
        let mut a = g.p(x + u * w, y + v * h, c.lerp(bottom, v));
        a[8..].copy_from_slice(&[s + ds * u, t + dt * v, layer, 1.]);
        a
    };
    let [a, b, c, d] = [point(0., 0.), point(1., 0.), point(1., 1.), point(0., 1.)];
    g.data.extend([a, b, c, a, c, d]);
}

pub(super) fn tilt(g: &mut Canvas, first: usize, x: f32, y: f32, angle: f32) {
    let (s, c) = angle.sin_cos();
    let w = g.span;
    for v in &mut g.data[first..] {
        let dx = (v[0] + 1.) * w * 0.5 - x;
        let dy = (1. - v[1]) * 500. - y;
        v[0] = (x + c * dx - s * dy) * 2. / w - 1.;
        v[1] = 1. - (y + s * dx + c * dy) / 500.;
    }
}

pub(super) fn logo(g: &mut Canvas, x: f32, y: f32, width: f32) {
    let first = g.data.len();
    let size = width / 2.563;
    let x = x - 0.218 * size;
    let y = y - size * 0.046;
    let a = g.alpha;
    // 612-pixel originals with six-pixel gutters at all four edges.
    for (ox, oy, power, ink) in [
        (0.024, 0.076, 0.2, INK),
        (0.019, 0.041, 0.49, INK),
        (0., 0., 1., LIGHT),
    ] {
        g.alpha = a * power;
        for i in 0..3 {
            print(
                g,
                TITLE + i as f32,
                [x + size * (i as f32 + ox), y + size * oy, size, size],
                [6. / 624., 6. / 624., 612. / 624., 612. / 624.],
                ink * 1.14,
                ink * 0.903,
            );
        }
    }
    g.alpha = a;
    tilt(g, first, x + size * 1.5, y + 0.5 * size, -0.047);
}

fn glyph(byte: u8) -> (usize, f32) {
    // Stroke widths use the 10-square-high drawing grid from tools/feltpen.py.
    const WIDTHS: [u8; 40] = [
        8, 7, 7, 7, 6, 6, 8, 7, 3, 6, 7, 6, 9, 8, 8, 7, 8, 7, 7, 8, 7, 8, 10, 7, 8, 7, 7, 5, 7, 6,
        7, 6, 7, 7, 7, 7, 2, 5, 2, 6,
    ];
    let i = match byte.to_ascii_uppercase() {
        b @ b'A'..=b'Z' => b - b'A',
        b @ b'0'..=b'9' => b - b'0' + 26,
        b'!' => 36,
        b'-' => 37,
        b'\'' => 38,
        b'?' => 39,
        _ => return (40, 0.52),
    } as usize;
    (i, (WIDTHS[i] as f32 + 3.45) * 0.1)
}

pub(super) fn measure(msg: &str, h: f32) -> f32 {
    msg.bytes().map(|b| glyph(b).1).sum::<f32>() * h
}

pub(super) fn title(g: &mut Canvas, mut x: f32, y: f32, h: f32, max_width: f32, s: &str, ink: C) {
    let size = h.min(max_width / measure(s, 1.).max(0.1));
    for (j, b) in s.bytes().enumerate() {
        let (i, advance) = glyph(b);
        if i < 40 {
            let seed = (j as i32 * 77 + b as i32 * 131) ^ 2467;
            let cx = x + size * advance * 0.5;
            let cy = y + h * 0.5 + size * (noise(seed) - 0.5) * 0.077;
            let side = size * (1.4 + (noise(seed + 1) - 0.5) * 0.084);
            let first = g.data.len();
            let uv = [
                (i % 4) as f32 * 0.25,
                ((i / 4) % 4) as f32 * 0.25,
                0.25,
                0.25,
            ];
            print(
                g,
                LETTERS + (i / 16) as f32,
                [cx - side * 0.5, cy - side * 0.5, side, side],
                uv,
                ink * 0.87,
                ink * 1.083,
            );
            tilt(g, first, cx, cy, (noise(seed + 2) - 0.5) * 0.121);
        }
        x += advance * size;
    }
}

pub(super) fn centred(g: &mut Canvas, cx: f32, y: f32, h: f32, w: f32, s: &str, ink: C) {
    title(g, cx - measure(s, h).min(w) * 0.5, y, h, w, s, ink);
}

pub(super) fn slip(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, pulp: C) {
    let a = g.alpha;
    let soft = (h * 0.062).clamp(4., 12.);
    for (ox, oy, power) in [
        (0.53, 1.35, 0.122),
        (0.36, 0.91, 0.219),
        (0.19, 0.44, 0.388),
        (0., 0., 1.),
    ] {
        g.alpha = power * a;
        let color = if ox > 0. { INK } else { pulp };
        print(
            g,
            SLIP,
            [
                x + soft * ox - w * 0.019,
                y + soft * oy - h * 0.018,
                w * 1.038,
                h * 1.036,
            ],
            [0., 0., 1., 1.],
            color * 1.12,
            color * 0.987,
        );
    }
    g.alpha = a;
}

pub(super) fn cap_width(g: &Canvas, label: &str, h: f32) -> f32 {
    (g.width(label, h * 0.463) + h * 0.54).max(h)
}

pub(super) fn key(g: &mut Canvas, x: f32, cy: f32, h: f32, label: &str, ink: C) -> f32 {
    let w = cap_width(g, label, h);
    let at = g.data.len();
    let rim = 0.36 * h;
    for (u, width, left, d) in [
        (0., rim, 0., 0.36),
        (rim, w - 2. * rim, 0.36, 0.28),
        (w - rim, rim, 0.64, 0.36),
    ] {
        print(
            g,
            OUTLINE,
            [x + u, cy - h * 0.5, width, h],
            [left, 0., d, 1.],
            ink,
            ink,
        );
    }
    tilt(g, at, x + w * 0.5, cy, -0.021);
    mid(g, x + w * 0.5, cy - h * 0.239, h * 0.463, label, ink);
    w
}

pub(super) fn hints(g: &mut Canvas, x: f32, y: f32, width: f32, z: f32, pairs: &[(&str, &str)]) {
    let used = pairs
        .iter()
        .map(|&(button, label)| cap_width(g, button, 44.) + g.width(label, 21.) + 9.)
        .sum::<f32>();
    let n = (pairs.len() as f32 - 1.).max(0.);
    let z = z.min(width / (used + 19. * n));
    let gap = (width - used * z) / n.max(1.);
    let mut at = x;
    for &(button, label) in pairs {
        at += key(g, at, y, z * 44., button, NAVY) + 9. * z;
        word(g, at, y - 10.86 * z, 21. * z, label, NAVY);
        at += g.width(label, z * 21.) + gap;
    }
}

pub(super) fn choice(
    g: &mut Canvas,
    x: f32,
    cy: f32,
    w: f32,
    h: f32,
    key_name: &str,
    label: &str,
    ink: C,
) {
    let goal = cap_width(g, key_name, 46.) + 11. + g.width(label, 25.);
    let z = ((w - 22.) / goal).min(h / 60.);
    let start = x + (w - goal * z) * 0.5;
    paper::mark(g, x, cy - h * 0.5, w, h, BUTTER * 1.23);
    let pad = key(g, start, cy, z * 46., key_name, ink);
    word(g, start + pad + 11. * z, cy - 12.5 * z, 25. * z, label, ink);
}

/// The two spools turn within the stationary shell. Use the actual track
/// selection for the handwritten title, including the automatic room setting.
pub(super) fn cassette(g: &mut Canvas, r: &Race, cx: f32, y: f32, w: f32) {
    let first = g.data.len();
    let start = cx - w * 0.5;
    let size = w / 3.;
    let alpha = g.alpha;
    for (dx, dy, power, ink) in [
        (0.01, 0.038, 0.21, INK),
        (0.007, 0.021, 0.41, INK),
        (0., 0., 1., LIGHT),
    ] {
        g.alpha = power * alpha;
        for i in 0..6 {
            let left = start + w * dx + size * (i % 3) as f32;
            let top = y + w * dy + size * (i / 3) as f32;
            print(
                g,
                43. + i as f32,
                [left, top, size, size],
                [8. / 528., 8. / 528., 512. / 528., 512. / 528.],
                ink * 1.12,
                ink,
            );
        }
    }
    g.alpha = alpha;
    for (idx, x) in [445., 1092.].into_iter().enumerate() {
        let center = start + x * w / 1536.;
        let cy = y + 479. * w / 1536.;
        let sz = 224. * w / 1536.;
        let at = g.data.len();
        print(
            g,
            49. + idx as f32,
            [center - sz * 0.5, cy - sz * 0.5, sz, sz],
            [0., 0., 1., 1.],
            LIGHT * 1.07,
            LIGHT,
        );
        tilt(g, at, center, cy, r.radio.tape);
    }
    centred(
        g,
        cx,
        y + w * 0.111,
        w * 0.057,
        w * 0.769,
        radio::SONGS[r.song()],
        BLUE_PEN,
    );
    tilt(g, first, cx, y + size, -0.062);
}
