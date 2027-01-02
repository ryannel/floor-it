//! The bottom corners frame the car. Leave the exhaust, tyre tracks,
//! sparks and the next patch of road visible between the two dials.
use super::*;

fn tach(g: &mut Canvas, r: &Race, i: usize, k: f32, compact: bool) {
    let p = &r.players[i];
    let motor = r.course < 3;
    let grid = r.stage == Phase::Grid && motor;
    let size = k * if compact { 0.794 } else { 0.981 };
    let cx = g.span - 113. * size;
    let cy = 1000. - 109. * size;
    let radius = 90. * size;
    let accent = if p.burn { TANGERINE } else { TRIM[i] };
    let speed = p.speed.abs() * 3.6;
    let (value, reading, unit) = if grid {
        (
            p.power.rev,
            format!("{}", (p.power.shaft.rpm / 100.).round() as i32 * 100),
            "RPM",
        )
    } else {
        (
            speed / 160.,
            format!("{speed:.0}"),
            if p.drift.loose > 0.41 {
                "DRIFT"
            } else {
                "km/h"
            },
        )
    };

    let alpha = g.alpha;
    g.alpha = alpha * 0.52;
    g.disc(cx + size * 2., cy + size * 6., radius, INK, INK, false);
    g.alpha = alpha;
    if grid {
        // Put a real crank-driven tach on the grid. The numbered road
        // speed dial takes its place once the starter drops the flag.
        g.disc(cx, cy, radius, NAVY, NAVY, false);
        g.disc(cx, cy, radius * 0.949, LIGHT, PAPER, false);
        g.disc(cx, cy, radius * 0.907, NAVY, NAVY, false);
        g.disc(cx, cy, radius * 0.882, LIGHT, PAPER, false);
        for n in 0..=26 {
            let at = g.data.len();
            let long = n % 2 == 0;
            let col = if n >= 22 { BERRY } else { NAVY };
            let t = if long { 18. } else { 9. } * size;
            g.rect(cx - size * 1.5, cy - radius * 0.886, size * 3., t, col);
            notebook::tilt(g, at, cx, cy, TAU * (0.65 + 0.70 * n as f32 / 26.));
        }
    } else {
        enamel::decal(
            g,
            29.,
            [cx - radius, cy - radius, radius * 2., radius * 2.],
            [0., 0., 1., 1.],
            LIGHT * 1.13,
            LIGHT * 0.967,
        );
    }
    let at = g.data.len();
    let tip = cx + radius * if grid { 0.838 } else { 0.793 };
    for (dy, colour) in [(size * 2.5, NAVY * 0.86), (0., BERRY * 1.38)] {
        let v = cy + dy;
        g.data.extend([
            g.p(cx - 7. * size, v - 6.2 * size, colour),
            g.p(tip, v, colour),
            g.p(cx - 7. * size, v + 6.2 * size, colour * 0.87),
        ]);
    }
    notebook::tilt(g, at, cx, cy, TAU * (0.4 + value.clamp(0., 1.) * 0.7));
    g.disc(cx, cy, 9.3 * size, NAVY, NAVY, false);
    g.disc(cx, cy, 7.3 * size, BERRY * 1.54, BERRY * 0.82, false);
    g.disc(
        cx - 2. * size,
        cy - 2. * size,
        3.8 * size,
        LIGHT,
        PAPER,
        true,
    );
    let fs = size * (68. / g.width(&reading, 1.)).min(26.);
    enamel::centre(
        g,
        cx,
        cy + size * 30. - fs * 0.5,
        fs,
        77. * size,
        &reading,
        NAVY,
    );
    let h = 15.4 * size;
    let label = if p.drift.loose > 0.41 { BERRY } else { NAVY };
    g.typeset(
        cx - 0.466 * g.width(unit, h),
        cy + size * 47.,
        h,
        unit,
        label,
        0.076,
        0.9,
        true,
    );
    if motor {
        let gear = if grid {
            "N".to_owned()
        } else if p.contact.back > 0. || p.speed < -0.5 {
            "R".to_owned()
        } else {
            (p.power.shaft.gear + 1).to_string()
        };
        let x = cx - radius * 0.809;
        let y = cy + radius * 0.688;
        g.disc(x, y, 21.6 * size, NAVY, NAVY, false);
        g.disc(x, y, 19.5 * size, LIGHT, PAPER, false);
        g.disc(x, y, 17.1 * size, accent * 1.36, accent * 0.85, false);
        enamel::centre(g, x, y - 9.6 * size, 19. * size, 25. * size, &gear, LIGHT);
    }
}

fn charge(g: &mut Canvas, r: &Race, i: usize, pad: bool, s: f32, compact: bool) {
    let p = &r.players[i];
    let launch = r.stage == Phase::Grid;
    let button = pit::controls(i, pad, r.course == 3, r.cpu).boost;
    let pressing = r.prev[i].a;
    let locked = p.boost_lock && pressing;
    let lit = launch && pressing && !locked;
    let full = p.fuel > 0.995;
    let tint = if p.burn || lit {
        BUTTER * 1.33
    } else if locked {
        BERRY * 0.69
    } else if full {
        BERRY * 1.21
    } else {
        SEA * 1.42
    };
    let width = if compact { 230. } else { 246. } * s;
    let x = 22. * s;
    let height = if compact { 79. } else { 90. } * s;
    let y = 1000. - height - 23. * s;
    let label = if locked {
        "Let go"
    } else if lit {
        "Launch!"
    } else if p.burn {
        "Boost!"
    } else if !p.can_boost() && p.cool <= 0. && !launch {
        "Filling"
    } else if launch || (r.elapsed < 8. && p.bursts == 0) {
        "Hold boost"
    } else {
        "Boost"
    };
    let show = (p.surge.max(f32::from(lit)) + 0.51 * p.drift.flash).min(1.);
    let base = NAVY.lerp(BERRY * 0.688, show);
    let first = g.data.len();
    let inset = 12. * s;
    let mid_y = y + height * 0.313;
    enamel::tin(g, [x, y, width, height], 17. * s, base, PAPER);
    let sz = if compact { 33. } else { 37. } * s;
    let key = notebook::key(g, x + inset, mid_y, sz, button, NAVY);
    let start = x + key + inset + 7. * s;
    let free = width - key - 2. * inset - 7. * s;
    enamel::centre(
        g,
        start + free * 0.5,
        mid_y - 10.7 * s,
        21.4 * s,
        free,
        label,
        if locked || lit { BUTTER * 1.25 } else { LIGHT },
    );
    let stripe = height * 0.295;
    let top = y + height - stripe - 11. * s;
    let width = width - 2. * inset - 0.24 * stripe;
    // Each glass window shows its exact fraction of the tank. The gap
    // stays the same width when the last window is partly full.
    for j in 0..6 {
        let w = width / 6.;
        let xx = x + inset + j as f32 * w;
        let tilt = stripe * 0.24;
        g.stripe(xx, top, w - 3. * s, stripe, tilt, PAPER);
        let full = (p.meter(r.kit[i]) * 6. - j as f32).clamp(0., 1.);
        if full > 0.015 {
            let dw = (w - 6. * s) * full;
            g.stripe(
                xx + 1.6 * s,
                top + 1.4 * s,
                dw,
                stripe - 2.8 * s,
                tilt,
                tint,
            );
            g.stripe(
                xx + 1.6 * s + tilt * 0.79,
                top + 1.4 * s,
                dw,
                stripe * 0.155,
                tilt * 0.18,
                tint * 1.25 + PAPER * 0.217,
            );
        }
    }
    notebook::tilt(g, first, x + width * 0.5, y + height * 0.5, -0.013);
}

pub(super) fn gauges(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let scale = (g.span / 774.).clamp(0.65, 1.08);
    let compact = r.seated(i);
    tach(g, r, i, scale, compact);
    charge(g, r, i, pad, scale, compact);
}

/// Only ask the driver to press a pedal while it is actually released.
pub(super) fn grid(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let cx = g.span * 0.5;
    let count = (r.countdown.ceil() as usize).clamp(1, 3);
    let cue = if r.launch_window() {
        TANGERINE * 1.22
    } else {
        BUTTER
    };
    let phase = 1. - r.countdown.fract();
    let size = 116. + 41. * (1. - smooth(phase * 3.25));
    sticker(
        g,
        cx,
        249. + (135. - size) * 0.46,
        size,
        ["1", "2", "3"][count - 1],
        cue,
    );
    if r.course >= 3 {
        coach(g, i, pad, r.course);
    }
    let key = pit::controls(i, pad, r.course == 3, r.cpu).gas;
    let pressed = r.prev[i].gas > 0.127;
    if !pressed {
        let prompt = if r.course == 3 {
            "Hold to fly"
        } else if r.course == 4 {
            "Hold to go"
        } else {
            "Hold to rev"
        };
        let sz = 26.;
        let key_span = key_width(g, key, 45.);
        let w = g.width(prompt, sz) + key_span + 68.;
        let x = cx - w * 0.5;
        tag(g, x, 413., w, 61., TRIM[i]);
        stamp(g, x + 24.5 + key_span * 0.5, 443., 45., key, PAPER);
        word(g, x + key_span + 46., 430., sz, prompt, LIGHT);
    }
}
