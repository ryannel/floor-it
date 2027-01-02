//! Same page for a solo lap, neighbours at the line and a tied cup.
//! The stewards use each toy's official time, including millisecond ties.
use super::{enamel as tin, notebook as note, stationery as paper, *};

/// The little brass rings cast shadows on the front leaf of the book.
fn rings(g: &mut Canvas, left: f32, width: f32) {
    let n = (width / 69.).floor() as usize;
    for i in 0..n {
        let x = left + (i as f32 + 0.5) * width / n as f32;
        g.disc(x, 78., 8., INK, NAVY, false);
        g.disc(x + 3., 73., 7., INK, NAVY, true);
        tin::press(g, [x - 4.9, 37., 10.4, 42.], 5., INK);
        tin::press(g, [x - 4.6, 36., 8.5, 40.5], 4.6, PAPER * 0.762);
        g.panel(x - 2.7, 41., 2.8, 29., LIGHT * 1.52, PAPER * 0.477);
    }
}

/// Each split-flap counter has its own team colour. Use the same race
/// clock as the book, including every tied or still unfinished entry.
pub(super) fn clockwork(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, time: &str, c: C) {
    let count = time
        .bytes()
        .map(|b| if b.is_ascii_digit() { 1. } else { 0.51 })
        .sum::<f32>();
    let pitch = (w / count).min(h * 0.845);
    let mut at = x + (w - pitch * count) * 0.5;
    let size = (h * 0.61).min(pitch * 0.80);
    for a in time.chars() {
        let text = a.encode_utf8(&mut [0; 4]).to_owned();
        let digit = a.is_ascii_digit();
        let width = pitch * if digit { 1. } else { 0.51 };
        if digit {
            let b = 2. * (pitch / 34.).min(1.0);
            tin::press(g, [at + b * 0.5, y, width - b, h], h * 0.112, c * 1.16);
            g.panel(
                at + b,
                y + 2.,
                width - 2. * b,
                h * 0.48 - 2.,
                c * 1.184,
                c * 1.008,
            );
        }
        let cx = at + width * 0.5;
        g.typeset(
            cx - 0.465 * g.width(&text, size),
            y + h * 0.5 - size * 0.51,
            size,
            &text,
            PAPER * 1.12,
            0.,
            0.93,
            true,
        );
        if digit {
            let alpha = g.alpha;
            g.alpha *= 0.64;
            g.rect(at, y + h * 0.494, width, 1.49, INK);
            g.alpha = alpha;
        }
        at += width;
    }
}

fn standings(g: &mut Canvas, r: &Race, x: f32, w: f32, y0: f32) {
    let count = r.active();
    let columns = if count > STANDARD { 2 } else { 1 };
    let per = count.div_ceil(columns);
    let spacing = (474. / per as f32).min(83.);
    let width = (w - 8.) / columns as f32;
    for c in 0..columns {
        let start = x + 4. + c as f32 * width;
        paper::ruled(g, start, y0, width - 4., spacing * per as f32, spacing);
    }
    let order = r.results_order();
    for (place, j) in order[..count].iter().copied().enumerate() {
        let left = x + 4. + (place / per) as f32 * width;
        let y = y0 + (place % per) as f32 * spacing;
        let mid_y = y + spacing * 0.5;
        let rank = r.result_rank(j);
        let human = j < r.humans();
        let ink = if human { note::PENS[j] } else { NAVY };
        if human {
            paper::mark(
                g,
                left + 4.,
                y + 2.,
                width - 7.,
                spacing - 3.,
                if j == 0 {
                    V::new(1.184, 1.634, 2.1)
                } else {
                    V::new(2.07, 1.213, 0.875)
                },
            );
        }
        let num = if columns == 2 { 17.4 } else { 22.4 };
        let index = left + if columns == 2 { 36. } else { 47. };
        mid(g, index, mid_y - num * 0.51, num, &rank.to_string(), ink);
        let name = if human && !r.cpu {
            format!("P{}   {}", j + 1, r.kit[j].name())
        } else {
            r.kit[j].name().to_owned()
        };
        let result = if r.cup {
            format!("+{}   {} pts", r.room_points(j), r.total[j])
        } else {
            r.players[j]
                .finish
                .map(clock)
                .unwrap_or_else(|| "--".to_string())
        };
        let right = left + width - 18.;
        if columns == 2 && width < 371. {
            fit(g, left + 59., mid_y - 19., 16.8, width - 73., &name, ink);
            word(g, left + 59., mid_y + 5., 14.4, &result, ink);
        } else {
            // Reserve the entire time column before fitting the longest name.
            let nx = left + if columns == 2 { 61. } else { 84. };
            let t = if columns == 2 { 16.8 } else { 23. };
            let len = right - nx - g.width(&result, t) - 13.;
            let h = (t + 0.58).min(len / g.width(&name, 1.));
            word(g, nx, mid_y - h * 0.5, h, &name, ink);
            g.right_text(right, mid_y - t * 0.5, t, &result, ink);
        }
    }
    let spare = 668. - (y0 + spacing * per as f32);
    if spare > 89. {
        paper::cut(
            g,
            note::CAR + r.kit[0].toy as f32,
            x + w * 0.5,
            668. - spare * 0.5,
            spare.min(205.),
            -0.108,
        );
    }
}

pub(super) fn show(g: &mut Canvas, r: &Race, i: usize, pad: bool, photo: bool) {
    let w = if photo {
        finish_width(g.span, r.active())
    } else {
        (g.span - 78.).min(796.)
    };
    let x = if photo {
        g.span - w - 36.
    } else {
        (g.span - w) * 0.5
    };
    let cx = x + w * 0.5;
    let first = g.data.len();
    paper::page(g, x, 61., w, 884.);
    tin::press(g, [x + 9., 69., w - 18., 71.], 14., BERRY);
    rings(g, x + 14., w - 28.);
    paper::cut(g, paper::CUP, x + w - 64., 129., 108., 0.138);

    let title = if photo {
        r.track().name
    } else if r.shared_finish() {
        arrival::heading(r).0
    } else {
        r.result_title(i)
    };
    tin::name(g, x + 31., 91., 34., w - 142., title, PAPER * 1.146);
    let count = r.active();
    let field = if r.cup_final() {
        "House Cup   /   Final standings".into()
    } else if r.cup {
        format!("House Cup   /   {} of 5", r.course + 1)
    } else if !photo && let Some(diff) = r.margin() {
        format!(
            "P1   {} - {}   P2      /      {diff:.3} s",
            r.wins[0], r.wins[1]
        )
    } else {
        format!("Race results   /   {count} cars")
    };
    fit(g, x + 32., 158., 21., w - 137., &field, NAVY);
    standings(g, r, x, w, 199.);
    let choice = if r.more() {
        "Next room"
    } else if r.cup {
        "Race the cup again"
    } else {
        "Rematch"
    };
    for (j, text) in [choice, "Pick a route", "Toy box"].into_iter().enumerate() {
        let y = 711. + j as f32 * 60.;
        if r.result_choice == j {
            tin::selected(g, x + 26., y, w - 52., 54., text, NAVY);
        } else {
            let h = 24_f32.min(w * 0.70 / g.width(text, 1.));
            g.typeset(
                cx - 0.5 * g.width(text, h),
                y - h * 0.54,
                h,
                text,
                NAVY,
                0.071,
                1.,
                true,
            );
        }
    }
    g.rect(x + 29., 862., w - 58., 1.61, PAPER * 0.63);
    if w >= 655. {
        paper::kitten(g, x + w - 50., 893., 63., BERRY);
        checkers(g, x + 27., 885., 11., 5, NAVY);
    }
    let keys = input_keys(i, pad, r.cpu);
    let width = (w - if w >= 655. { 198. } else { 86. }).min(497.);
    note::hints(
        g,
        cx - width * 0.5,
        898.,
        width,
        1.087,
        &[(keys[0], "Select"), (keys[1], "Toy box")],
    );
    if !photo {
        let p = r.players[i];
        let count = format!(
            "{} boost{}     /     {} drift{}",
            p.bursts,
            if p.bursts == 1 { "" } else { "s" },
            p.drift.caught,
            if p.drift.caught == 1 { "" } else { "s" }
        );
        let x = cx - g.width(&count, 19.) * 0.5;
        note::label(g, x - 18., 938., 2. * (cx - x) + 36., 45., PAPER * 1.1);
        word(g, x, 951., 19., &count, NAVY);
    }
    note::tilt(g, first, cx, 500., 0.012);
}
