//! Plan two controller performances at 30 Hz, using the game's own 120 Hz physics.
//! The executable receives only button and stick changes, never positions or poses.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::fmt::Write;
use std::fs;

fn performance(r: &Race, i: usize, f: i32, course: usize) -> Input {
    let mut a = Input::default();
    match r.stage {
        Phase::Box => {
            // Beginners can race using just the default set. Here both make a gear selection.
            a.gear = if i == 0 {
                (26..=30).contains(&f)
            } else {
                (14..=17).contains(&f) || (28..=31).contains(&f) || (40..=43).contains(&f)
            };
            a.a = if i == 0 {
                (46..=50).contains(&f)
            } else {
                (58..=62).contains(&f)
            };
        }
        Phase::Map => {
            a.x = if i == 0 && f >= 69 && f < 69 + course as i32 * 7 && (f - 69) % 7 < 3 {
                1.
            } else {
                0.
            };
            a.a = i == 0 && f >= 108;
        }
        Phase::Grid => {
            a.solo = i == 1 && r.countdown < 1.38 && r.countdown > 1.18;
            if r.countdown < 0.95 - 0.28 * i as f32 {
                a.gas = 1.;
            } else if (1.45..1.74).contains(&r.countdown) && i == 0 {
                a.gas = 0.70;
            }
            a.a = i == 1 && (0.34..0.47).contains(&r.countdown);
        }
        Phase::Run => {
            let p = r.players[i];
            let q = r.players[1 - i];
            if p.finish.is_some() {
                return a;
            }
            let w = r.track();
            let s = w.wrap(p.d);
            let lap = (p.d / w.length).max(0.) as usize;
            let mut target = if i == 0 { -1.82 } else { 1.82 };
            if w.id < 3 {
                target += (w.bend(s + 9.) * 57.).clamp(-2.8, 2.8);
            }
            for j in w.jumps {
                if (j.lip - j.ramp - 19.0..j.lip + 3.0).contains(&s) {
                    target = (j.x + if i == 0 { -1.485 } else { 1.485 }).clamp(-4.75, 4.75);
                }
            }
            if (w.fork - 31.0..w.merge).contains(&s) {
                target = if (i == 0) == (lap == 0) { -3.59 } else { 3.59 };
            }
            if w.id == 0 && (w.bridge - 15.0..w.bridge + 47.).contains(&s) {
                target = if r.crossing(p) || p.d < q.d - 3. || p.shortcut {
                    3.69
                } else {
                    -2.95
                };
            }
            if w.id == 0 {
                use track::{MOON, RAIL, REWIND, SNOOZE, TV};
                if r.ringing() && (SNOOZE[0] - 48.0..SNOOZE[0] + 1.).contains(&s) {
                    target = if i == 0 { SNOOZE[1] } else { 2.86 };
                }
                if (TV - 47.0..TV + 1.).contains(&s) {
                    target = if (i == 0) == (lap == 0) { 3.07 } else { -2.94 };
                }
                if (MOON[0] - 36.0..MOON[1]).contains(&s) {
                    target = if (i == 0) == (lap == 0) {
                        if s < MOON[0] + 22. { -4.86 } else { -2.35 }
                    } else {
                        3.55
                    };
                }
                if (RAIL - 64.0..RAIL + 3.).contains(&s) {
                    target = if i == 0 || lap == 1 {
                        if i == 0 && lap == 1 {
                            -4.45
                        } else if lap == 1 {
                            -1.78
                        } else {
                            -3.18
                        }
                    } else {
                        4.77
                    };
                }
                if (REWIND - 47.0..REWIND + 1.).contains(&s) {
                    target = if (i == 0) == (lap == 0) {
                        saturday::key(lap as i32)
                    } else {
                        -saturday::key(lap as i32) * 0.62
                    };
                }
            }

            if r.paw_warning(p) {
                target = 1.36;
            }
            let piece = r.obstacle_ahead(p);
            if let Some(a) = piece
                && (i == 0 || lap == 1 || a.kind == Kind::Ring)
            {
                target = a.clean_x();
            }
            let x = if w.id < 3 {
                drivers::aim_stick(&p, r.kit[i], w, target, 0.93)
            } else {
                ((target - p.x - 0.085 * p.dx) * 0.231 + w.bend(p.d) * 0.0043 * p.speed * p.speed)
                    .clamp(-1., 1.)
            };
            a.x = (x * 10.).round() * 0.1;
            a.y = if w.id == 3 {
                piece.map_or_else(
                    || ((r.elapsed * 1.12).sin() * 0.43).clamp(-1., 1.),
                    |gate| gate.y / 3.97,
                )
            } else {
                0.
            };
            a.gas = 1.;
            // Commit a burst on an open section or when the other toy has pulled away.
            a.a = p.charged()
                && (if i == 1 {
                    r.elapsed > 0.65
                } else {
                    r.elapsed > 1.38
                })
                && (s < 58.
                    || (w.id == 0 && (w.bend(p.d + 9.).abs() < 0.029 || p.tow > 0.41))
                    || (w.id != 0 && ((198.0..248.).contains(&s) || (278.0..351.).contains(&s)))
                    || s > w.length - 64.
                    || q.d - p.d > 10.);
            a.b = p.trick_cd <= 0.
                && if i == 0 {
                    q.d > p.d + 2.55 && q.d < p.d + 38.
                } else {
                    r.elapsed > 1.50 && s > 60. && p.d > q.d + 0.6
                };
            a.solo = i == 0 && r.elapsed > 5. && r.elapsed < 5.12;
        }
        _ => {}
    }
    a
}
// The road test selects the models with the same stick positions available
// in the tray. Later it alternates each driver's view without moving the cars.
fn tour(r: &Race, i: usize, f: i32, course: usize, a: &mut Input) {
    let pair = [[0, 4], [3, 1], [2, 5], [1, 3], [3, 0]][course];
    if r.stage == Phase::Box {
        let wanted = pair[i];
        if (5..8).contains(&f) {
            a.x = match (wanted % 3 + 3 - i) % 3 {
                1 => 1.,
                2 => -1.,
                _ => 0.,
            };
        }
        if (11..14).contains(&f) && wanted >= 3 {
            a.y = -1.;
        }
        a.gear = false;
    } else if matches!(r.stage, Phase::Grid | Phase::Run) {
        assert_eq!(r.kit[i].toy, pair[i]);
        // At entry, P2 looks through the windscreen. P1 joins briefly.
        let first = [279, 480, 263, 277, 335][course];
        let time = f - first;
        if i == 0 {
            a.gear = (34..38).contains(&time) || (123..127).contains(&time);
            if course == 1 || course == 4 {
                a.rear = (140..179).contains(&time);
            }
        } else {
            a.gear = (148..151).contains(&f) || (76..80).contains(&time);
        }
    }
}

// Round-trip through the same four-decimal pad script and radial dead zone
// as PadReading. A one-ULP difference can change a later eight-toy pile-up.
fn stick(input: Input) -> ([f32; 2], Input) {
    let v = [input.x, input.y];
    let length = v[0].hypot(v[1]);
    let raw = if length <= 0.05 {
        [0., 0.]
    } else {
        let scale = (0.15 + 0.85 * length.min(1.)) / length;
        v.map(|x| format!("{:.4}", x * scale).parse::<f32>().unwrap())
    };
    let length = raw[0].hypot(raw[1]);
    let scale = if length <= 0.15 {
        0.
    } else {
        ((length - 0.15) / (1. - 0.15)).min(1.) / length
    };
    let [x, y] = raw.map(|x| {
        let a = x * scale;
        if a.abs() > 0.05 { a.clamp(-1., 1.) } else { 0. }
    });
    (raw, Input { x, y, ..input })
}
fn main() {
    let out = std::env::args_os()
        .nth(1)
        .map(std::path::PathBuf::from)
        .unwrap_or_else(|| "target/duel".into());
    let course = std::env::args()
        .nth(2)
        .map(|s| s.parse::<usize>().unwrap())
        .unwrap_or(0);
    assert!(course < 5);
    let ride = std::env::args().nth(3).as_deref() == Some("tour");
    fs::create_dir_all(&out).unwrap();
    let mut r = Race::default();
    let mut prev = [String::new(), String::new()];
    let mut steps = String::new();
    let mut end = 3900;
    let mut f = 0;
    let mut entered = false;
    let mut last = [0; 2];
    let mut lift = (std::env::args().nth(4).as_deref() == Some("camera"))
        .then(|| String::from("seat,seconds,height,lift\n"));
    let mut record = String::from(
        "frame,player,d,x,height,speed,place,press,launches,attack,route,shortcut,boost,stunned,toast\n",
    );
    while f < end {
        let mut input = std::array::from_fn(|i| {
            let mut a = performance(&r, i, f, course);
            if ride {
                tour(&r, i, f, course, &mut a);
            }
            a
        });
        for (i, a) in input.iter_mut().enumerate() {
            let mut buttons = vec![];
            for (b, key) in [
                (a.a, "SOUTH"),
                (a.b, "EAST"),
                (a.setup, "WEST"),
                (a.solo, "NORTH"),
                (a.gear, "RIGHT_SHOULDER"),
                (a.rear, "RIGHT_STICK_CLICK"),
            ] {
                if b {
                    buttons.push(key)
                }
            }
            let ([sx, sy], keys) = stick(*a);
            *a = keys;
            let data = format!(
                r#""buttons":{buttons:?},"axes":{{"RIGHT_TRIGGER":{},"LEFT_STICK_X":{:.4},"LEFT_STICK_Y":{:.4}}}"#,
                a.gas, sx, sy
            );
            if data != prev[i] {
                if !steps.is_empty() {
                    steps.push_str(",\n");
                }
                write!(&mut steps, "{{\"frame\":{f},\"pad\":{},{data}}}", i + 1).unwrap();
                prev[i] = data;
            }
        }
        for _ in 0..4 {
            r.tick(input);
            if let Some(log) = &mut lift
                && r.stage == Phase::Run
            {
                for i in 0..2 {
                    writeln!(
                        log,
                        "{i},{},{},{}",
                        r.elapsed,
                        r.players[i].height,
                        r.chase_room(i)
                    )
                    .unwrap();
                }
            }
        }
        if r.stage == Phase::Run {
            for i in 0..2 {
                let p = r.players[i];
                let a = input[i];
                writeln!(
                    &mut record,
                    "{f},{i},{:.2},{:.2},{:.2},{:.2},{},{},{},{},{},{},{},{},{}",
                    p.d,
                    p.x,
                    p.height,
                    p.speed,
                    p.place,
                    a.a,
                    p.launches,
                    a.b,
                    p.route,
                    p.shortcut,
                    p.burn,
                    p.stun > 0.,
                    p.toast
                )
                .unwrap();
                let zone = (p.d / 50.) as i32;
                if zone != last[i] || a.b || p.vy > 12. && p.air <= 1. / 30. {
                    println!(
                        "{f:4} P{}  {:>6.1}  x {:>5.2}   {}  {}",
                        i + 1,
                        p.d,
                        p.x,
                        p.place,
                        p.toast
                    );
                    last[i] = zone;
                }
            }
        }
        if r.stage == Phase::Results && !entered {
            entered = true;
            if course == 0 {
                println!(
                    "Alarm {:?}, guests {:?}, toys {:?}",
                    r.morning.by,
                    r.kit.map(|k| k.name()),
                    r.players[..2].iter().map(|p| p.trip).collect::<Vec<_>>()
                );
            }
            end = f + 95;
            assert_eq!(r.course, course);
            assert!(r.players[..2].iter().all(|p| p.finish.is_some()));
            println!(
                "Results at frame {f}: {:?}, ramp launches {:?}, hits {:?}",
                r.players.map(|p| p.finish),
                r.players.map(|p| p.launches),
                r.players.map(|p| p.hits)
            );
        }
        f += 1;
    }
    assert!(entered);
    fs::write(out.join("pads.json"), format!("{{\"steps\":[{steps}]}}\n")).unwrap();
    fs::write(
        out.join("plan.json"),
        format!("{{\"rate\":30,\"frames\":{f}}}\n"),
    )
    .unwrap();
    fs::write(out.join("prediction.csv"), record).unwrap();
    if let Some(log) = lift {
        fs::write(out.join("lift.csv"), log).unwrap();
    }
}
