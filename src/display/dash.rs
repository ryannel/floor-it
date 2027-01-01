//! The bottom corners frame the car. Leave the exhaust, tyre tracks,
//! sparks and the next patch of road visible between the two dials.
use super::*;

fn tach(g: &mut Canvas, r: &Race, i: usize, k: f32, compact: bool) {
    let p = &r.players[i];
    let grid = r.stage == Phase::Grid;
    let motor = r.course < 3;
    let rev = if motor { p.power.rev } else { p.speed / 43. };
    let size = k * if compact { 0.78 } else { 1. };
    let cx = g.span - 109. * size;
    let cy = 1000. - 105. * size;
    let accent = if p.burn { BUTTER } else { SIGNAL[i] };
    let rim = if p.burn { TANGERINE } else { TRIM[i] };
    g.alpha = 0.76;
    g.disc(cx, cy + 5. * size, 85. * size, INK, INK, false);
    g.alpha = 1.;
    g.disc(cx, cy, 85. * size, PAPER, PAPER * 0.78, false);
    g.disc(cx, cy, 81. * size, DARK, INK, false);
    // The enamel ring sweeps from the lower left. The last three
    // divisions are the motor's shift lights, driven by its actual crank.
    let point = |u: f32, h: f32| {
        let angle = TAU * (0.39 + 0.72 * u);
        (cx + angle.cos() * size * h, cy + angle.sin() * size * h)
    };
    for n in 0..28 {
        let v = (n as f32 + 0.33) / 28.;
        let a = point(v - 0.0138, 77.);
        let b = point(v + 0.0138, 77.);
        let inner = if n % 4 == 0 { 57. } else { 62. };
        let c = point(v + 0.0138, inner);
        let d = point(v - 0.0138, inner);
        let hot = match n {
            0..=19 => {
                if p.burn {
                    BUTTER
                } else {
                    SIGNAL[i] * 1.3
                }
            }
            20..=23 => BUTTER,
            _ => TANGERINE * 1.52,
        };
        let color = if v <= rev.clamp(0., 1.) {
            hot
        } else if n < 24 {
            PAPER * 0.117
        } else {
            BERRY * 0.42
        };
        g.data.extend([
            g.p(a.0, a.1, color),
            g.p(b.0, b.1, color),
            g.p(c.0, c.1, color * 0.89),
            g.p(c.0, c.1, color * 0.89),
            g.p(d.0, d.1, color * 0.89),
            g.p(a.0, a.1, color),
        ]);
    }
    let dot = point(rev.clamp(0., 1.), 70.);
    g.disc(dot.0, dot.1, 7.3 * size, LIGHT, LIGHT, false);
    let shifting = grid && motor;
    let speed = if shifting {
        format!("{}", (p.power.shaft.rpm / 100.).round() as i32 * 100)
    } else {
        format!("{:.0}", p.speed.abs() * 3.6)
    };
    let h = size * (103. / g.width(&speed, 1.)).min(42.);
    heavy(
        g,
        cx - g.width(&speed, h) * 0.5 - h * 0.065,
        cy - h * 0.5 - 2. * size,
        h,
        &speed,
        if p.burn { BUTTER } else { LIGHT },
    );
    let text = if shifting {
        "RPM"
    } else if p.drift.loose > 0.41 {
        "DRIFT"
    } else {
        "km/h"
    };
    mid(
        g,
        cx,
        cy + 24.7 * size,
        17.8 * size,
        text,
        if p.drift.loose > 0.41 { BUTTER } else { PAPER },
    );
    if motor {
        let gear = if grid {
            "N".to_owned()
        } else if p.contact.back > 0. || p.speed < -0.5 {
            "R".to_owned()
        } else {
            (p.power.shaft.gear + 1).to_string()
        };
        let y = cy + 64. * size;
        paper(
            g,
            cx - 24. * size,
            y - 16. * size,
            48. * size,
            32. * size,
            7. * size,
            rim * 1.2,
            rim * 0.8,
        );
        mid(g, cx, y - 11. * size, 22. * size, &gear, LIGHT);
    } else {
        checkers(g, cx - 20. * size, cy + 53. * size, 10. * size, 4, accent);
    }
}

fn charge(g: &mut Canvas, r: &Race, i: usize, pad: bool, s: f32, compact: bool) {
    let p = &r.players[i];
    let launch = r.stage == Phase::Grid;
    let button = if pad {
        "A"
    } else if i == 0 {
        "Space"
    } else {
        "Enter"
    };
    let pressing = r.prev[i].a;
    let locked = p.boost_lock && pressing;
    let lit = launch && pressing && !locked;
    let full = p.fuel > 0.995;
    let tint = if p.burn || lit {
        BUTTER
    } else if locked {
        TANGERINE
    } else if full {
        LIME
    } else {
        SKY
    };
    let width = if compact { 251. } else { 298. } * s;
    let height = if compact { 78. } else { 97. } * s;
    let x = 22. * s;
    let y = 1000. - height - 23. * s;
    let key = if pad { 32. } else { 51. } * s;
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
    // Bright paper flashes through the slot on pickup, then takes on
    // the colour of the burn. The cue follows fuel, even halfway through.
    let inset = 13. * s;
    let stripe = if compact { 17. } else { 22. } * s;
    let show = (p.surge.max(f32::from(lit)) + 0.51 * p.drift.flash).min(1.);
    let top = NAVY.lerp(BERRY * 0.83, show);
    let mid_y = y + (height - stripe - 9. * s) * 0.5;
    paper(g, x + 3., y + 5., width, height, 11. * s, INK, INK);
    paper(
        g,
        x,
        y,
        width,
        height,
        11. * s,
        top,
        INK.lerp(BERRY * 0.38, show),
    );
    let sz = if compact { 34. } else { 43. } * s;
    stamp(
        g,
        x + key,
        mid_y,
        sz,
        button,
        if p.burn || lit { PAPER } else { tint },
    );
    let max = width - 2. * key - inset;
    let h = (max / g.width(label, 1.)).min(if compact { 24. } else { 27. } * s);
    heavy(
        g,
        x + 2. * key,
        mid_y - h * 0.5,
        h,
        label,
        if p.burn || lit || locked { LIGHT } else { tint },
    );
    let top = y + height - 13. * s - stripe;
    power_bar(
        g,
        p.meter(r.kit[i]),
        tint,
        x + inset,
        top,
        width - 2. * inset,
        stripe,
    );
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
    let key = if pad {
        "RT"
    } else if r.course == 3 {
        if i == 0 { "E" } else { "L" }
    } else if i == 0 {
        "W"
    } else {
        "Up"
    };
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
        let w = g.width(prompt, sz) + 113.;
        let x = cx - w * 0.5;
        tag(g, x, 413., w, 61., TRIM[i]);
        stamp(g, x + 47., 443., 45., key, PAPER);
        word(g, x + 91., 430., sz, prompt, LIGHT);
    }
}
