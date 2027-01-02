//! A tin nameplate at the front of the tray and a crayon portrait of
//! the car on the left. Leave the six cars themselves clear to pick.
use super::{enamel as tin, notebook as note, stationery as sketch, *};

fn ticket(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    g.gamepad = pad;
    let k = r.kit[i];
    let single = r.humans() == 1;
    let cx = g.span * 0.5;
    let w = if single {
        (g.span - 68.).min(1098.)
    } else {
        (cx - 42.).min(868.)
    };
    let x = if single {
        cx - w * 0.5
    } else if i == 0 {
        cx - w - 11.
    } else {
        cx + 11.
    };
    let z = (w / 795.).min(1.13);
    let y = 794.;
    let right = x + w;
    let ink = if i == 0 { NAVY } else { BERRY * 0.762 };
    let start = g.data.len();
    tin::tin(g, [x, y, w, 179.], 32., ink, PAPER);
    let pos = x + 163. * z;
    let card = x + 91. * z;
    tin::press(g, [x + 28. * z, y + 21., 123. * z, 137.], 28. * z, PAPER);
    sketch::cut(g, note::CAR + k.toy as f32, card, y + 91., 128. * z, -0.072);
    for dx in [x + 17. * z, right - 17. * z] {
        tin::bolt(g, dx, y + 87., 7.75 * z);
    }
    let (pick, browse, horn, bench) = if pad {
        ("A", "Stick", "LT", "RT")
    } else if single {
        ("Return", "WASD / Arrows", "F", "B")
    } else if i == 0 {
        ("Space", "WASD", "F", "B")
    } else {
        ("Return", "Arrows", "L", "I")
    };
    let caption = if single { "Choose" } else { "Ready" };
    let bw = if single {
        note::cap_width(g, pick, 49.) + g.width(caption, 26.) + 30.
    } else {
        151.
    } * z;
    let bx = right - bw - 31. * z;
    tin::name(
        g,
        pos + 5. * z,
        y + 21.,
        39. * z,
        bx - pos - 19. * z,
        TOYS[k.toy],
        PAPER * 1.126,
    );
    fit(
        g,
        pos + 7. * z,
        y + 75.,
        21.3 * z,
        bx - pos - 18.,
        TALENT[k.toy],
        PAPER,
    );
    let (key, verb) = if k.ready {
        (pick, "Change")
    } else {
        (browse, "Pick")
    };
    tin::press(g, [pos, y + 110., right - pos - 32. * z, 54.], 14., PAPER);
    note::hints(
        g,
        pos + 13. * z,
        y + 136.,
        right - pos - 58. * z,
        z * 0.963,
        &[(key, verb), (horn, "Honk"), (bench, "Garage")],
    );
    let middle = bx + bw * 0.5;
    g.rect(bx - 5. * z, y + 23., 2. * z, 74., PAPER * 0.84);
    if k.ready {
        sketch::cut(g, note::TICK, middle, y + 36., 61. * z, -0.143);
        tin::centre(g, middle, y + 71., 22. * z, bw, "Ready!", PAPER * 1.1);
    } else if !single {
        let hh = 43. * z;
        let cap = note::cap_width(g, pick, hh);
        note::key(g, middle - cap * 0.5, y + 41., hh, pick, NAVY);
        tin::centre(g, middle, y + 73., 22. * z, bw, caption, PAPER);
    } else {
        let hh = 49. * z;
        let cw = note::cap_width(g, pick, hh);
        let x = bx + 13. * z;
        note::key(g, x, y + 65., hh, pick, NAVY);
        let sx = x + cw + 13. * z;
        g.typeset(sx, y + 51., 26. * z, caption, PAPER, 0.12, 1., true);
        checkers(g, right - 93. * z, y + 17., 9. * z, 5, PAPER);
    }
    note::tilt(
        g,
        start,
        x + w * 0.5,
        y + 90.,
        if i == 0 { -0.008 } else { 0.009 },
    );
}

fn switch(g: &mut Canvas, count: usize, pad: bool, z: f32, full_screen: Option<bool>) {
    g.gamepad = pad;
    let first = g.data.len();
    let w = 298. * z;
    let x = g.span - 31. - w;
    let y = 35.;
    let h = if full_screen.is_some() { 177. } else { 123. };
    tin::tin(g, [x, y, w, h * z], 26. * z, PAPER, NAVY);
    let seat = if pad {
        "Y"
    } else if count == 1 {
        "2"
    } else {
        "1"
    };
    let prompts = [
        (
            seat,
            if count == 1 {
                "Add player"
            } else {
                "Play solo"
            },
        ),
        (if pad { "Menu" } else { "P" }, "Sound"),
        (
            if pad { "View" } else { "C" },
            if full_screen == Some(true) {
                "Window"
            } else {
                "Full screen"
            },
        ),
    ];
    let rows = if full_screen.is_some() { 3 } else { 2 };
    for (j, prompt) in prompts[..rows].iter().enumerate() {
        note::hints(
            g,
            x + 21. * z,
            y + (34. + j as f32 * 54.) * z,
            w - 44. * z,
            1.079 * z,
            &[*prompt],
        );
    }
    checkers(g, x + w - 70. * z, y + 82. * z, 8. * z, 5, BERRY);
    note::tilt(g, first, x + w * 0.5, y + 0.5 * h * z, 0.013);
}
pub(super) fn show(
    g: &mut Canvas,
    r: &Race,
    cars: &[Car],
    pads: [bool; 2],
    full_screen: Option<bool>,
) {
    let count = r.humans();
    let w = g.span;
    let z = (w / 1585.).min(1.027);
    note::logo(g, 15., 26., (w * 0.201).min(367.));
    switch(g, count, pads[0], z, full_screen);
    let same = count == 2 && r.kit[0].toy == r.kit[1].toy;
    for (i, &pad) in pads[..count].iter().enumerate() {
        let k = r.kit[i];
        let h = [2.023, 2.23, 1.41, 2.191, 1.229, 1.457][k.toy];
        let still = if k.ready {
            0.
        } else {
            0.084 * (r.clock * 3.43 + i as f32).sin()
        };
        let p = g.project(cars[k.toy].root.at + V::Y * (h + still), WHITE);
        if p[3] > 0. {
            let x = w * 0.5 * (1. + p[0] / p[3]) + if same { (i as f32 - 0.5) * 82. } else { 0. };
            let y = (500. - p[1] * 500. / p[3]).max(94.);
            sketch::cut(
                g,
                note::PIN + i as f32,
                x,
                y - 37.,
                80.,
                if i == 0 { -0.06 } else { 0.068 },
            );
            if k.ready {
                sketch::cut(g, note::TICK, x + 32., y - 69., 45., 0.105);
            }
        }
        ticket(g, r, i, pad);
    }
}
