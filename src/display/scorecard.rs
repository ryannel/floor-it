//! Same page for a solo lap, neighbours at the line and a tied cup.
//! The stewards use each toy's official time, including millisecond ties.
use super::{notebook as note, stationery as paper, *};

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
    paper::tape(g, x + w * 0.28, 64., 168., 0.114);
    paper::cut(g, paper::CUP, x + w - 72., 116., 139., 0.13);
    let title = if photo {
        r.track().name
    } else if r.shared_finish() {
        arrival::heading(r).0
    } else {
        r.result_title(i)
    };
    note::title(g, x + 32., 101., 39., w - 163., title, note::PENS[i]);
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
    fit(g, x + 34., 161., 22., w - 108., &field, DARK);
    standings(g, r, x, w, 199.);
    let choice = if r.more() {
        "Next room"
    } else if r.cup {
        "Race the cup again"
    } else {
        "Rematch"
    };
    for (j, text) in [choice, "Pick a route", "Toy box"].into_iter().enumerate() {
        let y = 695. + j as f32 * 60.;
        if r.result_choice == j {
            paper::mark(g, cx - w * 0.4, y - 15., w * 0.80, 56., BUTTER * 1.126);
            paper::cut(g, paper::FLAG, cx - w * 0.332, y + 13., 57., -0.092);
        }
        let h = 25_f32.min(w * 0.56 / g.width(text, 1.));
        mid(g, cx, y + 12.5 - h * 0.5, h, text, NAVY);
    }
    let keys = input_keys(i, pad, r.cpu);
    let width = (w - 86.).min(497.);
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
        note::slip(g, x - 18., 938., 2. * (cx - x) + 36., 45., PAPER * 1.1);
        word(g, x, 951., 19., &count, NAVY);
    }
    note::tilt(g, first, cx, 500., 0.012);
}
