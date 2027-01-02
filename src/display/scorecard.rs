//! The paper the two kids keep score on. Keep the times on the same
//! baseline down the page. A second column buys room for the full box.
use super::{stationery as paper, *};

pub(super) fn show(g: &mut Canvas, r: &Race, pad: bool) {
    let w = finish_width(g.span, r.active());
    let x = g.span - w - 36.;
    let cx = x + w * 0.5;
    let count = r.active();
    paper::page(g, x, 61., w, 884.);
    paper::tape(g, x + w * 0.277, 64., 168., 0.114);
    paper::cut(g, paper::CUP, x + w - 86., 126., 142., 0.127);

    let title = r.track().name;
    let size = ((w - 193.) / g.width(title, 1.)).min(46.);
    heavy(g, x + 36., 121. - size * 0.5, size, title, NAVY);
    let field = format!("Race results   /   {count} cars");
    fit(g, x + 36., 164., 23., w - 181., &field, DARK);

    let columns = if count > STANDARD { 2 } else { 1 };
    let per = count.div_ceil(columns);
    let spacing = (474. / per as f32).min(81.);
    let width = (w - 8.) / columns as f32;
    let y0 = 199.;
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
        let ink = if human { LIGHT } else { NAVY };
        if human {
            paper::mark(
                g,
                left + 4.,
                y + 2.,
                width - 7.,
                spacing - 3.,
                TRIM[j] * 0.79,
            );
        }
        let num = if columns == 2 { 17.6 } else { 22.4 };
        let index = left + if columns == 2 { 35. } else { 48. };
        mid(
            g,
            index,
            mid_y - num * 0.51,
            num,
            &rank.to_string(),
            if rank == 1 && human { BUTTER } else { ink },
        );
        let time = r.players[j]
            .finish
            .map(clock)
            .unwrap_or_else(|| "--".to_string());
        let name = if human {
            format!("P{}   {}", j + 1, r.kit[j].name())
        } else {
            r.kit[j].name().to_owned()
        };
        if columns == 2 && width >= 372. {
            // Reserve the entire clock column, even before a time is known.
            let nx = left + 60.;
            let f = 17f32.min((width - 66.) / 20.);
            let tr = left + width - 17.;
            let size = f.min((tr - nx - g.width(&time, f) - 11.) / g.width(&name, 1.));
            word(g, nx, mid_y - size * 0.5, size, &name, ink);
            g.right_text(tr, mid_y - f * 0.5, f, &time, ink);
        } else if columns == 2 {
            // Long names keep the same line as the seat number.
            let nx = left + 60.;
            fit(g, nx, mid_y - 19.2, 16.9, width - 77., &name, ink);
            word(
                g,
                nx,
                mid_y + 5.2,
                14.4,
                &time,
                if human { PAPER } else { DARK },
            );
        } else {
            let time_width = g.width(&time, 23.1);
            let name_limit = width - 138. - time_width;
            fit(g, left + 86., mid_y - 12.5, 25., name_limit, &name, ink);
            g.right_text(left + width - 32., mid_y - 11.55, 23.1, &time, ink);
        }
    }

    // Leave space for a little doodle when only two to four toys raced.
    if count <= 4 {
        paper::cut(
            g,
            paper::BUTTON,
            cx,
            0.5 * (y0 + spacing * per as f32 + 670.),
            (420. - spacing * per as f32).min(191.),
            -0.085,
        );
    }
    for (choice, caption) in ["Rematch", "Pick a route", "Toy box"]
        .into_iter()
        .enumerate()
    {
        let y = 696. + choice as f32 * 60.;
        if choice == r.result_choice {
            paper::mark(g, cx - w * 0.388, y - 13., w * 0.776, 53., BUTTER);
            for s in [-1., 1.] {
                checkers(g, cx + s * (w * 0.295) - 22., y + 2., 11., 4, NAVY);
            }
        }
        mid(g, cx, y, 25., caption, NAVY);
    }
    paper::stock(g, x + 14., 867., w - 28., 58., DARK, NAVY);
    let keys = if pad {
        "A   Select        B   Toy box"
    } else {
        "F or Enter   Select        R   Toy box"
    };
    let f = ((w - 68.) / g.width(keys, 1.)).min(22.);
    mid(g, cx, 896. - f * 0.5, f, keys, LIGHT);
}
