//! Pressed tin from the lid of an old race set. Light comes from the window
//! above the left end of the grid. The same pressed edge fits any aspect.
use super::*;

/// The smaller drawings sit four to a sheet with four texels of bleed.
/// Keep in step with pictures() in tools/letters.py.
pub(super) fn packed(label: f32, u: f32, v: f32) -> [f32; 4] {
    let i = label as usize - 18;
    debug_assert!(i < 28 && (0.0..=1.001).contains(&u) && (0.0..=1.001).contains(&v));
    let offset = |n: usize, t: f32| ((n % 2) as f32 * 256. + 4. + t * 248.) / 512.;
    [offset(i, u), offset(i / 2, v), 18. + (i / 4) as f32, 1.]
}

pub(super) fn decal(g: &mut Canvas, layer: f32, rect: [f32; 4], uv: [f32; 4], top: C, bottom: C) {
    let [x, y, w, h] = rect;
    let [s, t, ds, dt] = uv;
    let point = |u: f32, v: f32| {
        let mut a = g.p(x + u * w, y + v * h, top.lerp(bottom, v));
        a[8..].copy_from_slice(&[s + ds * u, t + dt * v, layer, 1.]);
        a
    };
    let [a, b, c, d] = [point(0., 0.), point(1., 0.), point(1., 1.), point(0., 1.)];
    g.data.extend([a, b, c, a, c, d]);
}

pub(super) fn press(g: &mut Canvas, rect: [f32; 4], r: f32, colour: C) {
    let [x, y, w, h] = rect;
    let a = r.min(w * 0.49).min(h * 0.49).max(0.01);
    // Mirror an odd number of central panels between the two rims.
    // Isotropic paint wear even on the long narrow front of the tray.
    let panels = |length: f32| ((length / 191.).round() as usize | 1).clamp(1, 7);
    let nx = panels(w - 2. * a);
    let ny = panels(h - 2. * a);
    let coords = |j: usize, n: usize, len: f32| match j {
        0 => (0., 3.5 / 512.),
        i if i == n + 2 => (len, 508.5 / 512.),
        _ => (
            a + (len - 2. * a) * (j - 1) as f32 / n as f32,
            if j % 2 == 1 { 76. / 512. } else { 436. / 512. },
        ),
    };
    let mut row = [[0.; 12]; 10];
    for j in 0..ny + 3 {
        let (v, t) = coords(j, ny, h);
        let c = colour * (1.205 - 0.123 * v / h);
        let mut last = [0.; 12];
        for i in 0..nx + 3 {
            let (u, s) = coords(i, nx, w);
            let mut end = g.p(x + u, y + v, c);
            end[8..].copy_from_slice(&[s, t, 28., 1.]);
            if i > 0 && j > 0 {
                g.data.extend([last, row[i], end, last, end, row[i - 1]]);
            }
            last = row[i];
            row[i] = end;
        }
    }
}

pub(super) fn lip(g: &mut Canvas, rect: [f32; 4], r: f32, colour: C) {
    let [x, y, w, h] = rect;
    let a = g.alpha;
    let d = (h * 0.076).min(9.);
    g.alpha = a * 0.32;
    press(
        g,
        [x + d * 0.18, y + d * 1.21, w + d * 0.59, h + d],
        r,
        INK * 0.4,
    );
    g.alpha = a;
    press(g, [x + 0.12 * d, y + d * 0.72, w, h], r, colour * 0.39);
    press(g, rect, r, colour);
}

/// Rim thickness is independent of panel length, like a rolled edge.
pub(super) fn tin(g: &mut Canvas, rect: [f32; 4], r: f32, base: C, rim: C) {
    let [x, y, w, h] = rect;
    let d = (r * 0.211).clamp(2., 8.);
    let a = g.alpha;
    for step in 0..3 {
        let b = step as f32 * d * 0.75;
        g.alpha = a * (0.288 - step as f32 * 0.083);
        press(
            g,
            [x + 0.59 * d - b, y + 2.18 * d - b, w + 2. * b, h + 2. * b],
            r + b,
            INK * 0.39,
        );
    }
    g.alpha = a;
    press(g, [x, y + d, w, h], r, rim * 0.43);
    press(g, rect, r, rim * 1.065);
    press(g, [x + d, y + d, w - d * 2., h - d * 2.], r - d, base);
}

pub(super) fn bolt(g: &mut Canvas, x: f32, y: f32, r: f32) {
    g.disc(
        x + r * 0.06,
        y + r * 0.22,
        r * 1.11,
        INK,
        NAVY * 0.48,
        false,
    );
    g.disc(x, y, r, PAPER * 0.66, PAPER * 1.18, false);
    g.disc(x, y + r * 0.04, r * 0.84, PAPER * 1.08, NAVY * 1.31, false);
    g.disc(
        x - r * 0.24,
        y - r * 0.39,
        r * 0.54,
        LIGHT * 1.46,
        PAPER,
        true,
    );
    let start = g.data.len();
    g.rect(x - 0.61 * r, y - r * 0.04, r * 1.22, r * 0.22, PAPER);
    g.rect(x - 0.61 * r, y - r * 0.12, r * 1.22, r * 0.21, INK);
    notebook::tilt(g, start, x, y, (x * 0.014 + y * 0.03).sin() * 1.34);
}

pub(super) fn keycap(g: &mut Canvas, x: f32, cy: f32, w: f32, h: f32, k: &str, ink: C) {
    let cx = x + w * 0.5;
    let y = cy - h * 0.5;
    let button = match k {
        "A" => Some(v(0.022, 0.444, 0.092)),
        "B" => Some(BERRY * 1.08),
        "X" => Some(SEA),
        "Y" => Some(BUTTER),
        _ => None,
    };
    if let Some(paint) = button.filter(|_| g.gamepad) {
        let r = h * 0.5;
        g.disc(cx, cy + r * 0.12, r * 1.055, INK, INK, false);
        g.disc(cx, cy, r, PAPER, LIGHT, false);
        g.disc(cx, cy, r * 0.896, paint * 1.41, paint * 0.69, false);
        g.disc(
            cx - 0.248 * r,
            cy - r * 0.53,
            0.44 * r,
            paint * 1.49 + LIGHT * 0.28,
            paint,
            true,
        );
        let c = if k == "Y" { NAVY } else { LIGHT };
        let z = h * 0.463;
        g.typeset(
            cx - 0.5 * g.width(k, z),
            cy - z * 0.51,
            z,
            k,
            c,
            0.,
            1.,
            true,
        );
    } else {
        let d = h * 0.064;
        let r = h * if g.gamepad { 0.302 } else { 0.216 };
        press(g, [x, y + 0.77 * d, w, h + 0.36 * d], r, NAVY);
        press(
            g,
            [x + d, y + 1.43 * d, w - 2. * d, h - 1.6 * d],
            r - d * 0.5,
            PAPER * 0.51,
        );
        press(
            g,
            [x + d, y + 0.47 * d, w - 2. * d, h - 2. * d],
            r - d * 0.5,
            PAPER * 1.24,
        );
        let z = h * 0.418;
        g.typeset(
            cx - 0.5 * g.width(k, z) * 0.97,
            cy - z * 0.60,
            z,
            k,
            ink,
            0.,
            0.97,
            true,
        );
    }
}

pub(super) fn name(g: &mut Canvas, x: f32, y: f32, h: f32, w: f32, title: &str, c: C) {
    let title = title.to_ascii_uppercase();
    let units = g.width(&title, 1.).max(0.1);
    let z = h.min(w / (units * 0.58 + 0.22));
    let condensed = ((w / z - 0.20) / units).clamp(0.58, 0.827);
    g.typeset(x, y + (h - z) * 0.5, z, &title, c, 0.216, condensed, true);
}

pub(super) fn centre(g: &mut Canvas, cx: f32, y: f32, h: f32, w: f32, title: &str, c: C) {
    let title = title.to_ascii_uppercase();
    let width = (g.width(&title, h) * 0.827 + h * 0.20).min(w);
    name(g, cx - width * 0.5, y, h, width, &title, c);
}

pub(super) fn arrow(g: &mut Canvas, cx: f32, cy: f32, h: f32, c: C) {
    let s = h * 0.5;
    g.stripe(
        cx - s * 1.19,
        cy - s * 0.34,
        s * 1.21,
        s * 0.68,
        s * 0.185,
        c,
    );
    let [a, b, d] = [
        g.p(cx - 0.17 * s, cy - s, c),
        g.p(cx + s * 1.07, cy, c),
        g.p(cx - 0.41 * s, cy + s, c),
    ];
    g.data.extend([a, b, d]);
}

pub(super) fn selected(g: &mut Canvas, x: f32, cy: f32, w: f32, h: f32, title: &str, colour: C) {
    lip(g, [x, cy - h * 0.5, w, h], h * 0.306, colour);
    arrow(g, x + 0.655 * h, cy, h * 0.45, BUTTER * 1.23);
    checkers(g, x + w - 1.12 * h, cy - h * 0.148, h * 0.156, 5, PAPER);
    let z = (h * 0.46).min((w - 2.28 * h) / g.width(title, 1.).max(0.1));
    g.typeset(
        x + w * 0.5 - z * g.width(title, 1.) * 0.5,
        cy - z * 0.55,
        z,
        title,
        PAPER,
        0.102,
        1.,
        true,
    );
}
