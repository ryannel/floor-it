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
            a.north = i == 1 && r.countdown < 1.38 && r.countdown > 1.18;
            if r.countdown < 0.95 - 0.28 * i as f32 {
                a.gas = 1.;
            } else if (1.45..1.74).contains(&r.countdown) && i == 0 {
                a.gas = 0.70;
            }
            a.a = i == 1 && r.countdown < 0.43;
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
            if w.id == 0 && (w.bridge - 20.0..w.bridge + 82.).contains(&s) {
                target = if p.shortcut {
                    3.68
                } else if (i == 1) == (lap == 0) && s < w.cut_limits().0 {
                    5.06
                } else {
                    -2.15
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
            // Hold through an exit and lift ahead of a bend. A first
            // squeeze off the grid leaves some fuel for the next straight.
            let launch = i == 1 && r.elapsed < 0.92;
            let exit = r.elapsed > 1.34
                && (p.fuel > 0.58 || w.length * 2. - p.d < 35.)
                && p.grounded()
                && p.dx.abs() < 5.
                && w.bend(p.d + 15.).abs() < 0.031;
            a.a = launch
                || (p.burn
                    && p.boost_age < 1.15
                    && p.dx.abs() < 6.
                    && w.bend(p.d + 11.).abs() < 0.043)
                || (p.can_boost() && exit && (p.fuel > 0.91 || p.tow > 0.2 || q.d > p.d + 3.));
            a.north = i == 0 && r.elapsed > 5. && r.elapsed < 5.12;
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
mod mic;
mod pad_take;
#[path = "../src/powertrain.rs"]
mod powertrain;
mod sightline;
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
    let mode = std::env::args().nth(3);
    let late = mode.as_deref() == Some("late");
    let solo = mode.as_deref() == Some("one");
    let gate = std::env::args().nth(3).as_deref() == Some("letters");
    let ride = std::env::args().nth(3).as_deref() == Some("tour");
    fs::create_dir_all(&out).unwrap();
    let mut r = Race::default();
    let mut prev = [String::new(), String::new()];
    let mut steps = String::new();
    // The short audio reel and the two gear trials start from the same
    // controls. "cruise" leaves the boost trigger alone for the entire race.
    let audio = mode.as_deref() == Some("audio");
    let cruise = mode.as_deref() == Some("cruise");
    let pencil = mode.as_deref() == Some("pencil");
    let pair_test = audio || cruise || pencil || mode.as_deref() == Some("press");
    let pair: [usize; 2] = std::array::from_fn(|i| {
        if pair_test {
            std::env::args()
                .nth(4 + i)
                .and_then(|v| v.parse().ok())
                .unwrap_or(if pencil { i + 4 } else { i })
        } else {
            i
        }
    });
    assert!(pair.iter().all(|i| *i < 6));
    let mut end = if audio { 711 } else { 3900 };
    let mut f = 0;
    let mut mic = mic::Mic::default();
    let mut entered = false;
    let mut last = [0; 2];
    let report = std::env::args().nth(4);
    // Keep the narrow framing audit. UHD measures detail in a real half screen.
    let aspect = if report.as_deref() == Some("uhd") {
        1920.0 / 2160.0
    } else {
        0.795
    };
    let mut lift = matches!(report.as_deref(), Some("camera" | "uhd"))
        .then(|| String::from("seat,seconds,height,lift\n"));
    let mut observers: [sightline::Observer; 2] = Default::default();
    let mut sight = sightline::HEADER.to_string();
    let mut record = String::from(
        "frame,player,d,x,height,speed,place,press,launches,pedal,route,shortcut,boost,stunned,toast\n",
    );
    while f < end {
        let mut input = std::array::from_fn(|i| {
            let mut a = performance(&r, i, f, course);
            if pair_test {
                if r.stage == Phase::Box {
                    // Both sticks move the selectors before anyone locks in.
                    if (7..10).contains(&f) {
                        a.x = match (pair[i] + 3 - i) % 3 {
                            1 => 1.,
                            2 => -1.,
                            _ => 0.,
                        };
                    }
                    if pair[i] > 2 && (19..22).contains(&f) {
                        a.y = -1.;
                    }
                } else if r.stage == Phase::Run {
                    a.b = if i == 0 {
                        (311..316).contains(&f)
                    } else {
                        (375..381).contains(&f)
                    };
                }
            }
            // Deliberately miss the turn at the space quilt. The second
            // toy takes the wide line towards the green pencil, then the
            // usual feedback driver tries to save it before the train.
            if pencil && i == 1 && r.stage == Phase::Run {
                let p = r.players[i];
                if (599.0..623.0).contains(&p.d) {
                    let thumb = drivers::aim_stick(&p, r.kit[i], r.track(), 15., 0.93);
                    a.x = (thumb * 10.).round() * 0.1;
                }
            }
            if cruise && matches!(r.stage, Phase::Grid | Phase::Run) {
                a.a = false;
            }
            if gate && r.stage == Phase::Run && r.course == 0 && i == 0 {
                let w = r.track();
                let p = r.players[i];
                let lane = if (w.length - 48.0..w.length + 2.).contains(&p.d) {
                    Some(-10.)
                } else if (w.length + 2.0..w.length + 25.0).contains(&p.d) {
                    Some(-1.5)
                } else {
                    None
                };
                if let Some(target) = lane {
                    a.x = drivers::aim_stick(&p, r.kit[i], w, target, 1.);
                    a.gas = 1.;
                    a.a = false;
                }
            }
            if late && i == 1 && r.stage == Phase::Run && r.elapsed < 18. {
                a = Input::default();
            }
            if solo && i == 1 {
                a = Input::default();
            }
            if ride {
                tour(&r, i, f, course, &mut a);
            }
            if !solo && i == 1 && (2..4).contains(&f) {
                a.a = true;
            }
            a
        });
        pad_take::append(&r, &mut input, &mut prev, &mut steps, f);
        for _ in 0..4 {
            r.tick(input);
            mic.tick(&r);
            if let Some(log) = &mut lift
                && r.stage == Phase::Run
            {
                for i in 0..2 {
                    if r.course == 0 {
                        observers[i].record(&r, i, aspect, &mut sight);
                    }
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
        mic.frame(f, &r);
        if pencil && (594.0..671.0).contains(&r.players[1].d) {
            let item = r.pencils.0[8];
            let p = r.players[1];
            println!(
                "pencil {f} at {:.1}, speed {:.2}, hit {}, roll {:.2}, angle {:.2}",
                p.d, p.speed, item.hits, item.roll, item.angle
            );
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
                    a.gas,
                    p.route,
                    p.shortcut,
                    p.burn,
                    p.stun > 0.,
                    p.toast
                )
                .unwrap();
                let zone = (p.d / 50.) as i32;
                if zone != last[i] || p.vy > 12. && p.air <= 1. / 30. {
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
            assert_eq!(r.humans(), if solo { 1 } else { 2 });
            assert!(r.players[..r.humans()].iter().all(|p| p.finish.is_some()));
            println!(
                "Results at frame {f}: {:?}, ramp launches {:?}, hits {:?}",
                r.players.map(|p| p.finish),
                r.players.map(|p| p.launches),
                r.players.map(|p| p.hits)
            );
        }
        f += 1;
    }
    if pair_test {
        if audio {
            assert_eq!(r.stage, Phase::Run);
        } else {
            assert!(entered);
        }
        assert_eq!(r.course, course);
        for (seat, id) in pair.into_iter().enumerate() {
            assert_eq!(r.kit[seat].model(), id);
            if course == 0 {
                assert!(r.players[seat].d > 205.);
            }
        }
    } else {
        assert!(entered);
    }
    fs::write(out.join("pads.json"), format!("{{\"steps\":[{steps}]}}\n")).unwrap();
    fs::write(
        out.join("plan.json"),
        format!("{{\"rate\":30,\"frames\":{f}}}\n"),
    )
    .unwrap();
    fs::write(out.join("prediction.csv"), record).unwrap();
    fs::write(out.join("mic.csv"), mic.log).unwrap();
    if let Some(log) = lift {
        fs::write(out.join("lift.csv"), log).unwrap();
        if course == 0 {
            fs::write(out.join("view.csv"), sight).unwrap();
        }
    }
}
