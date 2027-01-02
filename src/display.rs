//! Die-cut racing stickers and the hand-drawn route card. This is the same
//! projected triangle interface as the track effects. Units are 1/1000 pane height.
use crate::{car::Car, paint::*, race::*, track::*};
use glam::{Vec3 as V, vec3 as v};
use std::f32::consts::TAU;
mod arrival;
mod dash;
mod notebook;
mod pit;
mod scorecard;
mod stationery;
mod tickets;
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
fn key_width(g: &Canvas, key: &str, height: f32) -> f32 {
    (g.width(key, 0.427 * height) + 0.431 * height).max(height)
}
fn stamp(g: &mut Canvas, x: f32, y: f32, sz: f32, k: &str, c: C) {
    let m = key_width(g, k, sz);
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
fn coach(g: &mut Canvas, i: usize, pad: bool, course: usize) {
    let flying = course == 3;
    let on_left = i == 0;
    let cx = g.span * 0.5;
    let txt = if flying && pad {
        "Stick to fly    Hold A to boost    LT brake"
    } else if flying && on_left {
        "WASD fly    Hold Space to boost    G brake"
    } else if flying {
        "Arrows fly    Hold K to boost    M brake"
    } else if course < 3 && pad {
        "Turn + tap LT to drift    Hold A to boost    X horn"
    } else if course < 3 && on_left {
        "A/D steer   Shift drift   Hold Space to boost"
    } else if course < 3 {
        "Arrows steer   J drift   Hold K to boost"
    } else if pad {
        "Stick steer    RT gas    LT brake    Hold A to boost"
    } else if on_left {
        "WASD drive    Hold Space to boost    Esc pause"
    } else {
        "Arrows drive    Hold K to boost    Esc pause"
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
    let y = (500. - a[1] * 500. / a[3]).max(74.);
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
fn inspection(g: &mut Canvas, r: &Race, pad: bool) {
    use notebook as note;
    use stationery as page;
    let b = r.bench;
    let i = b.owner;
    let k = r.kit[i].toy;
    let width = g.span;
    let controls = if pad {
        ["Stick", "LB / RB", "A", "X", "Y", "LT", "RS", "B"]
    } else {
        ["WASD", "Q / E", "Space", "G", "H", "C", "V", "Esc"]
    };
    let ink = note::PENS[i];
    let start = g.data.len();
    let w = (note::measure(TOYS[k], 32.) + 147.).clamp(394., (width * 0.473).clamp(394., 583.));
    note::slip(g, 32., 36., w, 134., PAPER * 1.1);
    page::cut(g, note::CAR + k as f32, 78., 93., 139., -0.108);
    page::tape(g, 100., 42., 99., 0.152);
    note::title(g, 146., 60., 31., w - 137., TOYS[k], ink);
    let rig = if b.firm {
        "Firm springs"
    } else {
        "Stock springs"
    };
    note::hints(
        g,
        146.,
        130.,
        w - 136.,
        1.,
        &[(if pad { "LS" } else { "Shift" }, rig)],
    );
    note::tilt(g, start, 33. + w * 0.5, 121., -0.024);

    let back = if pad { 173. } else { 205. };
    let start = g.data.len();
    note::slip(g, width - back - 41., 40., back, 69., PAPER * 1.11);
    note::hints(
        g,
        width - back - 16.,
        75.,
        back - 42.,
        1.099,
        &[(controls[7], "Back")],
    );
    page::tape(g, width - 52., 49., 81., 0.54);
    note::tilt(g, start, width - 145., 77., 0.036);
    if b.bump > 0. && !b.inside {
        let d = crate::suspension::TOYS[k];
        // The middle tick is standing height, not half travel. A hanging
        // tyre turns orange so the opposite corner is easy to spot.
        note::slip(g, 42., 177., 263., 159., PAPER);
        for j in 0..4 {
            let y = 207. + j as f32 * 33.;
            let x = 108.;
            let w = 175.;
            let rest = d.drop / (d.up + d.drop);
            let stroke = (d.drop + b.springs.travel[j]) / (d.up + d.drop);
            let colour = if b.springs.contacts & (1 << j) == 0 {
                TANGERINE
            } else if j == b.lifted {
                note::RED_PEN
            } else {
                note::BLUE_PEN
            };
            word(g, 60., y - 9., 18., ["FL", "FR", "RL", "RR"][j], NAVY);
            g.rect(x, y - 4., w, 8., PAPER * 0.608);
            g.rect(x, y - 4., w * stroke.max(0.01), 8., colour);
            g.rect(x + w * rest - 1., y - 10., 2., 20., NAVY);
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
        let sz = note::measure(label, 21.) + 53.;
        note::slip(
            g,
            width - sz - 45.,
            133.,
            sz,
            56.,
            V::new(1.98, 1.58, 0.455),
        );
        note::centred(g, width - sz * 0.5 - 45., 151., 21., sz - 28., label, NAVY);
    }
    let center = width * 0.5;
    let all = if pad { "RT" } else { "B" };
    let pick = if pad { "D-pad L/R" } else { "Left/Right" };
    let joint = crate::suspension::TOYS[k].joints[b.selected];
    let many = Bench::panel_count(k) > 1;
    let action = if b.all(k) { "Close" } else { "Open" };
    let what = if many {
        "all".to_owned()
    } else {
        joint.name.to_lowercase()
    };
    let command = format!("{action} {what}");
    let row = [
        (all, command.as_str()),
        (pick, joint.name),
        ("Up/Down", "Open / close"),
    ];
    let first = g.data.len();
    let w = (width - 82.).min(1465.);
    let left = center - w * 0.5;
    let narrow = w < 1164.;
    let mid_y = if narrow { 811. } else { 863. };
    note::slip(g, left, mid_y - 40., w, 979. - mid_y + 40., PAPER * 1.107);
    let area = if many { w.min(998.) - 86. } else { 280. };
    note::hints(
        g,
        center - area * 0.5,
        mid_y,
        area,
        1.07,
        &row[..if many { 3 } else { 1 }],
    );
    let row = [
        (controls[0], "Look"),
        (controls[1], "Car"),
        (controls[2], "Gas"),
        (controls[3], "Lift wheel"),
        (controls[4], "Lights"),
        (controls[5], if b.inside { "Outside" } else { "Inside" }),
        (controls[6], if b.evening { "Day" } else { "Dusk" }),
    ];
    let a = g.alpha;
    g.alpha = 0.36;
    g.rect(left + 27., mid_y + 34., w - 54., 1.64, SEA);
    g.alpha = a;
    if narrow {
        note::hints(g, left + 41., mid_y + 69., w - 82., 1., &row[..4]);
        let line = w.min(755.) - 82.;
        note::hints(g, center - line * 0.5, mid_y + 128., line, 1., &row[4..]);
    } else {
        note::hints(g, left + 40., mid_y + 72., w - 80., 1.052, &row);
    }
    page::tape(g, left + 35., mid_y - 28., 107., -0.54);
    page::tape(g, left + w - 35., mid_y - 28., 107., 0.54);
    note::tilt(g, first, center, 902., 0.007);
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
    // A close drafter can be inside the chase boom. The car fades
    // per lens. Don't label our own roof as the other player's toy.
    let occluded = if r.course == 0 && !r.cockpit(i) {
        let own = cars[i].root;
        let roof = r.kit[i].roof(0);
        let b = g.project(own.p(v(0., roof + 0.12, 0.)), WHITE);
        let span = g.focus * r.kit[i].footprint()[0] * 1.18 / b[3].max(0.1);
        let centre = g.span * 0.5 * (1. + b[0] / b[3].max(0.1));
        let top = 500. - b[1] * 500. / b[3].max(0.1);
        z < b[3] + 1.7 && (x - centre).abs() < span + 33. && y > top - 14.
    } else {
        false
    };
    if visible && !occluded && (gap.abs() > 0.96 || (q.x - p.x).abs() > 1.6) {
        pin(g, at, j, false, 0.);
    }
}
pub fn view(
    g: &mut Canvas,
    r: &Race,
    cars: &[Car],
    i: usize,
    pads: [bool; 2],
    missing: bool,
    split: Option<f32>,
) {
    if r.radio.open {
        tape_deck(g, r, i, pads[i]);
        return;
    }
    if r.stage == Phase::Bench {
        inspection(g, r, pads[r.bench.owner]);
        return;
    }
    if r.stage == Phase::Box {
        tickets::show(g, r, cars, pads);
        return;
    }
    if r.stage == Phase::Map {
        paper_map(g, r, pads);
        return;
    }
    if r.flagged() {
        arrival::replay(g, r);
        return;
    }
    if r.stage == Phase::Run && r.course == 0 && r.players[i].finish.is_some() {
        arrival::watch(g, r, i);
        return;
    }
    if r.shared_finish() && g.span >= 1180. {
        if r.flag_time > 0. {
            arrival::paper_bits(g, r.hold + flag::DURATION - flag::FREEZE);
        }
        finish_photo(g, r, cars);
        scorecard::show(g, r, 0, pads[0], true);
        return;
    }
    chase(g, r, cars, i);
    winner_card(g, r, i, pads[i], missing, split);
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
            let at = p.frame(w).at;
            let [x, y] = map(at.x, at.z);
            let c = if i < r.humans() { SIGNAL[i] } else { PAPER };
            let scale = if i < r.humans() { 0.079 } else { 0.049 };
            g.disc(x, y, size * scale, NAVY, NAVY, false);
            g.disc(x, y, size * scale * 0.726, c, c, false);
        }
    }
}
pub(crate) fn route_edge(span: f32) -> f32 {
    (span * 0.331).clamp(456., 632.) + (span * 0.041).max(23.)
}
fn paper_map(g: &mut Canvas, r: &Race, pads: [bool; 2]) {
    use notebook as note;
    use stationery as page;
    let pad = pads[0];
    let x = (g.span * 0.041).max(23.);
    let w = route_edge(g.span) - x;
    let y = 73.;
    let start = g.data.len();
    page::page(g, x, y, w, 831.);
    page::tape(g, x + w * 0.21, y - 1., 138., -0.048);
    page::cut(g, page::FLAG, x + w - 62., y + 53., 108., 0.154);
    note::title(
        g,
        x + 32.,
        y + 37.,
        39.,
        w - 153.,
        "Pick a route",
        note::BLUE_PEN,
    );
    page::ruled(g, x + 1., y + 111., w - 2., 504., 84.);
    for j in 0..6 {
        let top = y + 115. + j as f32 * 84.;
        let active = j == r.map;
        if active {
            page::mark(g, x + 7., top - 2., w - 14., 80., BUTTER * 1.22);
        }
        let pen = if active { note::BLUE_PEN } else { NAVY };
        if j == 5 {
            page::cut(g, page::CUP, x + 50., top + 38., 58., -0.112);
        } else {
            note::centred(
                g,
                x + 50.,
                top + 24.,
                27.,
                43.,
                ["1", "2", "3", "4", "5"][j],
                note::RED_PEN,
            );
        }
        fit(
            g,
            x + 85.,
            top + 8.,
            if active { 28. } else { 25. },
            w - 182.,
            MAPS[j],
            pen,
        );
        let length = if j == 5 { "5 races" } else { "2 laps" };
        let row = if active {
            format!("{}   /   {length}", ROUTES[j])
        } else {
            ROUTES[j].into()
        };
        fit(
            g,
            x + 85.,
            top + 48.,
            if active { 19.1 } else { 17.4 },
            w - 175.,
            &row,
            DARK,
        );
        if j == 5 {
            checkers(g, x + w - 87., top + 27., 13., 4, NAVY)
        } else {
            track_ink(g, &TRACKS[j], r, [x + w - 61., top + 38.], 52., false);
        }
    }
    fit(g, x + 27., y + 633., 21., w - 50., HINTS[r.map], NAVY);
    let rivals = match (r.active(), r.cpu) {
        (SLOTS, _) => "All 20 cars",
        (12, _) => "12 cars",
        (STANDARD, _) => "8 cars",
        (4, _) => "4 cars",
        (_, true) => "One rival",
        (_, false) => "Just the two of you",
    };
    let cell = |g: &mut Canvas, left: f32, len: f32, cap: &str, field: &str, label: &str| {
        let sz = note::key(g, left, y + 708., 45., cap, note::BLUE_PEN);
        let t = left + sz + 12.;
        word(g, t, y + 678., 17.9, field, note::BLUE_PEN);
        fit(g, t, y + 706., 23., len - sz - 19., label, NAVY);
    };
    let card = if r.extras { w * 0.5 - 22. } else { w - 53. };
    cell(
        g,
        x + 25.,
        card,
        if pad { "RB" } else { "E" },
        "Grid",
        rivals,
    );
    if r.extras {
        cell(
            g,
            x + w * 0.5 + 4.,
            card,
            if pad { "X" } else { "Tab" },
            "Pace",
            r.pace.label(),
        );
    }
    let [pick, back] = input_keys(0, pad, r.cpu);
    let kw = note::key(g, x + 25., y + 782., 44., back, NAVY);
    word(g, x + 36. + kw, y + 771., 22., "Back", NAVY);
    let cw = (w - 202.).min(280.);
    note::choice(g, x + w - cw - 26., y + 783., cw, 55., pick, "Race!", NAVY);
    note::tilt(g, start, x + w * 0.5, y + 411., -0.015);
    pit::ready(g, r, pads, (x + w + g.span) * 0.5);
}
fn input_keys(i: usize, pad: bool, solo: bool) -> [&'static str; 2] {
    if pad {
        ["A", "B"]
    } else if i == 0 && !solo {
        ["Space", "Esc"]
    } else {
        ["Return", "Esc"]
    }
}
// A little cassette, made of the same cut paper as the route selector.
fn tape_deck(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    use notebook as note;
    use stationery as page;
    let cx = g.span * 0.5;
    let u = ((g.span - 52.) / 642.).min(1.);
    let x = |s: f32| cx + s * u;
    let y = |s: f32| 500. + s * u;
    let music = r.radio;
    g.alpha = 0.51;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    let at = g.data.len();
    page::page(g, x(-303.), y(-257.), 606. * u, 697. * u);
    page::ruled(g, x(-301.), y(-55.), 602. * u, 385. * u, 77. * u);
    page::tape(g, x(253.), y(-245.), 157. * u, 0.391);
    let room = if r.song() == 0 {
        "Toy box"
    } else {
        MAPS[r.song() - 1]
    };
    note::title(
        g,
        x(-249.),
        y(-116.),
        33. * u,
        203. * u,
        "Sound",
        note::BLUE_PEN,
    );
    let s = (254. / g.width(room, 1.)).min(23.);
    g.right_text(x(253.), y(-109.), s * u, room, NAVY);
    for row in 0..5 {
        let cy = -16. + row as f32 * 77.;
        let active = music.row == row;
        if active {
            page::mark(g, x(-276.), y(cy - 33.), 557. * u, 67. * u, BUTTER * 1.128);
        }
        let name = ["Play", "Music", "Effects", "Master", "Done"][row];
        if row == 4 {
            mid(g, cx, y(cy - 13.), 26. * u, name, NAVY);
            continue;
        }
        word(g, x(-251.), y(cy - 12.5), 25. * u, name, NAVY);
        if row == 0 {
            let mode = if music.record == 0 {
                "By room".to_string()
            } else {
                format!("Tape 0{}", music.record)
            };
            mid(
                g,
                x(88.),
                y(cy - 12.),
                24. * u,
                &format!("<   {mode}   >"),
                note::BLUE_PEN,
            );
        } else {
            let v = music.level[row - 1];
            for n in 0..10 {
                let col = if n < v { note::BLUE_PEN } else { PAPER * 0.514 };
                let tx = x(-103. + n as f32 * 26.);
                let h = 30. + (n % 3) as f32 * 2.;
                let first = g.data.len();
                page::mark(g, tx, y(cy - h * 0.5), 18. * u, h * u, col);
                note::tilt(
                    g,
                    first,
                    tx + 9. * u,
                    y(cy),
                    0.139 + 0.05 * noise(n as i32 * 9),
                );
            }
            let value = if v == 0 {
                "Off".to_string()
            } else {
                format!("{}%", v * 10)
            };
            g.right_text(x(253.), y(cy - 11.), 22. * u, &value, NAVY);
        }
    }
    let keys = input_keys(i, pad, r.cpu);
    let select = match music.row {
        0 => "Next",
        4 => "Done",
        _ if music.level[music.row - 1] == 0 => "Unmute",
        _ => "Mute",
    };
    note::hints(
        g,
        x(-263.),
        y(381.),
        534. * u,
        u,
        &[
            (if pad { "Stick" } else { "Arrows" }, "Change"),
            (keys[0], select),
            (keys[1], "Back"),
        ],
    );
    note::tilt(g, at, cx, 500., 0.015);
    note::cassette(g, r, cx, y(-456.), 475. * u);
    page::tape(g, x(-183.), y(-422.), 127. * u, -0.409);
}
fn clock(t: f32) -> String {
    let n = flag::ms(t);
    format!("{}:{:02}.{:03}", n / 60000, n / 1000 % 60, n % 1000)
}

/// The two pads share one photo and one standings sheet after the duel.
pub fn finish_width(span: f32, grid: usize) -> f32 {
    if grid > STANDARD {
        (span * 0.49).clamp(573., 852.)
    } else {
        (span * 0.405).clamp(573., 809.)
    }
}

fn finish_photo(g: &mut Canvas, r: &Race, cars: &[Car]) {
    let space = g.span - finish_width(g.span, r.active()) - 47.;
    let cx = space * 0.5;
    use notebook as note;
    let title = arrival::heading(r).0;
    let head = g.data.len();
    let seat = r.duel_winner().unwrap_or(0);
    let fs = ((space - 117.) / note::measure(title, 1.)).min(55.);
    let w = note::measure(title, fs) + 71.;
    note::slip(g, cx - w * 0.5, 39., w, 109., PAPER * 1.12);
    note::centred(g, cx, 94. - fs * 0.5, fs, w - 51., title, note::PENS[seat]);
    stationery::tape(g, cx - w * 0.5 + 17., 58., 101., -0.607);
    note::tilt(g, head, cx, 91., -0.027);
    let margin = if r.cpu {
        r.players[0].finish.map(clock)
    } else {
        r.margin().filter(|s| *s >= 0.0005).map(|s| {
            if s < 0.25 {
                format!("Photo finish   /   {s:.3} s")
            } else {
                format!("By {s:.3} s")
            }
        })
    };
    if let Some(text) = margin {
        let at = g.data.len();
        let h = 26_f32.min((space - 119.) / g.width(&text, 1.));
        let m = g.width(&text, h) + 73.;
        note::slip(g, cx - m * 0.5, 141., m, 58., V::new(1.94, 1.58, 0.473));
        mid(g, cx, 169. - h * 0.5, h, &text, NAVY);
        note::tilt(g, at, cx, 176., 0.022);
    }
    if r.cpu {
        arrival::solo(g, r, cx, space);
        return;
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
        stationery::cut(
            g,
            note::PIN + i as f32,
            x + offset,
            y - 32.,
            74.,
            if i == 0 { -0.057 } else { 0.081 },
        );
        previous = Some([x, y]);
    }
    // The pair of slips below the finish photo keeps the couch score.
    let width = ((space - 65.) * 0.5).clamp(196., 456.);
    for i in [0, 1] {
        let x = cx + if i == 0 { -width - 9. } else { 9. };
        let y = 823.;
        let first = g.data.len();
        let p = r.players[i];
        note::slip(g, x, y, width, 129., PAPER * 1.113);
        let rank = FLAGS[r.result_rank(i).saturating_sub(1).min(SLOTS - 1)];
        let fs = 22f32.min(width * 0.078);
        let pen = note::PENS[i];
        if width > 311. {
            note::title(
                g,
                x + 21.,
                y + 23.,
                28.,
                width - g.width(rank, fs) - 52.,
                r.kit[i].name(),
                pen,
            );
            g.right_text(x + width - 18., y + 26., fs, rank, pen);
        } else {
            note::title(g, x + 20., y + 23., 24., width - 41., r.kit[i].name(), pen);
        }
        let a = g.alpha;
        g.alpha *= 0.32;
        g.rect(x + 10., y + 64., width - 21., 1.93, SEA);
        g.alpha = a;
        if r.result_rank(i) == 1 {
            stationery::cut(g, stationery::MEDAL, x + width - 34., y - 28., 103., 0.144);
        }
        stationery::tape(g, x + 13., y + 6., 78., -0.524);
        let wins = format!("{} win{}", r.wins[i], if r.wins[i] == 1 { "" } else { "s" });
        fit(g, x + 18., y + 83., 21.3, width * 0.32, &wins, NAVY);
        let stats = if let Some(t) = p.finish.filter(|_| p.last_lap > 0.) {
            let lap = flag::ms(p.last_lap);
            let best = lap.min(flag::ms(t).saturating_sub(lap));
            format!("Best lap   {}.{:03}", best / 1000, best % 1000)
        } else {
            p.finish.map(clock).unwrap_or_default()
        };
        if !stats.is_empty() {
            let fs = ((width * 0.54) / g.width(&stats, 1.)).min(20.);
            g.right_text(x + width - 16., y + 93. - fs * 0.5, fs, &stats, NAVY);
        }
        note::tilt(
            g,
            first,
            x + width * 0.5,
            y + 64.,
            if i == 0 { -0.021 } else { 0.018 },
        );
    }
}
fn results(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    g.alpha = 0.46;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    scorecard::show(g, r, i, pad, false);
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

fn race_hud(g: &mut Canvas, r: &Race, i: usize, pad: bool, split: Option<f32>) {
    let p = r.players[i];
    let w = r.track();
    let cx = g.span * 0.5;
    let z = (g.span / 775.).clamp(0.65, 1.);
    let lap = (1 + (p.d.max(0.) / w.length) as usize).min(r.laps());
    let s = w.wrap(p.d);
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
            if p.route == q.route && (p.x - q.x).abs() < 6.2 {
                "Side by side".into()
            } else {
                "Level".into()
            }
        } else if lengths >= 5 && w.id == 0 {
            let who = if gap > 0. { "ahead" } else { "back" };
            if let Some(time) = split {
                format!("{other}  {time:.1}s {who}")
            } else {
                format!("{other} {who}")
            }
        } else {
            format!(
                "{other}  {} {} {}",
                lengths,
                if lengths == 1 { "length" } else { "lengths" },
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
    dash::gauges(g, r, i, pad);
    pilot(g, r, i);
    use crate::race::Guide;
    use crate::race::scenery::Tape;
    let tape = if r.stage == Phase::Run && !r.looking_back(i) && p.contact.trouble <= 1.58 {
        p.tape_hint(w, r.kit[i])
    } else {
        None
    };
    // A guide based on the nearest point of the route can direct a
    // lost driver across the back of a prop. Give them room to rejoin.
    let away = w.id == 0 && p.contact.away >= 0.39 && !p.shortcut;
    let guide = if away || tape.is_some() {
        None
    } else {
        r.guide(i)
    };
    let keys = pit::controls(i, pad, w.id == 3, r.cpu);
    let cue: String;
    let below = if p.finish.is_some() {
        Some("Finished!")
    } else if p.contact.back > 0. {
        Some("Reverse")
    } else if w.id < 3 && p.contact.trouble > 1.58 {
        cue = format!("{}  Recover", keys.recover);
        Some(cue.as_str())
    } else if let Some(to) = tape {
        Some(match to {
            Tape::Left => "<  Blue tape",
            Tape::Right => "Blue tape  >",
            Tape::Behind => "Turn back",
        })
    } else if w.id < 3 && p.contact.trouble > 0.56 {
        if p.yaw.abs() > 1.86 {
            Some("Turn back")
        } else {
            cue = format!("Steer + {}", keys.gas);
            Some(cue.as_str())
        }
    } else if p.speed < 0.64 && r.elapsed > 0.87 && r.prev[i].gas < 0.08 && r.prev[i].brake < 0.1 {
        cue = format!("Hold {}", keys.gas);
        Some(cue.as_str())
    } else if away {
        None
    } else if let Some(notice) = guide {
        cue = match notice {
            Guide::Snooze if r.looking_back(i) => "Alarm ahead".into(),
            Guide::Snooze => "<  Snooze for both".into(),
            Guide::RewindLeft | Guide::RewindRight if r.looking_back(i) => "Tape ahead".into(),
            Guide::RewindLeft => "<  Boost charge".into(),
            Guide::RewindRight => "Boost charge  >".into(),
            Guide::Cat if r.looking_back(i) => "Cat ahead!".into(),
            Guide::Cat => "<  Paw! Steer left".into(),
            Guide::Moon if r.looking_back(i) => "Space fork ahead".into(),
            Guide::Moon => "<  Charge     Fast  >".into(),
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
        dash::grid(g, r, i, pad);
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
    } else if r.elapsed < 0.655 {
        sticker(g, cx, 279., 84. - r.elapsed * 31., "Go!", LIME)
    }
}

fn winner_card(g: &mut Canvas, r: &Race, i: usize, pad: bool, missing: bool, split: Option<f32>) {
    match r.stage {
        Phase::Pause => pit::pause(g, r, i, pad, missing),
        Phase::Results => results(g, r, i, pad),
        Phase::Grid | Phase::Run => race_hud(g, r, i, pad, split),
        _ => {}
    }
    if r.humans() == 2 {
        g.rect(if i == 0 { g.span - 3. } else { 0. }, 0., 3., 1000., INK);
    }
}
