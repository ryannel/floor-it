//! One set of bindings for the start line and pit stop. Pair the words
//! shown to a new driver with the controls on their own side of the sofa.
use super::*;

struct Controls {
    gas: &'static str,
    brake: &'static str,
    boost: &'static str,
    horn: &'static str,
    lights: &'static str,
    recover: &'static str,
    view: &'static str,
    rear: &'static str,
}
fn controls(i: usize, pad: bool, fly: bool) -> Controls {
    if pad {
        Controls {
            gas: "RT",
            brake: "LT",
            boost: "A",
            horn: "X",
            lights: "Y",
            recover: "LB",
            view: "RB",
            rear: "RS",
        }
    } else if i == 0 {
        Controls {
            gas: if fly { "E" } else { "W" },
            brake: if fly { "G" } else { "Shift" },
            boost: "Space",
            horn: "Z",
            lights: "H",
            recover: "T",
            view: "C",
            rear: "V",
        }
    } else {
        Controls {
            gas: if fly { "L" } else { "Up" },
            brake: "M",
            boost: "Enter",
            horn: "X",
            lights: "J",
            recover: "K",
            view: "I",
            rear: "O",
        }
    }
}
fn strip(g: &mut Canvas, left: f32, y: f32, width: f32, scale: f32, pairs: &[(&str, &str)]) {
    // Scale before laying out caps. Space and Shift take substantially
    // more of the strip than A and LT on a shared laptop screen.
    let used = pairs
        .iter()
        .map(|(key, label)| key_width(g, key, 38.) + 9. + g.width(label, 21.4))
        .sum::<f32>();
    let z = scale.min(width / (used + 18. * (pairs.len() - 1) as f32));
    let gap = (width - used * z) / (pairs.len() - 1).max(1) as f32;
    let mut at = left;
    for &(key, label) in pairs {
        let cap = key_width(g, key, 38. * z);
        stamp(g, at + cap * 0.5, y, 38. * z, key, PAPER);
        at += cap + 9. * z;
        word(g, at, y - 10.7 * z, 21.4 * z, label, LIGHT);
        at += g.width(label, 21.4 * z) + gap;
    }
    debug_assert!(at - gap < left + width + 0.1);
}
fn pedals(g: &mut Canvas, x: f32, y: f32, w: f32, i: usize, pad: bool, fly: bool) {
    let a = controls(i, pad, fly);
    let z = (w / 554.).min(1.09);
    tag(g, x, y, w, z * 69., NAVY);
    let mid_y = y + 34. * z;
    paper(
        g,
        x + 10. * z,
        y + 9. * z,
        65. * z,
        50. * z,
        9. * z,
        TRIM[i],
        TRIM[i] * 0.64,
    );
    mid(g, x + 42. * z, mid_y - 12. * z, 24. * z, PLAYERS[i], LIGHT);
    let left = x + 92. * z;
    strip(
        g,
        left,
        mid_y,
        w - 112. * z,
        z,
        &[(a.gas, "Gas"), (a.brake, "Brake"), (a.boost, "Boost")],
    );
}

pub(super) fn pause(g: &mut Canvas, r: &Race, i: usize, pad: bool, missing: bool) {
    let cx = g.span * 0.5;
    g.alpha = 0.604;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    let w = (g.span - 62.).min(637.);
    let left = cx - w * 0.5;
    let inset = left + 29.;
    let wide = w - 58.;
    let fly = r.course == 3;
    let a = controls(i, pad, fly);
    let z = (w / 578.).min(1.08);
    let keys = input_keys(i, pad);
    let name = if missing { "Pad unplugged" } else { "Pit stop" };
    tag(g, left, 74., w, 844., NAVY);
    sticker(g, cx, 109., 46. * z, name, BUTTER);
    pedals(g, inset, 182., wide, i, pad, fly);
    strip(
        g,
        inset + 13.,
        294.,
        wide - 26.,
        z,
        &[(a.view, "View"), (a.rear, "Rear"), (a.recover, "Recover")],
    );
    let steer = if pad {
        "Stick"
    } else if i == 0 {
        "A D"
    } else {
        "Arrows"
    };
    let head = if fly { "Fly" } else { "Steer" };
    let mut controls = [(steer, head), (a.horn, "Horn"), (a.lights, "Lights")];
    if fly && !pad && i == 0 {
        controls[0].0 = "WASD"
    }
    strip(
        g,
        inset + 13.,
        355.,
        wide - 26.,
        z,
        &controls[..if r.course >= 3 { 2 } else { 3 }],
    );
    let tip = if missing {
        "Reconnect or play on the keyboard"
    } else if fly {
        "Climb to clear the furniture"
    } else if r.course == 4 {
        "Release boost to save the rest"
    } else {
        "Turn and tap the brake to drift"
    };
    let size = (wide / g.width(tip, 1.)).min(21.);
    mid(g, cx, 399., size, tip, BUTTER);
    for (j, text) in ["Resume", "Restart race", "Pick a route", "Sound", "Toy box"]
        .iter()
        .enumerate()
    {
        let yes = r.pause_choice == j;
        let y = 470. + j as f32 * 73.;
        if yes {
            tag(g, inset, y - 17., wide, 59., BUTTER);
            for side in [-1., 1.] {
                checkers(
                    g,
                    cx + side * (wide * 0.5 - 46.) - 20.,
                    y + 2.,
                    10.,
                    4,
                    NAVY,
                );
            }
        }
        mid(g, cx, y, 25., text, if yes { NAVY } else { PAPER });
    }
    let footer = wide.min(360.);
    strip(
        g,
        cx - footer * 0.5,
        855.,
        footer,
        z,
        &[(keys[0], "Select"), (keys[1], "Back")],
    );
}

pub(super) fn ready(g: &mut Canvas, r: &Race, pads: [bool; 2], mx: f32) {
    let room = (g.span - mx) * 2.;
    let name = MAPS[r.map];
    let h = (room * 0.07)
        .clamp(43., 70.)
        .min((room - 78.) / g.width(name, 1.));
    sticker(g, mx, 69., h, name, PAPER);
    let length = if r.cup { "5 races" } else { "2 laps" };
    let field = format!("{length}    /    {} cars", r.active());
    let width = g.width(&field, 24.) + 165.;
    tag(g, mx - width * 0.5, 91. + h, width, 55., NAVY);
    mid(g, mx, 106. + h, 24., &field, PAPER);
    for side in [-1., 1.] {
        checkers(
            g,
            mx + side * (width * 0.5 - 40.) - 22.,
            106. + h,
            11.,
            4,
            BUTTER,
        );
    }
    let count = r.humans();
    let stack = count == 2 && room < 950.;
    let w = if stack {
        (room - 68.).min(590.)
    } else {
        ((room - 75.) / count as f32).min(621.)
    };
    for (i, pad) in pads[..count].iter().enumerate() {
        let centre = if stack || count == 1 {
            mx
        } else {
            mx + (i as f32 - 0.5) * (w + 18.)
        };
        let y = if stack { 731. + i as f32 * 84. } else { 808. };
        pedals(g, centre - w * 0.5, y, w, i, *pad, r.course == 3);
    }
    if r.course == 0 {
        sticker(g, mx, 911., 24., "Turn and tap the brake to drift", PAPER);
    }
}
