//! Die-cut racing stickers and the hand-drawn route card. This is the same
//! projected triangle interface as the track effects. Units are 1/1000 pane height.
use crate::{car::Car, paint::*, race::*, track::*};
use glam::{Vec3 as V, vec3 as v};
use std::f32::consts::TAU;
const PAPER: C = V::new(1.863, 1.553, 1.132);
const BUTTER: C = V::new(2.06, 1.12, 0.025);
const TANGERINE: C = V::new(1.75, 0.142, 0.006);
const SEA: C = V::new(0.003, 0.302, 0.946);
const NAVY: C = V::new(0.012, 0.029, 0.057);
const SKY: C = V::new(0.167, 0.914, 1.599);
const BERRY: C = V::new(0.929, 0.051, 0.014);
const LIGHT: C = V::new(2.1, 2.1, 1.985);
const TRIM: [C; 2] = [SEA, BERRY];
const SIGNAL: [C; 2] = [SKY, V::new(2.1, 0.349, 0.089)];
const PLAYERS: [&str; 4] = ["P1", "P2", "CPU 1", "CPU 2"];
const MAPS: [&str; 6] = [
    "Pillow Fort",
    "Breakfast Dash",
    "Dandelion Downs",
    "Up & Away",
    "Bubble Rapids",
    "House Cup",
];
const ROUTES: [&str; 6] = [
    "Bedroom",
    "Kitchen",
    "Back garden",
    "Playroom",
    "Bath",
    "Five rooms",
];
const HINTS: [&str; 6] = [
    "Take the ruler or dodge the paw.",
    "Mind the apple or take the ruler.",
    "Race the sprinkler or take the bridge.",
    "Fly through the golden hoop.",
    "Take the foam lane or slip past the ducks.",
    "One lap per room. Win on points.",
];
const FLAGS: [&str; SLOTS] = [
    "1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th", "13th",
    "14th", "15th", "16th", "17th", "18th", "19th", "20th",
];

fn word(g: &mut Canvas, x: f32, y: f32, h: f32, s: &str, c: C) {
    g.text(x, y, h, s, c, 0.);
}
fn mid(g: &mut Canvas, x: f32, y: f32, h: f32, s: &str, c: C) {
    word(g, x - g.width(s, h) * 0.5, y, h, s, c)
}
fn fit(g: &mut Canvas, x: f32, y: f32, h: f32, w: f32, s: &str, c: C) {
    let f = h.min(w / g.width(s, 1.).max(0.001));
    word(g, x, y + (h - f) * 0.5, f, s, c);
}
fn heavy(g: &mut Canvas, x: f32, y: f32, h: f32, s: &str, c: C) {
    g.text(x - 1., y + 0.4, h, s, c, 0.157);
    g.text(x + 0.79, y - 0.473, h, s, c, 0.157);
}
fn sticker(g: &mut Canvas, x: f32, y: f32, h: f32, s: &str, c: C) {
    let x = x - g.width(s, h) * 0.5 - 0.06 * h;
    for j in 0..10 {
        let a = j as f32 * TAU / 10.;
        g.text(
            x + a.sin() * h * 0.089,
            y + a.cos() * h * 0.089 + h * 0.059,
            h,
            s,
            INK,
            0.157,
        );
    }
    heavy(g, x, y, h, s, c)
}
fn paper(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, cut: f32, a: C, b: C) {
    let c = cut.min(w * 0.499).min(h * 0.499);
    let points = [
        (c, 0.),
        (w - c, 0.),
        (w, c),
        (w, h - c),
        (w - c, h),
        (c, h),
        (0., h - c),
        (0., c),
    ];
    let p = |i: usize| {
        let (u, t) = points[i % 8];
        g.p(x + u, y + t, a.lerp(b, t / h))
    };
    let corners = std::array::from_fn::<_, 8, _>(p);
    for i in 1..7 {
        let tri = [corners[0], corners[i], corners[i + 1]];
        g.data.extend(tri)
    }
}
fn tag(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, c: C) {
    g.alpha = 0.52;
    paper(g, x + 3., y + 6., w, h, 9., INK, INK);
    g.alpha = 1.;
    paper(g, x, y, w, h, 9., c, c * 0.78)
}
fn stamp(g: &mut Canvas, x: f32, y: f32, sz: f32, k: &str, c: C) {
    let m = (g.width(k, 0.427 * sz) + 0.431 * sz).max(sz);
    paper(
        g,
        x - m * 0.5,
        y - sz * 0.5 + 3.,
        m,
        sz,
        sz * 0.322,
        NAVY,
        INK,
    );
    paper(
        g,
        x - m * 0.5 + 1.,
        y - sz * 0.5 + 1.,
        m - 2.,
        sz - 3.,
        sz * 0.304,
        c * 1.1,
        c * 0.81,
    );
    mid(
        g,
        x,
        y - 0.223 * sz,
        0.444 * sz,
        k,
        if c == PAPER || c == BUTTER || c == LIME || c == SKY {
            NAVY
        } else {
            LIGHT
        },
    );
}
fn checkers(g: &mut Canvas, x: f32, y: f32, w: f32, count: usize, c: C) {
    for i in 0..count {
        for j in 0..2 {
            if (i + j) % 2 == 0 {
                g.stripe(
                    x + i as f32 * w - j as f32 * w * 0.232,
                    y + j as f32 * w,
                    w + 1.,
                    w + 0.52,
                    w * 0.237,
                    c,
                );
            }
        }
    }
}
fn logo(g: &mut Canvas, x: f32, y: f32, sz: f32) {
    let h = sz * 0.711;
    let w = g.width("FLOOR", h) + g.width("IT!", h) + h * 0.263;
    g.alpha = 0.636;
    g.stripe(
        x - 5.,
        y + sz * 0.337,
        w * 0.932,
        sz * 0.911,
        sz * 0.26,
        INK,
    );
    g.alpha = 1.;
    g.stripe(
        x - 5.,
        y + sz * 0.198,
        w * 0.926,
        sz * 0.919,
        sz * 0.248,
        TANGERINE,
    );
    g.stripe(
        x - 6.,
        y + sz * 0.128,
        w * 0.931,
        sz * 0.899,
        sz * 0.234,
        NAVY,
    );
    for j in 0..3 {
        g.stripe(
            x - 27. + j as f32 * 8.,
            y + 0.27 * sz + j as f32 * sz * 0.206,
            sz * 0.656,
            sz * 0.107,
            sz * 0.048,
            [PAPER, BUTTER, TANGERINE][j],
        );
    }
    let separation = x + g.width("FLOOR", h) + 0.353 * h;
    for (dx, label, color) in [(x + 0.114 * h, "FLOOR", LIGHT), (separation, "IT!", BUTTER)] {
        for j in 0..14 {
            let a = j as f32 * TAU / 14.;
            g.text(
                dx + 0.095 * h * a.cos(),
                y + 0.104 * h + 0.106 * h * a.sin(),
                h,
                label,
                INK,
                0.242,
            );
        }
        for j in 0..4 {
            g.text(
                dx + if j % 2 == 0 { -0.017 } else { 0.017 } * h,
                y + if j > 1 { 0.018 } else { -0.018 } * h,
                h,
                label,
                color,
                0.242,
            );
        }
    }
    checkers(g, x + w * 0.683, y + sz * 0.872, sz * 0.119, 12, PAPER);
}
fn coach(g: &mut Canvas, i: usize, pad: bool, course: usize) {
    let flying = course == 3;
    let on_left = i == 0;
    let cx = g.span * 0.5;
    let txt = if flying && pad {
        "Stick to fly    Tap A to boost    LT brake"
    } else if flying && on_left {
        "WASD fly    Tap F to boost    G brake"
    } else if flying {
        "Arrows fly    Tap Enter to boost    M brake"
    } else if course < 3 && pad {
        "Turn + tap LT to drift    A boost    X horn"
    } else if course < 3 && on_left {
        "A / D + tap S to drift    F boost    Z horn"
    } else if course < 3 {
        "Turn + tap Down to drift    Enter boost    X horn"
    } else if pad {
        "Stick steer    RT gas    LT brake    Tap A to boost"
    } else if on_left {
        "WASD drive    Tap F to boost    P pause"
    } else {
        "Arrows drive    Tap Enter to boost    P pause"
    };
    let c = if on_left { SKY } else { SIGNAL[1] };
    let sz = ((g.span - 102.) / g.width(txt, 1.)).min(21.3);
    let w = g.width(txt, sz) + 43.;
    tag(g, cx - w * 0.5, 193., w, 51., NAVY);
    mid(g, cx, 218. - sz * 0.5, sz, txt, c);
}
fn pin(g: &mut Canvas, at: V, i: usize, ready: bool, offset: f32) {
    let a = g.project(at, WHITE);
    if a[3] <= 0. {
        return;
    }
    let x = g.span * 0.5 * (1. + a[0] / a[3]) + offset;
    let y = (500. - a[1] * 500. / a[3]).max(28.);
    let pos = v(x, y, 0.);
    let mut triangle = |sz: f32, dy: f32, c: C| {
        let p = pos + V::Y * dy;
        let tri = [
            g.p(p.x - sz, p.y - sz, c),
            g.p(p.x + sz, p.y - sz, c),
            g.p(p.x, p.y + sz * 0.4, c),
        ];
        g.data.extend(tri);
    };
    triangle(20., 4., PAPER);
    triangle(15., 3., TRIM[i]);
    tag(g, x - 36., y - 61., 72., 51., PAPER);
    paper(
        g,
        x - 32.,
        y - 58.,
        64.,
        45.,
        6.,
        TRIM[i] * 1.106,
        TRIM[i] * 0.767,
    );
    mid(g, x, y - 46., 22., PLAYERS[i], LIGHT);
    if ready {
        g.rect(x - 24., y - 20., 48., 3., LIME)
    }
}
fn player_card(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let k = r.kit[i];
    let c = TRIM[i];
    let slot = g.span * 0.5;
    let inset = (slot * 0.044).min(50.);
    let w = slot - 2. * inset;
    let x = slot * i as f32 + inset;
    let y = 789.;
    let right = x + w;
    let f = (w / 689.).clamp(0.65, 1.);
    tag(g, x, y, w, 178., PAPER);
    paper(g, x + 5., y + 5., w - 10., 72., 7., c, c * 0.741);
    paper(g, x + 15., y + 15., 62. * f, 52., 7., PAPER, PAPER * 0.814);
    mid(g, x + 15. + 31. * f, y + 27., 26. * f, PLAYERS[i], NAVY);
    let primary = if pad {
        if k.ready { "B" } else { "A" }
    } else if i == 0 {
        if k.ready { "R" } else { "F" }
    } else if k.ready {
        "N"
    } else {
        "Enter"
    };
    let text = if k.ready { "Edit" } else { "Ready" };
    let bw = (if primary == "Enter" { 196. } else { 161. }) * f;
    tag(
        g,
        right - bw - 14.,
        y + 16.,
        bw,
        48.,
        if k.ready { LIME } else { NAVY },
    );
    let key = if primary == "Enter" { 42. } else { 26. };
    stamp(
        g,
        right - bw - 14. + key * f,
        y + 40.,
        36. * f,
        primary,
        if k.ready { PAPER } else { LIME },
    );
    fit(
        g,
        right - bw - 9. + (key * 2. - 3.) * f,
        y + 29.,
        22. * f,
        bw - 2. * key * f - 15.,
        text,
        if k.ready { INK } else { PAPER },
    );
    let sx = x + 23. + 66. * f;
    let title = TOYS[k.toy];
    let sz = (34. * f).min((right - bw - 27. - sx) / g.width(title, 1.));
    heavy(g, sx, y + (80. - sz) * 0.5, sz, title, LIGHT);
    let controls = if pad {
        ["X", "RB", "LT"]
    } else if i == 0 {
        ["G", "E", "Z"]
    } else {
        ["M", "L", "X"]
    };
    let trick = if k.toy == 5 && k.trick == 1 {
        "Mustard"
    } else {
        TRICKS[k.trick]
    };
    let u = [trick, GEAR[k.gear], "Horn"];
    let p = r.players[i];
    let detail = if p.say > 0. && !k.ready {
        p.toast
    } else {
        TALENT[k.toy]
    };
    let springs = if pad {
        "LS"
    } else if i == 0 {
        "Q"
    } else {
        "B"
    };
    let rig = if k.firm { "Firm ride" } else { "Stock ride" };
    fit(
        g,
        x + 20.,
        y + 90.,
        22.1 * f,
        w - 225. * f - 23.,
        detail,
        NAVY,
    );
    stamp(g, right - 158. * f, y + 100., 31. * f, springs, c);
    fit(g, right - 133. * f, y + 90., 21. * f, 118. * f, rig, NAVY);
    for j in 0..3 {
        let s = x + 17. + (w - 24.) * [0., 0.314, 0.683][j];
        let accent = [SEA, BERRY, NAVY][j];
        stamp(g, s + 21. * f, y + 144., 35. * f, controls[j], accent);
        fit(
            g,
            s + 51. * f,
            y + 133.,
            22.56 * f,
            w * [0.301, 0.356, 0.297][j] - 63. * f,
            u[j],
            NAVY,
        );
    }
}
fn toybox(g: &mut Canvas, r: &Race, cars: &[Car], pads: [bool; 2]) {
    let w = g.span;
    logo(g, 62., 35., (w * 0.073).clamp(74., 109.));
    if !r.kit[1].ready {
        tag(g, w - 276., 35., 238., 56., NAVY);
        stamp(g, w - 242., 63., 39., "Y", BUTTER);
        word(g, w - 207., 51., 22.51, "Solo race", PAPER);
    }
    let instruction = if pads[0] && pads[1] {
        "Use the sticks to choose"
    } else if pads[0] {
        "Stick  /  Arrow keys"
    } else {
        "WASD  /  Arrow keys"
    };
    let len = g.width(instruction, 21.) + 41.;
    tag(g, w - len - 38., 108., len, 45., NAVY);
    word(g, w - len - 18., 119., 21., instruction, LIGHT);
    let inspect = match pads {
        [true, true] => "RT  Test bench",
        [false, false] => "Space / U   Test bench",
        _ => "RT / Space / U  Test bench",
    };
    let len = g.width(inspect, 19.) + 40.;
    tag(g, w - len - 38., 166., len, 42., NAVY);
    word(g, w - len - 18., 176., 19., inspect, PAPER);
    let sound = if pads.contains(&true) {
        "Menu   Sound"
    } else {
        "P   Sound"
    };
    let len = g.width(sound, 22.) + 38.;
    tag(g, w - 295. - len, 40., len, 45., NAVY);
    word(g, w - 276. - len, 51., 22., sound, PAPER);
    let same = r.kit[0].toy == r.kit[1].toy;
    for i in 0..2 {
        let k = r.kit[i];
        let car = cars[k.toy];
        let h = [1.761, 2.03, 1.38, 2.16, 1.164, 1.428][k.toy];
        let at = car.root.at + V::Y * (h + (0.098 * (r.clock * 3.99 + i as f32).sin()));
        pin(
            g,
            at,
            i,
            k.ready,
            if same { (i as f32 - 0.5) * 79. } else { 0. },
        );
        player_card(g, r, i, pads[i]);
    }
}
fn inspection(g: &mut Canvas, r: &Race, pad: bool) {
    let b = r.bench;
    let i = b.owner;
    let k = r.kit[i].toy;
    let width = g.span;
    let controls = if pad {
        ["Stick", "LB / RB", "A", "X", "Y", "LT", "RS", "B"]
    } else if i == 0 {
        ["WASD", "T / E", "F", "G", "H", "C", "V", "R"]
    } else {
        ["Arrows", "K / L", "Enter", "M", "J", "I", "O", "N"]
    };
    let badge = if i == 0 {
        "P1   TEST BENCH"
    } else {
        "P2   TEST BENCH"
    };
    tag(g, 34., 32., g.width(badge, 20.) + 40., 44., TRIM[i]);
    word(g, 54., 43., 20., badge, LIGHT);
    let title = TOYS[k];
    let h = 54_f32.min((width - 345.) / g.width(title, 1.));
    sticker(g, g.width(title, h) * 0.5 + 48., 91., h, title, LIGHT);
    let back = format!("{}   Back", controls[7]);
    let backw = g.width(&back, 24.) + 59.;
    tag(g, width - backw - 36., 31., backw, 56., NAVY);
    word(g, width - backw - 7., 45., 24., &back, PAPER);
    let key = if pad {
        "LS"
    } else if i == 0 {
        "Q"
    } else {
        "B"
    };
    let rig = if r.kit[i].firm {
        "Firm springs"
    } else {
        "Stock springs"
    };
    let label_w = g.width(rig, 21.) + 91.;
    tag(g, 37., 166., label_w, 46., NAVY);
    stamp(g, 70., 189., 31., key, SKY);
    word(g, 107., 178., 21., rig, PAPER);
    if b.bump > 0. && !b.inside {
        let d = crate::suspension::TOYS[k];
        // The middle tick is standing height, not half travel. A hanging
        // tyre turns orange so the opposite corner is easy to spot.
        tag(g, 37., 222., label_w, 147., NAVY);
        for j in 0..4 {
            let y = 245. + j as f32 * 33.;
            let x = 99.;
            let w = label_w - 81.;
            let rest = d.drop / (d.up + d.drop);
            let stroke = (d.drop + b.springs.travel[j]) / (d.up + d.drop);
            let colour = if b.springs.contacts & (1 << j) == 0 {
                TANGERINE
            } else if j == b.lifted {
                BUTTER
            } else {
                SKY
            };
            word(g, 50., y - 9., 18., ["FL", "FR", "RL", "RR"][j], PAPER);
            g.rect(x, y - 4., w, 8., INK * 2.7);
            g.rect(x, y - 4., w * stroke.max(0.01), 8., colour);
            g.rect(x + w * rest - 1., y - 10., 2., 20., PAPER);
            g.rect(x + w * stroke - 3., y - 8., 6., 16., colour);
        }
    }
    let label = if b.bump > 0. {
        ["Front left", "Front right", "Rear left", "Rear right"][b.lifted]
    } else if b.running {
        "Full throttle"
    } else if b.springs.brake > 0.12 {
        "Braking"
    } else if b.lights {
        "Lights on"
    } else {
        ""
    };
    if !label.is_empty() {
        let sz = g.width(label, 21.) + 56.;
        tag(g, width - sz - 36., 104., sz, 48., TRIM[i]);
        word(g, width - sz - 8., 116., 21., label, LIGHT);
    }
    let all = if pad {
        "RT"
    } else if i == 0 {
        "Space"
    } else {
        "U"
    };
    let pick = if pad {
        "D-pad L/R"
    } else if i == 0 {
        "Left/Right"
    } else {
        "A/D"
    };
    let latch = if pad {
        "Up/Down"
    } else if i == 0 {
        "Up/Down"
    } else {
        "W/S"
    };
    let joint = crate::suspension::TOYS[k].joints[b.selected];
    let detail = if Bench::panel_count(k) > 1 {
        format!(
            "{all}  {} all     /     {pick}   {}     /     {latch}  Open / close",
            if b.all(k) { "Close" } else { "Open" },
            joint.name
        )
    } else {
        format!(
            "{all}  {} {}",
            if b.all(k) { "Close" } else { "Open" },
            joint.name.to_lowercase()
        )
    };
    let font = 22_f32.min((width - 124.) / g.width(&detail, 1.));
    let detailw = g.width(&detail, font);
    tag(
        g,
        (width - detailw) * 0.5 - 26.,
        831.,
        detailw + 52.,
        49.,
        NAVY,
    );
    word(g, (width - detailw) * 0.5, 843., font, &detail, BUTTER);
    let items = [
        "Look",
        "Car",
        "Gas",
        "Lift wheel",
        "Lights",
        if b.inside { "Outside" } else { "Inside" },
        if b.evening { "Day" } else { "Dusk" },
    ];
    let sizes = std::array::from_fn::<_, 7, _>(|j| {
        g.width(controls[j], 23.) + g.width(items[j], 22.) + 85.
    });
    let full = sizes.iter().sum::<f32>();
    let sc = ((width - 56.) / full).min(1.13);
    let mut x = (width - sc * full) * 0.5;
    for j in 0..items.len() {
        let kk = g.width(controls[j], 23.) + 22.;
        tag(g, x, 949. - 52. * sc, sc * (sizes[j] - 11.), 52. * sc, NAVY);
        paper(
            g,
            x + 10. * sc,
            949. - 44. * sc,
            kk * sc,
            36. * sc,
            7.,
            PAPER,
            PAPER * 0.86,
        );
        word(
            g,
            x + 21. * sc,
            949. - 38. * sc,
            23. * sc,
            controls[j],
            NAVY,
        );
        word(
            g,
            x + (kk + 25.) * sc,
            949. - 37. * sc,
            22. * sc,
            items[j],
            PAPER,
        );
        x += sizes[j] * sc;
    }
}

// Use the very same paper tags as the toy box. Never mark a decoy,
// the other car on an overlapping section of track, or the inside of a bend.
fn chase(g: &mut Canvas, r: &Race, cars: &[Car], i: usize) {
    if r.humans() != 2 || i >= 2 || r.stage != Phase::Run || r.elapsed < 0.7 {
        return;
    }
    let j = 1 - i;
    let [p, q] = [r.players[i], r.players[j]];
    if p.finish.is_some() || q.finish.is_some() {
        return;
    }
    let gap = q.d - p.d;
    let c = cars[j];
    let at = c.root.p(v(0., r.kit[j].roof(r.course) + 0.33, 0.));
    let a = g.project(at, WHITE);
    let z = a[3].max(0.001);
    let x = g.span * 0.5 * (1. + a[0] / z);
    let y = 500. - a[1] * 500. / z;
    let visible = c.active
        && a[3] > 0.3
        && (49.0..g.span - 49.).contains(&x)
        && (217.0..705.).contains(&y)
        && gap.abs() < 27.
        && p.route == q.route
        && p.shortcut == q.shortcut;
    if visible && (gap.abs() > 0.96 || (q.x - p.x).abs() > 1.6) {
        pin(g, at, j, false, 0.);
    }
}
pub fn view(g: &mut Canvas, r: &Race, cars: &[Car], i: usize, pads: [bool; 2], missing: bool) {
    if r.radio.open {
        tape_deck(
            g,
            r,
            i,
            if r.stage == Phase::Box {
                pads.contains(&true)
            } else {
                pads[i]
            },
        );
        return;
    }
    if r.stage == Phase::Bench {
        inspection(g, r, pads[r.bench.owner]);
        return;
    }
    if r.stage == Phase::Box {
        toybox(g, r, cars, pads);
        return;
    }
    if r.stage == Phase::Map {
        paper_map(g, r, pads.iter().any(|a| *a));
        return;
    }
    if r.shared_finish() && g.span >= 1180. {
        finish_photo(g, r, cars);
        results(g, r, i, pads.contains(&true));
        return;
    }
    chase(g, r, cars, i);
    winner_card(g, r, i, pads[i], missing);
}
fn track_ink(g: &mut Canvas, w: &Track, r: &Race, origin: [f32; 2], size: f32, marker: bool) {
    let mut span = [
        f32::INFINITY,
        f32::INFINITY,
        f32::NEG_INFINITY,
        f32::NEG_INFINITY,
    ];
    let path: [[f32; 2]; 101] = std::array::from_fn(|i| {
        let p = w.road(w.length * i as f32 / 100., 0.);
        span = [
            span[0].min(p.x),
            span[1].min(p.z),
            span[2].max(p.x),
            span[3].max(p.z),
        ];
        [p.x, p.z]
    });
    let k = size / (span[2] - span[0]).max(span[3] - span[1]);
    let map = |x: f32, y: f32| {
        [
            origin[0] + k * (x - (span[0] + span[2]) * 0.5),
            origin[1] + k * (y - (span[1] + span[3]) * 0.5),
        ]
    };
    let pts = path.map(|[x, y]| map(x, y));
    for (stroke, color) in [(size * 0.049, INK), (size * 0.024, PAPER)] {
        for j in 0..100 {
            let [x, y] = pts[j];
            let [u, v] = pts[j + 1];
            let f = stroke / (x - u).hypot(y - v).max(0.001);
            let [a, b] = [(y - v) * f, (u - x) * f];
            let [x, y, u, v] = [x - b * 0.363, y + a * 0.363, u + b * 0.363, v - a * 0.363];
            let [p, q, c, d] = [
                g.p(x + a, y + b, color),
                g.p(x - a, y - b, color),
                g.p(u - a, v - b, color),
                g.p(u + a, v + b, color),
            ];
            g.data.extend([p, q, c, c, d, p]);
        }
    }
    let [x, y] = pts[0];
    g.rect(x - 4., y - 7., 8., 14., GOLD);
    if marker {
        for i in (0..r.active()).rev() {
            let p = r.players[i];
            let at = w.route(p.d.min(r.distance()), p.x, p.shortcut).at;
            let [x, y] = map(at.x, at.z);
            let c = if i < r.humans() { SIGNAL[i] } else { PAPER };
            let scale = if i < r.humans() { 0.079 } else { 0.049 };
            g.disc(x, y, size * scale, NAVY, NAVY, false);
            g.disc(x, y, size * scale * 0.726, c, c, false);
        }
    }
}
fn paper_map(g: &mut Canvas, r: &Race, pad: bool) {
    let cx = g.span * 0.5;
    let w = (g.span * 0.331).clamp(456., 632.);
    let x = (g.span * 0.041).max(23.);
    let y = 69.;
    g.alpha = 0.78;
    paper(g, x + 14., y + 17., w, 817., 17., INK, INK);
    g.alpha = 1.;
    paper(g, x, y, w, 816., 17., PAPER, PAPER * 0.906);
    paper(g, x + 6., y + 6., w - 12., 94., 12., NAVY, INK);
    heavy(g, x + 27., y + 31., 36., "Pick a route", LIGHT);
    checkers(g, x + w - 137., y + 39., 13., 8, PAPER);
    for j in 0..6 {
        let top = y + 115. + j as f32 * 84.;
        let active = j == r.map;
        let bg = if active { SEA } else { PAPER * 0.792 };
        paper(g, x + 14., top, w - 28., 78., 8., bg, bg * 0.968);
        stamp(
            g,
            x + 49.,
            top + 38.,
            43.,
            if j == 5 {
                "*"
            } else {
                ["1", "2", "3", "4", "5"][j]
            },
            if active { BUTTER } else { PAPER },
        );
        let color = if active { LIGHT } else { NAVY };
        fit(g, x + 85., top + 12., 25., w - 182., MAPS[j], color);
        word(
            g,
            x + 85.,
            top + 48.,
            16.8,
            ROUTES[j],
            if active { WHITE } else { DARK },
        );
        if j == 5 {
            checkers(g, x + w - 87., top + 27., 13., 4, NAVY)
        } else {
            track_ink(g, &TRACKS[j], r, [x + w - 61., top + 38.], 52., false)
        }
    }
    fit(g, x + 25., y + 645., 21., w - 51., HINTS[r.map], NAVY);
    let rivals = match (r.active(), r.cpu) {
        (SLOTS, _) => "All 20 cars",
        (12, _) => "12 cars",
        (STANDARD, false) => "2 players + 6 toys",
        (STANDARD, true) => "8 cars",
        (4, false) => "2 players + 2 toys",
        (4, true) => "4 cars",
        (_, true) => "Head to head",
        (_, false) => "Just the two of you",
    };
    stamp(
        g,
        x + 49.,
        y + 719.,
        39.,
        if pad { "RB" } else { "E" },
        NAVY,
    );
    fit(
        g,
        x + 89.,
        y + 707.,
        23.5,
        w - if r.extras { 268. } else { 132. },
        rivals,
        NAVY,
    );
    if r.extras {
        stamp(
            g,
            x + w - 139.,
            y + 719.,
            39.,
            if pad { "X" } else { "G" },
            SEA,
        );
        fit(g, x + w - 105., y + 707., 23.5, 83., r.pace.label(), NAVY)
    }
    tag(g, x + 13., y + 754., w - 26., 52., NAVY);
    stamp(
        g,
        x + 49.,
        y + 781.,
        38.,
        if pad { "B" } else { "R" },
        BERRY,
    );
    word(g, x + 83., y + 769., 20., "Back", LIGHT);
    stamp(
        g,
        x + w - 188.,
        y + 781.,
        38.,
        if pad { "A" } else { "F" },
        LIME,
    );
    word(g, x + w - 157., y + 769., 21., "Let's go!", PAPER);
    let mx = (x + w + cx * 2.) * 0.5;
    let car = if r.cpu { "Practice" } else { "Two players" };
    let tagline = format!("{}   /   {}", car, if r.cup { "5 races" } else { "2 laps" });
    tag(g, mx - 225., 880., 450., 58., NAVY);
    mid(g, mx, 896., 23., &tagline, PAPER);
}
fn input_keys(i: usize, pad: bool) -> [&'static str; 2] {
    if pad {
        ["A", "B"]
    } else if i == 0 {
        ["F", "R"]
    } else {
        ["Enter", "N"]
    }
}
fn pause(g: &mut Canvas, r: &Race, i: usize, pad: bool, missing: bool) {
    let cx = g.span * 0.5;
    g.alpha = 0.712;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    let w = g.span.min(661.) * 0.832;
    tag(g, cx - w * 0.5, 162., w, 694., NAVY);
    sticker(
        g,
        cx,
        202.,
        44.,
        if missing { "Pad unplugged" } else { "Pit stop" },
        BUTTER,
    );
    let keys = input_keys(i, pad);
    let controls = if missing {
        "Plug it back in or use the keyboard."
    } else if pad {
        "A boost    B trick    X horn    Y lights"
    } else if i == 0 {
        "F boost    R trick    Z horn    H lights"
    } else {
        "Enter boost    N trick    X horn    J lights"
    };
    let f = (w * 0.881 / g.width(controls, 1.)).min(21.);
    mid(g, cx, 301., f, controls, LIGHT);
    let more = if r.course == 3 && !pad {
        if i == 0 {
            "WASD fly   E gas   G brake   C view   V rear"
        } else {
            "Arrows fly   L gas   M brake   I view   O rear"
        }
    } else if pad {
        "RT gas   LT brake   LB reset   RB view   RS rear"
    } else if i == 0 {
        "WASD drive   T reset    C view    V rear"
    } else {
        "Arrows drive   K reset    I view    O rear"
    };
    mid(
        g,
        cx,
        346.,
        (w * 0.875 / g.width(more, 1.)).min(21.),
        more,
        PAPER,
    );
    for (j, text) in ["Resume", "Restart race", "Pick a route", "Sound", "Toy box"]
        .iter()
        .enumerate()
    {
        let yes = r.pause_choice == j;
        let y = 406. + j as f32 * 72.;
        if yes {
            tag(g, cx - w * 0.442, y - 17., w * 0.884, 58., BUTTER)
        }
        mid(g, cx, y, 25., text, if yes { NAVY } else { PAPER });
    }
    mid(
        g,
        cx,
        787.,
        20.,
        &format!("{}  Select       {}  Back", keys[0], keys[1]),
        PAPER,
    );
}
// A little cassette, made of the same cut paper as the route selector.
fn tape_deck(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let cx = g.span * 0.5;
    let u = g.span.min(710.) / 710.;
    let x = |s: f32| cx + s * u;
    let y = |s: f32| 500. + s * u;
    let music = r.radio;
    let j = r.song();
    let ink = [SEA, BERRY, BLUE, LIME, SEA, BERRY][j];
    g.alpha = 0.613;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    tag(g, x(-309.), y(-392.), 618. * u, 792. * u, NAVY);
    paper(
        g,
        x(-276.),
        y(-355.),
        552. * u,
        221. * u,
        16. * u,
        PAPER,
        PAPER * 0.88,
    );
    // Tape label, five colours of crepe paper and a pair of white spools.
    for (a, c) in [ink, GOLD, BERRY].into_iter().enumerate() {
        g.rect(x(-276.), y(-256. + a as f32 * 18.), 552. * u, 18. * u, c);
    }
    let track = radio::SONGS[j];
    let h = 36_f32.min(411. / g.width(track, 1.));
    sticker(g, cx, y(-330.), h * u, track, BUTTER);
    paper(g, x(-155.), y(-267.), 310. * u, 77. * u, 34. * u, INK, NAVY);
    for side in [-1., 1.] {
        let rx = x(side * 108.);
        let ry = y(-228.);
        g.disc(rx, ry, 30. * u, PAPER, PAPER, false);
        g.disc(rx, ry, 14. * u, INK, INK, false);
        for k in 0..6 {
            let a = music.tape + k as f32 * TAU / 6.;
            g.disc(
                rx + a.cos() * 19. * u,
                ry + a.sin() * 19. * u,
                5. * u,
                INK,
                INK,
                false,
            );
        }
    }
    g.rect(x(-56.), y(-239.), 112. * u, 21. * u, DARK);
    for k in -3..=3 {
        g.rect(
            x(15. * k as f32 - 1.),
            y(-231.),
            2. * u,
            (if k == 0 { 13. } else { 7. }) * u,
            PAPER,
        );
    }
    for sx in [-252., 252.] {
        for sy in [-331., -159.] {
            g.disc(x(sx), y(sy), 7. * u, NAVY, NAVY, false);
            g.rect(x(sx - 4.), y(sy - 1.), 8. * u, 2. * u, PAPER);
        }
    }
    let label = if j == 0 { "TOY BOX" } else { MAPS[j - 1] };
    mid(
        g,
        cx,
        y(-175.),
        21. * u,
        &format!("0{}     /     {}", j + 1, label),
        NAVY,
    );
    for row in 0..5 {
        let active = music.row == row;
        let yc = -66. + row as f32 * 79.;
        let c = if active { NAVY } else { PAPER };
        if active {
            tag(g, x(-276.), y(yc - 33.), 552. * u, 65. * u, BUTTER);
        }
        let name = ["Play", "Music", "Effects", "Master", "Done"][row];
        if row == 4 {
            mid(g, cx, y(yc - 14.), 27. * u, name, c);
            continue;
        }
        word(g, x(-251.), y(yc - 13.), 25. * u, name, c);
        if row == 0 {
            let mode = if music.record == 0 {
                "By room".to_string()
            } else {
                format!("Tape 0{}", music.record)
            };
            mid(
                g,
                x(76.),
                y(yc - 13.),
                25. * u,
                &format!("<    {mode}    >"),
                c,
            );
        } else {
            let v = music.level[row - 1];
            for n in 0..10 {
                let col = if n < v {
                    if active { NAVY } else { SKY }
                } else if active {
                    BUTTER * 0.402
                } else {
                    INK
                };
                g.rect(
                    x(-103. + n as f32 * 26.),
                    y(yc - 12.),
                    20. * u,
                    24. * u,
                    col,
                );
            }
            let value = if v == 0 {
                "Off".to_string()
            } else {
                format!("{}%", v * 10)
            };
            g.right_text(x(253.), y(yc - 12.), 23. * u, &value, c);
        }
    }
    let keys = input_keys(i, pad);
    let select = match music.row {
        0 => "Next",
        4 => "Done",
        _ if music.level[music.row - 1] == 0 => "Unmute",
        _ => "Mute",
    };
    let hint = format!(
        "Left / Right   Change       {}   {}       {}   Back",
        keys[0], select, keys[1]
    );
    mid(
        g,
        cx,
        y(323.),
        u * 20.8_f32.min(544. / g.width(&hint, 1.)),
        &hint,
        LIGHT,
    );
}
fn clock(t: f32) -> String {
    let n = (t * 1000.).round() as u32;
    format!("{}:{:02}.{:03}", n / 60000, n / 1000 % 60, n % 1000)
}

/// The two pads share one photo and one standings sheet after the duel.
pub fn finish_width(span: f32) -> f32 {
    (span * 0.405).clamp(573., 809.)
}

fn finish_photo(g: &mut Canvas, r: &Race, cars: &[Car]) {
    let winner = r.duel_winner();
    let space = g.span - finish_width(g.span) - 47.;
    let cx = space * 0.5;
    let gap = r.players[0]
        .finish
        .zip(r.players[1].finish)
        .map(|(a, b)| (a - b).abs());
    let title = match winner {
        None => "Dead heat!",
        Some(0) if r.winner == Some(0) => "P1 wins it all!",
        Some(1) if r.winner == Some(1) => "P2 wins it all!",
        Some(0) => "P1 takes the duel!",
        Some(_) => "P2 takes the duel!",
    };
    let fs = ((space - 85.) / g.width(title, 1.)).min(73.);
    let col = winner.map_or(BUTTER, |i| SIGNAL[i]);
    sticker(g, cx, 52., fs, title, col);
    if let Some(gap) = gap
        && gap >= 0.0005
    {
        let msg = if gap < 0.25 {
            format!("Photo finish   /   {gap:.3} s")
        } else {
            format!("By {gap:.3} s")
        };
        let m = g.width(&msg, 27.) + 125.;
        tag(g, cx - m / 2., 146., m, 58., NAVY);
        mid(g, cx, 161., 27., &msg, BUTTER);
        for side in [-1., 1.] {
            checkers(g, cx + side * (m / 2. - 31.) - 14., 165., 10., 3, PAPER);
        }
    }
    let mut previous: Option<[f32; 2]> = None;
    for i in [0, 1] {
        let top = cars[i].root.p(v(0., r.kit[i].roof(r.course) + 0.12, 0.));
        let p = g.project(top, WHITE);
        if p[3] < 0.1 {
            continue;
        }
        let (x, y) = (g.span * 0.5 * (1. + p[0] / p[3]), 500. - p[1] * 500. / p[3]);
        if !(53.0..space - 53.).contains(&x) || !(278.0..780.).contains(&y) {
            continue;
        }
        let offset = if let Some([a, b]) = previous
            && (a - x).abs() < 88.
            && (b - y).abs() < 72.
        {
            if x > a { 92. - (x - a) } else { -92. + (a - x) }
        } else {
            0.
        };
        pin(g, top, i, false, offset);
        previous = Some([x, y]);
    }
    // A matched pair of toy-box labels carry the running couch score.
    let width = ((space - 87.) * 0.5).clamp(212., 436.);
    for i in [0, 1] {
        let x = cx + if i == 0 { -width - 8. } else { 8. };
        let y = 830.;
        let p = r.players[i];
        tag(g, x, y, width, 125., PAPER);
        paper(
            g,
            x + 4.,
            y + 4.,
            width - 8.,
            58.,
            7.,
            TRIM[i] * 1.18,
            TRIM[i] * 0.79,
        );
        let name = format!("P{}   {}", i + 1, r.kit[i].name());
        let rank = FLAGS[r.result_rank(i).saturating_sub(1).min(SLOTS - 1)];
        let available = width - 55. - g.width(rank, 24.);
        fit(g, x + 18., y + 18., 27., available, &name, LIGHT);
        g.right_text(
            x + width - 17.,
            y + 20.,
            24.,
            rank,
            if p.place == 1 { BUTTER } else { LIGHT },
        );
        let wins = format!("{} win{}", r.wins[i], if r.wins[i] == 1 { "" } else { "s" });
        fit(g, x + 17., y + 82., 22., width * 0.32, &wins, NAVY);
        let stats = format!(
            "{} boost{}   {} drift{}",
            p.bursts,
            if p.bursts == 1 { "" } else { "s" },
            p.drift.caught,
            if p.drift.caught == 1 { "" } else { "s" }
        );
        let fs = ((width * 0.54) / g.width(&stats, 1.)).min(18.9);
        g.right_text(x + width - 16., y + 93. - fs * 0.5, fs, &stats, NAVY);
    }
}
fn results(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let cx = g.span * 0.5;
    let photo = r.shared_finish() && g.span >= 1180.;
    let w = if photo {
        finish_width(g.span)
    } else {
        (g.span * 0.885).min(711.)
    };
    let cx = if photo { g.span - w * 0.5 - 32. } else { cx };
    let x = cx - w * 0.5;
    if !photo {
        g.alpha = 0.627;
        g.rect(0., 0., g.span, 1000., INK);
        g.alpha = 1.;
    }
    let player = r.players[i];
    let duel = r.humans() == 2 && !r.cup && r.players[..2].iter().all(|p| p.finish.is_some());
    let title = if photo {
        r.track().name
    } else if duel {
        match r.duel_winner() {
            Some(j) if j == i => {
                if i == 0 {
                    "You beat P2!"
                } else {
                    "You beat P1!"
                }
            }
            Some(0) => "P1 wins!",
            Some(_) => "P2 wins!",
            None => "Dead heat!",
        }
    } else {
        r.result_title(i)
    };
    let full = r.active() > 4;
    sticker(
        g,
        cx,
        83.,
        57.,
        title,
        if photo
            || if duel {
                r.duel_winner() == Some(i)
            } else {
                r.headline_rank(i) == 1
            }
        {
            BUTTER
        } else {
            SIGNAL[i]
        },
    );
    tag(
        g,
        x,
        if full { 161. } else { 188. },
        w,
        if full { 811. } else { 666. },
        NAVY,
    );
    let label = if photo {
        format!("Race results    /    {} cars", r.active())
    } else if duel {
        format!("P1   {}    /    {}   P2", r.wins[0], r.wins[1])
    } else if r.cup_final() {
        "House Cup  /  Final standings".to_string()
    } else if r.cup {
        format!("Cup standings  /  {} of 5", r.course + 1)
    } else {
        r.track().name.to_owned()
    };
    mid(g, cx, if full { 181. } else { 215. }, 30., &label, LIGHT);
    if !photo
        && r.humans() == 2
        && let (Some(a), Some(b)) = (r.players[0].finish, r.players[1].finish)
    {
        let gap = (a - b).abs();
        let msg = if gap < 0.0005 {
            "Dead heat!".to_string()
        } else {
            format!(
                "{} by {:.3} s{}",
                if a < b { "P1" } else { "P2" },
                gap,
                if r.cup { " this room" } else { "" }
            )
        };
        mid(g, cx, if full { 880. } else { 756. }, 22., &msg, BUTTER);
    }
    let order = r.results_order();
    for (rank, j) in order[..r.active()].iter().copied().enumerate() {
        if r.active() > STANDARD {
            let per_column = r.active().div_ceil(2);
            let wide = w * 0.5;
            let x = x + (rank / per_column) as f32 * wide;
            let step = (438. / per_column as f32).min(61.);
            let y = 229. + (rank % per_column) as f32 * step;
            let h = step - 4.;
            let p = r.players[j];
            let tint = if j < r.humans() { TRIM[j] } else { DARK };
            paper(g, x + 9., y, wide - 18., h, 6., tint, tint * 0.827);
            stamp(
                g,
                x + 32.,
                y + h * 0.5,
                31.,
                &r.result_rank(j).to_string(),
                if rank == 0 { BUTTER } else { PAPER },
            );
            let time = p.finish.map(clock).unwrap_or_else(|| "--".to_string());
            let name = if j < r.humans() {
                format!("P{}  {}", j + 1, r.kit[j].name())
            } else {
                r.kit[j].name().to_owned()
            };
            let y = y + h * 0.5 - 10.;
            let f = (wide * 0.049).clamp(14.1, 18.);
            let remaining = wide - 88. - g.width(&time, f);
            fit(g, x + 54., y, 19.5, remaining, &name, LIGHT);
            g.right_text(x + wide - 17., y + (20. - f) / 2., f, &time, PAPER);
            continue;
        }
        let y = if full {
            229. + (rank as f32) * 54.
        } else {
            270. + (rank as f32) * 67.
        };
        let p = r.players[j];
        let paint = if j < r.humans() { TRIM[j] } else { DARK };
        paper(
            g,
            x + 13.,
            y,
            w - 26.,
            if full { 49. } else { 59. },
            8.,
            paint,
            paint * 0.824,
        );
        stamp(
            g,
            x + 48.,
            y + if full { 24.5 } else { 29. },
            if full { 36. } else { 39. },
            &r.result_rank(j).to_string(),
            if r.result_rank(j) == 1 { BUTTER } else { PAPER },
        );
        let y = if full { y - 5. } else { y };
        let time = p.finish.map(clock).unwrap_or_else(|| "--".to_string());
        fit(
            g,
            x + 88.,
            y + 18.,
            21.2,
            w - if r.cup { 296. } else { 267. },
            &format!(
                "{}   {}",
                if j < r.humans() { PLAYERS[j] } else { "Toy" },
                r.kit[j].name()
            ),
            LIGHT,
        );
        let right = if r.cup {
            g.right_text(
                x + w - 158.,
                y + 18.,
                21.3,
                &format!("+{}", r.room_points(j)),
                BUTTER,
            );
            format!(
                "{} {}",
                r.total[j],
                if r.total[j] == 1 { "pt" } else { "pts" }
            )
        } else {
            time
        };
        g.right_text(x + w - 30., y + 18., 22., &right, PAPER)
    }
    let choice = if r.more() {
        "Next room"
    } else if r.cup {
        "Race the cup again"
    } else {
        "Rematch"
    };
    for (a, text) in [choice, "Pick a route", "Toy box"]
        .iter()
        .copied()
        .enumerate()
    {
        let y = if full {
            697. + a as f32 * 61.
        } else {
            571. + a as f32 * 68.
        };
        let here = r.result_choice == a;
        if here {
            tag(g, cx - w * 0.442, y - 17., w * 0.884, 58., BUTTER)
        }
        mid(g, cx, y, 25., text, if here { NAVY } else { PAPER });
    }
    if photo {
        mid(
            g,
            cx,
            if full { 909. } else { 794. },
            22.,
            if pad {
                "A   Select        B   Toy box"
            } else {
                "F or Enter   Select        R   Toy box"
            },
            LIGHT,
        );
        return;
    }
    mid(
        g,
        cx,
        if full { 925. } else { 798. },
        18.7,
        &format!(
            "{}   Select       {} boost{}      {} drift{}",
            input_keys(i, pad)[0],
            player.bursts,
            if player.bursts == 1 { "" } else { "s" },
            player.drift.caught,
            if player.drift.caught == 1 { "" } else { "s" }
        ),
        LIGHT,
    )
}
fn power_bar(g: &mut Canvas, meter: f32, boost: C, start: f32, y: f32, width: f32, height: f32) {
    let gap = (width * 0.016).clamp(1.7, 4.);
    let slant = height * 0.231;
    for j in 0..10 {
        let w = width * 0.099;
        let x = start + j as f32 * w;
        g.stripe(x, y, w - gap, height, slant, DARK);
        let fill = (meter * 10. - j as f32).clamp(0., 1.);
        if fill > 0.03 {
            g.stripe(x, y, (w - gap) * fill, height, slant * fill, boost)
        }
    }
}

// One primary action at each thumb. Leave the dashboard visible in first person.
fn controls(g: &mut Canvas, r: &Race, i: usize, keys: [&str; 2]) {
    let p = r.players[i];
    let kit = r.kit[i];
    let ready = p.charged();
    let grid = r.stage == Phase::Grid;
    let waiting = grid && !r.launch_window();
    let label = if waiting {
        "Boost on 1"
    } else if grid && p.ask_timer > 0. {
        "Launch set!"
    } else if grid {
        "Boost now"
    } else if p.burn {
        "Boosting!"
    } else if ready {
        if p.ask_timer > 0. && p.stun > 0. {
            "Queued!"
        } else if r.prev[i].a && r.stage == Phase::Run && p.ask_timer <= 0. {
            "Tap again"
        } else {
            "Boost"
        }
    } else if p.drift.flash > 0. {
        "Drift refill"
    } else if p.tow > 0.54 {
        "Fast refill"
    } else if p.draft > 0.61 {
        "Slipstream"
    } else {
        "Charging"
    };
    let tint = if waiting {
        PAPER
    } else if p.burn {
        BUTTER
    } else if p.drift.flash > 0. {
        BUTTER
    } else if ready {
        LIME
    } else {
        SKY
    };
    let compact = r.seated(i);
    let span = (g.span - 34.).min(1024.);
    let x = (g.span - span) * 0.5;
    let width = span * 0.422;
    let centre = if compact { 952. } else { 931. };
    let height = if compact { 55. } else { 83. };
    let scale = (span / 756.).min(1.);
    let key = if keys[0] == "Enter" { 43. } else { 29. } * scale;
    let dx = key * 2.;
    let row = centre - if compact { 0. } else { 14. };
    tag(g, x, centre - height * 0.5, width, height, NAVY);
    stamp(
        g,
        x + key,
        row,
        36. * scale,
        keys[0],
        if ready && !waiting { LIME } else { DARK },
    );
    let bar = width * 0.342;
    let max = width - dx - if compact { bar + 21. } else { 18. };
    fit(
        g,
        x + dx,
        row - 11.,
        22.,
        max,
        label,
        if ready || p.burn { tint } else { PAPER },
    );
    if compact {
        power_bar(
            g,
            p.meter(kit),
            tint,
            x + width - bar - 11.,
            centre - 9.,
            bar,
            18.,
        );
    } else {
        power_bar(
            g,
            p.meter(kit),
            tint,
            x + 17.,
            centre + 10.,
            width - 32.,
            17.,
        );
    }
    // Speed in the toy's miniature world, in the same units as its gauge.
    let cx = g.span * 0.5;
    let dial = span - 2. * width - 17.;
    tag(
        g,
        cx - dial * 0.5,
        centre - height * 0.5,
        dial,
        height,
        if p.burn {
            BERRY
        } else if p.drift.loose > 0.41 {
            SKY * 0.52
        } else {
            NAVY
        },
    );
    if r.course < 3 && !compact && p.finish.is_none() {
        // A little strip of shift lights sits on the speedo. Even in
        // neutral it shows which engine is responding to this trigger.
        let number = 9;
        let led = dial / number as f32;
        let rev = p.power.rev.clamp(0., 1.02);
        let y = centre - height * 0.5 - 12.;
        for m in 0..number {
            let at = cx - dial * 0.5 + m as f32 * led;
            let col = match m {
                0..=4 => LIME,
                5..=6 => BUTTER,
                _ => TANGERINE,
            };
            g.rect(at, y, led - 1.6, 9., NAVY);
            if rev > (m as f32 + 0.38) / number as f32 {
                g.rect(at + 1., y + 1., led - 3.6, 7., col);
            }
        }
    }
    let speed = format!("{:.0}", p.speed.max(0.) * 3.6);
    let h = if compact { 28. } else { 35. } * scale;
    heavy(
        g,
        cx - g.width(&speed, h) * 0.5 - h * 0.06,
        if compact {
            centre - h * 0.5
        } else {
            centre - h * 0.5 - 10.
        },
        h,
        &speed,
        if p.burn { BUTTER } else { LIGHT },
    );
    if !compact {
        mid(
            g,
            cx,
            centre + 13.,
            15. * scale,
            if p.drift.loose > 0.41 {
                "DRIFT"
            } else {
                "km/h"
            },
            PAPER,
        );
    }
    let right = x + span - width;
    let skill = if kit.mustard() {
        "Mustard"
    } else {
        TRICKS[kit.trick]
    };
    let cooling = p.trick_cd > 0.;
    let wait = if cooling { 71. } else { 13. };
    tag(g, right, centre - height * 0.5, width, height, NAVY);
    stamp(
        g,
        right + 30. * scale,
        centre,
        37. * scale,
        keys[1],
        if cooling { DARK } else { BERRY },
    );
    fit(
        g,
        right + 59. * scale,
        centre - 12.,
        24.,
        width - (59. + wait) * scale,
        skill,
        if cooling { PAPER * 0.62 } else { LIGHT },
    );
    if cooling {
        g.right_text(
            right + width - 13. * scale,
            centre - 10. * scale,
            20. * scale,
            &format!("{:.1}", p.trick_cd),
            PAPER,
        );
    }
}

/// A little enamel wing badge represents the plane on the flight line.
/// Project from the centre of the actual toy, behind and below the lens.
fn pilot(g: &mut Canvas, r: &Race, i: usize) {
    if !r.seated(i) || r.stage != Phase::Run || r.players[i].finish.is_some() {
        return;
    }
    if r.course == 3 {
        let w = r.track();
        let p = r.players[i];
        let f = w.frame(p.d, p.x);
        let point =
            f.at + f.up * (p.rise(w) + 0.311) + f.forward * 12.18 + f.right * (p.dx * 0.196);
        let [u, vv, _, z, ..] = g.project(point, PAPER);
        if z > 0. {
            let x = (0.5 + 0.5 * u / z).clamp(0.19, 0.81) * g.span;
            let y = (500. - 500. * vv / z).clamp(286., 713.);
            let bank = 0.93 * p.bank;
            let point = |distance: f32, h: f32| {
                (
                    x + distance * bank.cos() + h * bank.sin(),
                    y - distance * bank.sin() + h * bank.cos(),
                )
            };
            let mut wing = |dir: f32, radius: f32, edge: f32, c: C| {
                let pixel = |d: f32, h: f32| {
                    let (u, v) = point(dir * d, h);
                    g.p(u, v, c)
                };
                let a = pixel(9., -radius);
                let b = pixel(edge, -radius - 2.);
                let e = pixel(edge - 5., radius - 1.);
                let f = pixel(9., radius + 1.);
                g.data.extend([a, b, e, e, f, a]);
            };
            for side in [-1., 1.] {
                wing(side, 6., 45., NAVY);
                wing(side, 3., 39., PAPER);
            }
            for (size, col) in [(15., NAVY), (11.3, LIGHT), (7.7, TRIM[i]), (3.2, LIGHT)] {
                g.disc(x, y, size, col, col, false);
            }
        }
    }
    // A driver passing the side window can disappear from the field of
    // view of both players at once. Keep their seat colour and number in view.
    if let Some((side, dy, opacity)) = r.alongside(i) {
        let j = 1 - i;
        let x = if side > 0. { g.span - 56. } else { 56. };
        let y = 505. - (dy * 44.).clamp(-182., 182.);
        // Reach paper opacity quickly so white lettering never sits
        // over a half-transparent pale backing during a long pass.
        g.alpha = smooth(opacity * 1.67);
        let tip = |d: f32, h: f32, c: C| g.p(x + side * d, y + h, c);
        let outline = [
            tip(51., 0., PAPER),
            tip(30., -19., PAPER),
            tip(30., 19., PAPER),
        ];
        g.data.extend(outline);
        paper(g, x - 33., y - 23., 66., 46., 10., PAPER, PAPER);
        paper(
            g,
            x - 30.,
            y - 20.,
            60.,
            40.,
            8.,
            TRIM[j] * 1.18,
            TRIM[j] * 0.79,
        );
        mid(g, x, y - 12., 24., PLAYERS[j], LIGHT);
        g.alpha = 1.;
    }
}

fn race_hud(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let p = r.players[i];
    let w = r.track();
    let cx = g.span * 0.5;
    let z = (g.span / 775.).clamp(0.65, 1.);
    let lap = (1 + (p.d.max(0.) / w.length) as usize).min(r.laps());
    let s = w.wrap(p.d);
    let keys = input_keys(i, pad);
    g.alpha = 0.78;
    g.panel(0., 0., g.span, 136., NAVY, INK);
    for q in g.data.iter_mut().rev().take(6) {
        if q[1] < 0.93 {
            q[7] = 0.
        }
    }
    g.alpha = 1.;
    let label = if r.stage == Phase::Grid {
        PLAYERS[i]
    } else {
        FLAGS[p.place.saturating_sub(1).min(SLOTS - 1)]
    };
    tag(g, 21., 22., 126. * z, 73., TRIM[i]);
    sticker(g, 21. + 61. * z, 39., 37. * z, label, LIGHT);
    let x = 32. + 126. * z;
    tag(g, x, 28., 172. * z, 62., NAVY);
    mid(
        g,
        x + 86. * z,
        47.,
        23. * z,
        &format!("Lap {lap} / {}", r.laps()),
        PAPER,
    );
    let x = 26. + 386. * z;
    track_ink(g, w, r, [x, 63.], 78. * z, true);
    let mut gap_end = 0.;
    if r.stage == Phase::Run
        && r.humans() == 2
        && !r.looking_back(i)
        && p.finish.is_none()
        && r.elapsed > 0.85
    {
        let q = r.players[1 - i];
        let gap = q.d - p.d;
        let lengths = (gap.abs() / 2.91).round().max(1.) as i32;
        let other = PLAYERS[1 - i];
        let detail = if q.finish.is_some() {
            format!("{other} finished")
        } else if gap.abs() < 2.12 {
            "Side by side".into()
        } else {
            format!(
                "{other}  {} {} {}",
                lengths,
                if lengths == 1 { "car" } else { "cars" },
                if gap > 0. { "ahead" } else { "back" }
            )
        };
        let size = 20.4 * z;
        let w = g.width(&detail, size) + 33. * z;
        gap_end = 21. + w + 16.;
        tag(
            g,
            21.,
            107. * z + 6.,
            w,
            42. * z,
            if gap.abs() < 2.12 { NAVY } else { TRIM[1 - i] },
        );
        mid(
            g,
            21. + w / 2.,
            118. * z + 6.,
            size,
            &detail,
            if gap.abs() < 2.12 { BUTTER } else { LIGHT },
        );
    }
    if r.looking_back(i) {
        let w = 142. * z;
        tag(g, g.span - 20. - w, 32., w, 52., BUTTER);
        mid(g, g.span - 20. - w * 0.5, 47., 22. * z, "Behind", NAVY);
    }
    controls(g, r, i, keys);
    pilot(g, r, i);
    use crate::race::Guide;
    let guide = r.guide(i);
    let cue: String;
    let below = if p.finish.is_some() {
        Some("Finished!")
    } else if p.contact.retracing {
        Some("Rewinding!")
    } else if w.id < 3
        && (p.x.abs() > 9.5 || p.yaw.abs() > 1.05 || (p.speed < 2. && p.contact.recent > 0.))
    {
        Some(if pad {
            "LB  Reset"
        } else if i == 0 {
            "T  Reset"
        } else {
            "K  Reset"
        })
    } else if p.speed < 0.64 && r.elapsed > 0.87 && r.prev[i].gas < 0.08 && r.prev[i].brake < 0.1 {
        Some(if pad {
            "Hold RT"
        } else if w.id == 3 {
            if i == 0 { "Hold E" } else { "Hold L" }
        } else if i == 0 {
            "Hold W"
        } else {
            "Hold Up"
        })
    } else if let Some(notice) = guide {
        cue = match notice {
            Guide::Snooze if r.looking_back(i) => "Alarm ahead".into(),
            Guide::Snooze => "<  Snooze for both".into(),
            Guide::RewindLeft | Guide::RewindRight if r.looking_back(i) => "Tape ahead".into(),
            Guide::RewindLeft if p.trick_cd < 0.07 => "<  Charge".into(),
            Guide::RewindRight if p.trick_cd < 0.07 => "Charge  >".into(),
            Guide::RewindLeft => "<  Refill trick".into(),
            Guide::RewindRight => "Refill trick  >".into(),
            Guide::Cat if r.looking_back(i) => "Cat ahead!".into(),
            Guide::Cat => "<  Paw! Steer left".into(),
            Guide::Moon if r.looking_back(i) => "Space fork ahead".into(),
            Guide::Moon => "<  Charge    Speed  >".into(),
            Guide::Train if r.looking_back(i) => "Train crossing!".into(),
            Guide::Train => "<   Jump the train".into(),
            Guide::Inside => "Stay left".into(),
            Guide::Cleared => "Past the paw!".into(),
            Guide::Release => "Drop the ruler".into(),
            Guide::Ruler | Guide::Open if r.looking_back(i) => "Ruler ahead".into(),
            Guide::Ruler => "Ruler ahead  >".into(),
            Guide::Open => "Ruler open   >".into(),
        };
        Some(cue.as_str())
    } else if let Some(piece) = r.obstacle_ahead(p)
        && !r.looking_back(i)
    {
        Some(piece.hint(p, w))
    } else if s > w.fork - 48. && s < w.fork {
        Some(if r.looking_back(i) {
            "Fork ahead"
        } else {
            match w.id {
                0 if r.morning.asleep() => "<  Ruler     Safe!  >",
                0 => "<  Ruler     Cat  >",
                1 => "<  Apple     Ruler  >",
                2 => "<  Bridge     Spray  >",
                3 if r.back_lap() => "<  High     Gold below  >",
                3 => "<  Gold above     Low  >",
                _ => "<  Foam     Ducks  >",
            }
        })
    } else if p.say > 0. {
        Some(p.toast)
    } else {
        None
    };
    if let Some(msg) = below
        && r.stage == Phase::Run
    {
        // Keep the road clear of captions. At narrow aspect ratios fall
        // back to a second line. Reserve the right corner for the rear view.
        let room = g.span - 20. - (x + 94. * z);
        let width = g.width(msg, 1.);
        let corner = !r.looking_back(i) && room > width * 21. + 38.;
        let beside = g.span - gap_end - 21.;
        let stack = !corner && gap_end > 0. && beside < width * 19. * z + 38.;
        // Reserve the space the rival label actually used. Do not cover
        // it with the fork choice just when both players need the gap.
        let (sz, top) = if corner {
            (((room - 38.) / width).min(26.), 31.)
        } else {
            let available = if stack || gap_end == 0. {
                g.span - 42.
            } else {
                beside
            };
            let cap = if guide == Some(Guide::Cat) { 34. } else { 29. };
            (
                ((available - 38.) / width).min(cap * z),
                if stack { 167. } else { 108. },
            )
        };
        let span = g.width(msg, sz) + 38.;
        let cx = if corner || (!stack && gap_end > 0.) {
            g.span - 21. - span * 0.5
        } else {
            cx
        };
        tag(
            g,
            cx - span * 0.5,
            top,
            span,
            58.,
            match guide {
                Some(Guide::Cat) => BERRY,
                Some(Guide::Cleared | Guide::Open) => LIME,
                _ => NAVY,
            },
        );
        mid(
            g,
            cx,
            top + 29. - sz * 0.5,
            sz,
            msg,
            match guide {
                Some(Guide::Cat) => LIGHT,
                Some(Guide::Cleared | Guide::Open) => INK,
                _ => BUTTER,
            },
        );
    }
    if r.stage == Phase::Grid {
        let n = (r.countdown.ceil() as usize).clamp(1, 3);
        let h = 121. + r.countdown.fract() * 29.;
        let cue = if r.launch_window() { LIME } else { BUTTER };
        sticker(g, cx, 334., h, ["1", "2", "3"][n - 1], cue);
        if r.humans() == 2 && !r.cup && r.wins != [0, 0] {
            // Carry the couch score over from the photo. The live gap
            // takes this same spot once the cars clear the start.
            let [a, b] = r.wins;
            let (line, color) = if a == b {
                (format!("Tied  {a} - {b}"), NAVY)
            } else if a > b {
                (format!("P1 leads  {a} - {b}"), TRIM[0])
            } else {
                (format!("P2 leads  {b} - {a}"), TRIM[1])
            };
            let size = 20.4 * z;
            let width = g.width(&line, size) + 33. * z;
            tag(g, 21., 107. * z + 6., width, 42. * z, color);
            mid(g, 21. + width / 2., 118. * z + 6., size, &line, LIGHT);
        }
        coach(g, i, pad, w.id);
        let pedal = if pad {
            "Hold RT to drive"
        } else if w.id == 3 {
            if i == 0 {
                "Hold E to fly"
            } else {
                "Hold L to fly"
            }
        } else if i == 0 {
            "Hold W to drive"
        } else {
            "Hold Up to drive"
        };
        tag(g, cx - 159., 567., 318., 58., TRIM[i]);
        mid(g, cx, 582., 25.7, pedal, LIGHT);
    } else if r.elapsed < 0.655 {
        sticker(g, cx, 279., 84. - r.elapsed * 31., "Go!", LIME)
    }
}

fn winner_card(g: &mut Canvas, r: &Race, i: usize, pad: bool, missing: bool) {
    match r.stage {
        Phase::Pause => pause(g, r, i, pad, missing),
        Phase::Results => results(g, r, i, pad),
        Phase::Grid | Phase::Run => race_hud(g, r, i, pad),
        _ => {}
    }
    if r.humans() == 2 {
        g.rect(if i == 0 { g.span - 3. } else { 0. }, 0., 3., 1000., INK);
    }
}
