//! A drawing of the toy you're holding, stuck to a scrap of school paper.
use super::{notebook as note, stationery as paper, *};

fn ticket(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let k = r.kit[i];
    let single = r.humans() == 1;
    let cx = g.span * 0.5;
    let w = if single {
        (g.span - 78.).min(963.)
    } else {
        (cx - 49.).min(824.)
    };
    let x = if single {
        cx - w * 0.5
    } else if i == 0 {
        cx - w - 14.
    } else {
        cx + 14.
    };
    let z = (w / 741.).min(1.09);
    let y = 801.;
    let right = x + w;
    let ink = note::PENS[i];
    let start = g.data.len();
    note::slip(g, x, y, w, 173., PAPER * 1.135);
    let pos = x + 154. * z;
    let a = g.alpha;
    g.alpha = a * 0.36;
    for h in [68., 113.] {
        g.rect(pos - 6., y + h, right - pos - 11., 1.62, SEA);
    }
    for dx in [12., 16.] {
        g.rect(pos - dx, y + 8., 1.43, 155., BERRY);
    }
    g.alpha = a;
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
    // In split screen stack the key and action on the right, so even
    // "Special Delivery" can be read from across the room.
    let bw = if single {
        note::cap_width(g, pick, 46.) + g.width(caption, 25.) + 47.
    } else {
        145.
    } * z;
    let bx = right - bw - 21. * z;
    let title = TOYS[k.toy];
    note::title(
        g,
        pos + 5. * z,
        y + 21.,
        37. * z,
        bx - pos - 19. * z,
        title,
        ink,
    );
    fit(
        g,
        pos + 8. * z,
        y + 79.,
        23.2 * z,
        bx - pos - 6.,
        TALENT[k.toy],
        NAVY,
    );
    let (key, verb) = if k.ready {
        (pick, "Change")
    } else {
        (browse, "Pick")
    };
    note::hints(
        g,
        pos + 6.,
        y + 141.,
        right - pos - 35. * z,
        z,
        &[(key, verb), (horn, "Honk"), (bench, "Garage")],
    );
    if !single {
        let middle = bx + bw * 0.5;
        if k.ready {
            paper::cut(g, note::TICK, middle, y + 38., 62. * z, -0.143);
            note::centred(g, middle, y + 74., 24. * z, bw, "Ready!", note::GREEN_PEN);
        } else {
            let hh = 46. * z;
            let cap = note::cap_width(g, pick, hh);
            note::key(g, middle - cap * 0.5, y + 40., hh, pick, NAVY);
            paper::mark(g, bx, y + 69., bw, 39. * z, BUTTER * 1.23);
            mid(g, middle, y + 69. + 7. * z, 25. * z, caption, NAVY);
        }
    } else if k.ready {
        paper::cut(g, note::TICK, bx + bw * 0.28, y + 56., 74. * z, -0.143);
        note::title(
            g,
            bx + bw * 0.47,
            y + 44.,
            25. * z,
            bw * 0.55,
            "Ready!",
            note::GREEN_PEN,
        );
    } else {
        note::choice(g, bx, y + 58., bw, 61. * z, pick, caption, NAVY);
    }
    paper::cut(
        g,
        note::CAR + k.toy as f32,
        x + 68. * z,
        y + 83.,
        179. * z,
        -0.084,
    );
    paper::tape(g, x + 17. * z, y + 15., 87. * z, -0.57);
    paper::tape(g, right - 33. * z, y + 8., 93. * z, 0.41);
    note::tilt(
        g,
        start,
        x + w * 0.5,
        y + 85.,
        if i == 0 { -0.013 } else { 0.016 },
    );
}

fn scrap(g: &mut Canvas, count: usize, pad: bool, z: f32) {
    let first = g.data.len();
    let w = 286. * z;
    let left = g.span - 31. - w;
    let y = 40.;
    note::slip(g, left, y, w, 124. * z, V::new(2.07, 1.76, 1.10));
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
    ];
    for (j, prompt) in prompts.iter().enumerate() {
        note::hints(
            g,
            left + 28. * z,
            y + (36. + j as f32 * 54.) * z,
            w - 48. * z,
            1.064 * z,
            &[*prompt],
        );
    }
    paper::tape(g, left + 41. * z, y - 4. * z, 99. * z, -0.19);
    note::tilt(g, first, left + w * 0.5, y + 61. * z, 0.036);
}

pub(super) fn show(g: &mut Canvas, r: &Race, cars: &[Car], pads: [bool; 2]) {
    let count = r.humans();
    let w = g.span;
    let z = (w / 1585.).min(1.027);
    note::logo(g, 30., 31., (w * 0.181).min(333.));
    scrap(g, count, pads[0], z);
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
            paper::cut(
                g,
                note::PIN + i as f32,
                x,
                y - 37.,
                80.,
                if i == 0 { -0.06 } else { 0.068 },
            );
            if k.ready {
                paper::cut(g, note::TICK, x + 32., y - 69., 45., 0.105);
            }
        }
        ticket(g, r, i, pad);
    }
}
