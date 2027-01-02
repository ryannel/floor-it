//! A portable cassette player. The reels and tape title belong to the
//! active recording. The faders, switches and pilot lights follow the mix.
use super::{enamel as tin, notebook as note, *};

fn speaker(g: &mut Canvas, x: f32, y: f32, r: f32) {
    g.disc(x, y + r * 0.058, r * 1.065, INK, INK, false);
    g.disc(x, y, r, PAPER, PAPER * 0.76, false);
    g.disc(x, y, r * 0.91, NAVY, NAVY, false);
    g.disc(x, y, r * 0.875, LIGHT, PAPER * 0.68, false);
    for j in -5..=5 {
        for i in -5..=5 {
            let dx = 0.166 * (i as f32 + (j & 1) as f32 * 0.5);
            let dy = 0.155 * j as f32;
            if dx * dx + dy * dy > 0.625 {
                continue;
            }
            let x = x + r * dx;
            let y = y + r * dy;
            // Small octagonal punches reveal the dark driver behind the grille.
            let mark = |n: f32| {
                let (s, c) = (n * TAU / 8.).sin_cos();
                g.p(
                    x + c * r * 0.049,
                    y + s * r * 0.051,
                    if s > 0.4 { NAVY } else { INK * 0.5 },
                )
            };
            let points: [_; 8] = std::array::from_fn(|i| mark(i as f32));
            for i in 1..7 {
                g.data.extend([points[0], points[i], points[i + 1]]);
            }
        }
    }
}

fn handle(g: &mut Canvas, cx: f32, u: f32, cy: f32) {
    let x = |dx: f32| cx + u * dx;
    let y = |dy: f32| cy + u * dy;
    tin::lip(
        g,
        [x(-222.), y(-62.), 444. * u, 156. * u],
        52. * u,
        PAPER * 0.978,
    );
    tin::press(
        g,
        [x(-187.), y(-27.), 374. * u, 124. * u],
        24. * u,
        NAVY * 0.46,
    );
    for n in 0..5 {
        let at = x(-147. + 60. * n as f32);
        let color = if n == 4 { BERRY } else { PAPER };
        tin::lip(g, [at, y(-9.), 55. * u, 57. * u], 10. * u, color);
        let xx = at + 27.5 * u;
        if n == 3 || n == 4 {
            g.rect(
                xx - 8. * u,
                y(3.),
                16. * u,
                16. * u,
                if n == 3 { NAVY } else { PAPER },
            );
        } else {
            let d = if n == 0 { -1. } else { 1. };
            let count = if n == 1 { 1 } else { 2 };
            for a in 0..count {
                let px = xx + ((a as f32 - (count as f32 - 1.) * 0.5) * 15. - d * 6.) * u;
                let [a, b, c] = [
                    g.p(px, y(2.), NAVY),
                    g.p(px + d * 14. * u, y(11.), NAVY),
                    g.p(px, y(20.), NAVY),
                ];
                g.data.extend([a, b, c]);
            }
        }
    }
}

pub(super) fn show(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let cx = g.span * 0.5;
    let u = ((g.span - 46.) / 796.).min(1.0);
    let x = |s: f32| cx + s * u;
    let y = |s: f32| 500. + s * u;
    let music = r.radio;
    g.alpha = 0.54;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    let start = g.data.len();
    handle(g, cx, u, y(-392.));
    tin::tin(
        g,
        [x(-391.), y(-365.), 782. * u, 791. * u],
        66. * u,
        NAVY,
        PAPER,
    );
    for d in [-1., 1.] {
        speaker(g, x(d * 296.), y(-197.), 76. * u);
        for at in [-321., 383.] {
            tin::bolt(g, x(d * 344.), y(at), 10. * u);
        }
    }
    tin::press(
        g,
        [x(-212.), y(-342.), 424. * u, 285. * u],
        19. * u,
        INK * 0.6,
    );
    note::cassette(g, r, cx, y(-330.), 400. * u);
    let room = if r.song() == 0 {
        "Toy box"
    } else {
        MAPS[r.song() - 1]
    };
    tin::name(g, x(-305.), y(-26.), 31. * u, 241. * u, "Sound", PAPER);
    let h = (243. / g.width(room, 1.)).min(22.);
    g.right_text(x(306.), y(-22.), h * u, room, PAPER);
    checkers(g, x(-76.), y(-21.), 11. * u, 5, BERRY * 1.25);
    tin::press(
        g,
        [x(-336.), y(25.), 672. * u, 267. * u],
        27. * u,
        PAPER * 1.11,
    );
    for row in 0..5 {
        let cy = 63. + row as f32 * 63.;
        let active = music.row == row;
        let name = ["Play", "Music", "Effects", "Master", "Done"][row];
        if row == 4 {
            if active {
                tin::selected(g, x(-148.), y(332.), 296. * u, 54. * u, name, BERRY);
            } else {
                tin::centre(g, cx, y(320.), 24. * u, 226. * u, name, PAPER);
            }
            continue;
        }
        let text = if active { PAPER } else { NAVY };
        if active {
            tin::press(
                g,
                [x(-323.), y(cy - 29.), 646. * u, 57. * u],
                14. * u,
                BERRY,
            );
            tin::arrow(g, x(-296.), y(cy - 1.), 18. * u, BUTTER * 1.31);
        }
        g.typeset(
            x(-271.),
            y(cy - 13.),
            24. * u,
            name,
            text,
            0.076,
            0.986,
            true,
        );
        if row == 0 {
            let mode = if music.record == 0 {
                "By room".to_string()
            } else {
                format!("Tape 0{}", music.record)
            };
            tin::centre(g, x(33.), y(cy - 12.), 23. * u, 237. * u, &mode, text);
            for (off, s) in [(-104., "<"), (171., ">")] {
                g.typeset(x(off), y(cy - 12.), 24. * u, s, text, 0., 1., true);
            }
        } else {
            let level = music.level[row - 1];
            let rail = x(-92.);
            let len = 259. * u;
            let h = y(cy);
            tin::press(
                g,
                [rail - 6. * u, h - 8. * u, len + 12. * u, 18. * u],
                8. * u,
                INK * 0.77,
            );
            for j in 0..=10 {
                g.rect(
                    rail + len * j as f32 / 10.,
                    h - 14. * u,
                    1.8 * u,
                    4.6 * u,
                    text,
                );
            }
            let slide = rail + len * level as f32 * 0.1;
            tin::lip(
                g,
                [slide - 19. * u, h - 20. * u, 38. * u, 39. * u],
                9. * u,
                if active { PAPER * 1.18 } else { PAPER * 0.803 },
            );
            for j in -1..=1 {
                g.rect(
                    slide + 5. * j as f32 * u,
                    h - 11. * u,
                    2. * u,
                    23. * u,
                    PAPER * 0.51,
                );
            }
            let value = if level == 0 {
                "Off".to_string()
            } else {
                format!("{}%", level * 10)
            };
            g.right_text(x(273.), y(cy - 10.), 21. * u, &value, text);
        }
        let lamp = if (1..=3).contains(&row) && music.level[row - 1] == 0 {
            INK
        } else if active {
            BUTTER * 1.51
        } else {
            v(0.13, 0.694, 0.068)
        };
        g.disc(x(299.), y(cy), 10. * u, INK, NAVY, false);
        g.disc(x(299.), y(cy), 7.8 * u, lamp * 1.6, lamp * 0.51, false);
        g.disc(x(297.), y(cy - 2.), 4. * u, LIGHT, lamp, true);
    }
    stationery::kitten(g, x(-298.), y(337.), 67. * u, PAPER);
    checkers(g, x(238.), y(323.), 13. * u, 5, PAPER);
    let keys = input_keys(i, pad, r.cpu);
    let select = match music.row {
        0 => "Next",
        4 => "Done",
        _ if music.level[music.row - 1] == 0 => "Unmute",
        _ => "Mute",
    };
    tin::press(g, [x(-302.), y(367.), 604. * u, 46. * u], 14. * u, PAPER);
    note::hints(
        g,
        x(-287.),
        y(389.),
        574. * u,
        0.925 * u,
        &[
            (if pad { "Stick" } else { "Arrows" }, "Change"),
            (keys[0], select),
            (keys[1], "Back"),
        ],
    );
    note::tilt(g, start, cx, 500., -0.007);
}
