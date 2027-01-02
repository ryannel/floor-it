//! The spectator channel, the shared camera over the line and the
//! running score use the same official times as the standings.
use super::*;

pub(super) fn heading(r: &Race) -> (&'static str, C) {
    if r.humans() == 1 {
        return (
            r.result_title(0),
            if r.headline_rank(0) == 1 {
                BUTTER
            } else {
                PAPER
            },
        );
    }
    let winner = r.duel_winner();
    let title = match winner {
        None if r.players[0].finish.is_none() => "Time's up!",
        None => "Dead heat!",
        Some(0) if r.winner == Some(0) => "P1 wins it all!",
        Some(1) if r.winner == Some(1) => "P2 wins it all!",
        Some(0) => "P1 takes the duel!",
        Some(_) => "P2 takes the duel!",
    };
    (title, winner.map_or(BUTTER, |i| SIGNAL[i]))
}

fn corners(g: &mut Canvas, scale: f32) {
    let pad = 27. + 29. * (1. - scale);
    g.alpha = 0.7 * scale;
    for x in [pad, g.span - pad - 52.] {
        for y in [pad, 1000. - pad - 52.] {
            g.rect(x, y + if y > 500. { 47. } else { 0. }, 52., 5., PAPER);
            g.rect(
                x + if x > g.span * 0.5 { 47. } else { 0. },
                y,
                5.,
                52.,
                PAPER,
            );
        }
    }
    g.alpha = 1.;
}

// A handful of folded paper flung up from each edge of the toy box.
// Use elapsed time so a 60 and 120 Hz presentation throw the same bits.
pub(super) fn paper_bits(g: &mut Canvas, t: f32) {
    if !(0. ..2.27).contains(&t) {
        return;
    }
    let mut roll = 41235u32;
    let mut rand = || {
        roll = roll.wrapping_mul(1664525).wrapping_add(1013904223);
        (roll >> 10) as f32 / 4194304.
    };
    for k in 0..96 {
        let side = if k % 2 == 0 { -1. } else { 1. };
        let age = t - 0.18 * rand();
        let angle = rand() * TAU + age * (5. + 13. * rand());
        let dx = rand() * 0.38 + 0.11;
        let y = 952. + rand() * 168. - age * (1220. + rand() * 1630.) + 1490. * age * age;
        let x = g.span * (0.5 + side * (0.524 - dx * (1. - (-age * 2.7).exp())));
        let width = (5. + rand() * 10.) * (0.72 + (angle * 0.8).cos() * 0.44);
        let height = (8. + rand() * 10.) * angle.sin().abs().max(0.12);
        if age < 0. || y > 1021. || y < -20. {
            continue;
        }
        let ink = [BUTTER, LIGHT, SKY, SIGNAL[1], LIME, PAPER][k % 6] * (0.67 + 0.34 * angle.cos());
        let (s, c) = angle.sin_cos();
        let point = |u: f32, v: f32| {
            g.p(
                x + width * u * c - height * v * s,
                y + width * u * s + height * v * c,
                ink,
            )
        };
        let [a, b, c, d] = [
            point(-1., -1.),
            point(1., -1.),
            point(1., 1.),
            point(-1., 1.),
        ];
        g.data.extend([a, b, c, c, d, a]);
    }
}

pub(super) fn replay(g: &mut Canvas, r: &Race) {
    let age = r.flag_time;
    let stop = age - flag::FREEZE;
    let cx = g.span * 0.5;
    let close = r.margin().is_some_and(|s| s < 0.25);
    let at = crate::track::smooth((stop - 0.018) / 0.124);
    if stop < 0. {
        corners(g, crate::track::smooth(age / 0.117));
        let title = if close { "Photo finish!" } else { "Finish cam" };
        let size = 49.0f32.min((g.span - 192.) / g.width(title, 1.));
        sticker(g, cx, 59., size, title, BUTTER);
        let label = if close {
            "Too close to call"
        } else {
            "Slow motion"
        };
        let w = g.width(label, 25.) + 122.;
        tag(g, cx - w * 0.5, 878., w, 56., NAVY);
        checkers(g, cx - w * 0.5 + 14., 896., 10., 3, PAPER);
        checkers(g, cx + w * 0.5 - 44., 896., 10., 3, PAPER);
        mid(g, cx, 893., 25., label, PAPER);
    } else {
        // A single, warm shutter glint rather than a hard white frame.
        g.alpha = 0.45 * (1. - smooth(stop / 0.146));
        g.rect(0., 0., g.span, 1000., PAPER);
        g.alpha = 1.;
        let space = if g.span > 1180. {
            g.span
                - smooth(stop / (flag::DURATION - flag::FREEZE))
                    * (finish_width(g.span, r.active()) + 47.)
        } else {
            g.span
        };
        let (title, ink) = heading(r);
        let size = ((space - 85.) / g.width(title, 1.)).min(73.) * (0.92 + 0.08 * at);
        sticker(g, space * 0.5, 38. + at * 14., size, title, ink);
        paper_bits(g, stop);
    }
}
pub(super) fn watch(g: &mut Canvas, r: &Race, i: usize) {
    let Some(time) = r.players[i].finish else {
        return;
    };
    let other = 1 - i;
    let w = (g.span - 70.).min(486.);
    let cx = g.span * 0.5;
    let y = 47.;
    tag(g, cx - w * 0.5, y, w, 97., NAVY);
    tag(g, cx - w * 0.5 + 9., y + 10., w * 0.38, 75., TRIM[i]);
    let title = format!(
        "{}   {}",
        PLAYERS[i],
        FLAGS[r.players[i].place.saturating_sub(1)]
    );
    fit(
        g,
        cx - w * 0.5 + 27.,
        y + 32.,
        30.,
        w * 0.38 - 37.,
        &title,
        LIGHT,
    );
    mid(g, cx + w * 0.20, y + 31., 35., &clock(time), PAPER);
    if r.spectating(i) {
        let q = &r.players[other];
        let msg = format!(
            "Watching {}    {} km/h",
            PLAYERS[other],
            (q.speed * 3.6).round().max(0.)
        );
        let m = w.min(g.width(&msg, 27.) + 60.);
        tag(g, cx - 0.5 * m, 878., m, 74., TRIM[other]);
        fit(g, cx - 0.5 * m + 26., 899., 28., m - 52., &msg, LIGHT);
    } else {
        sticker(g, cx, 847., 47., "Finished!", BUTTER);
    }
}

pub(super) fn solo(g: &mut Canvas, r: &Race, cx: f32, space: f32) {
    let p = r.players[0];
    let (Some(t), true) = (p.finish, p.last_lap > 0.) else {
        return;
    };
    let lap1 = flag::ms(p.last_lap);
    let lap2 = flag::ms(t).saturating_sub(lap1);
    let w = (space - 66.).min(624.);
    let l = cx - w * 0.5;
    let at = g.data.len();
    notebook::slip(g, l, 804., w, 139., PAPER * 1.146);
    stationery::tape(g, l + 68., 811., 125., -0.13);
    notebook::centred(
        g,
        cx,
        831.,
        29.,
        w - 143.,
        r.kit[0].name(),
        notebook::BLUE_PEN,
    );
    if r.result_rank(0) == 1 {
        stationery::cut(g, stationery::MEDAL, l + w - 47., 801., 118., 0.19);
    }
    for (j, a) in [lap1, lap2].into_iter().enumerate() {
        let x = l + 21. + j as f32 * w * 0.5;
        let t = format!("Lap {}   {}", j + 1, clock(a as f32 * 0.001));
        fit(
            g,
            x,
            888.,
            24.,
            w * 0.5 - 42.,
            &t,
            if a == lap1.min(lap2) {
                notebook::GREEN_PEN
            } else {
                NAVY
            },
        );
    }
    notebook::tilt(g, at, cx, 844., 0.014);
}
