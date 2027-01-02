//! Take shortcuts on purpose. The driver aims at a later point and
//! operates the normal steering and throttle. Never writes progress.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use glam::Vec3;
use race::*;
// Trace a drawn line with the normal race controls, starting in a lane.
// Coordinates on stdin are x,z on the bedroom floor. No direction assist
// or extra velocity. This path is independent of the lap projection.
fn trace(r: Race, args: &[String]) {
    let start: f32 = args[0].parse().unwrap();
    let x: f32 = args[1].parse().unwrap();
    let pace: f32 = args[2].parse().unwrap();
    let toy: usize = args[3].parse().unwrap();
    let boost = args.iter().any(|a| a == "boost");
    let pulse = args.iter().any(|a| a == "pulse");
    let full = boost || pulse || args.iter().any(|a| a == "full");
    let clock = args.iter().any(|a| a == "clock");
    let k = if toy < 6 {
        Kit::new(toy)
    } else {
        Kit::guest(toy - 6)
    };
    let w = r.track();
    let line: Vec<Vec3> = std::io::stdin()
        .lines()
        .map(|l| {
            let p = l
                .unwrap()
                .split_whitespace()
                .map(|s| s.parse::<f32>().unwrap())
                .collect::<Vec<_>>();
            Vec3::new(p[0], 0., p[1])
        })
        .collect();
    let mut game = r;
    game.kit[0] = k;
    // A follower testing the last corner sees the same open hinge
    // as the driver using the banked line in compare().
    if args.iter().any(|a| a == "open") {
        game.bridge_clock = 0.5;
        game.bridge_lap = 0;
    }
    let mut p = Driver {
        d: start,
        x,
        speed: pace,
        clean: 2.,
        fuel: 1.,
        route: if w.inside(start) {
            x.signum() as i32 as _
        } else {
            0
        },
        ..Default::default()
    };
    p.height = w.ramp(start, p.x);
    p.climbing = p.height > 0.;
    p.approach_ramp(w);
    p.repose(w, k);
    game.players[0] = p;
    let mut i = 0;
    let mut dist = 0.;
    let mut ruler = false;
    println!("time,x,z,s,side,along,speed,step,hit,tag,reset,handle,ix,heading,ruler,free_floor");
    for tick in 0..(35. / STEP) as u32 {
        let frame = p.frame(w);
        let at = frame.at.with_y(0.);
        let near = (i..(i + 50).min(line.len()))
            .min_by(|&a, &b| {
                line[a]
                    .distance_squared(at)
                    .total_cmp(&line[b].distance_squared(at))
            })
            .unwrap();
        i = near;
        let mut j = near;
        let look = (p.speed * 0.52).clamp(4.6, 13.);
        while j + 1 < line.len() && line[j].distance_squared(at) < look * look {
            j += 1;
        }
        let wish = line[j] - at;
        let ang = wish.dot(frame.right).atan2(wish.dot(frame.forward)) + p.yaw;
        let turn = ang.sin().atan2(ang.cos());
        let steer = driving::thumb((turn * 3.48 + 0.38 * p.tyres.yaw_rate).clamp(-1., 1.));
        let input = Input {
            gas: if full {
                1.
            } else {
                ((pace - p.speed) * 0.45 + 0.72).clamp(0., 1.)
            },
            a: boost || pulse && (tick as f32 * STEP) < 0.85,
            x: steer,
            ..Default::default()
        };
        ruler |= p.shortcut;
        if clock || tick % 6 == 0 || p.contact.count > 0 && tick % 2 == 0 {
            println!(
                "{:.4},{:.2},{:.2},{:.4},{:.2},{:.2},{:.2},{tick},{},{},{},{:.2},{i},{:.2},{},{}",
                tick as f32 * STEP,
                at.x,
                at.z,
                p.d,
                p.x,
                dist,
                p.speed,
                p.contact.count,
                p.contact.tag,
                p.contact.resets,
                steer,
                p.yaw,
                u8::from(ruler),
                u8::from(p.floor.is_some())
            );
        }
        if i + 2 >= line.len()
            || p.contact.resets > 0
            || at.distance(line[i]) > 19.
            || p.finish.is_some()
        {
            break;
        }
        game.tick([input, Input::default()]);
        p = game.players[0];
        dist += (p.frame(w).at - at).with_y(0.).length();
        if p.contact.count > 0 && !args.iter().any(|a| a == "follow") {
            println!(
                "{:.4},{:.2},{:.2},{:.4},{:.2},{:.2},{:.2},{tick},{},{},{},{:.2},{i},{:.2},{},{}",
                tick as f32 * STEP,
                at.x,
                at.z,
                p.d,
                p.x,
                dist,
                p.speed,
                p.contact.count,
                p.contact.tag,
                p.contact.resets,
                steer,
                p.yaw,
                u8::from(ruler),
                u8::from(p.floor.is_some())
            );
            break;
        }
    }
}
// Pair a tempting straight chord with the drive around the same bend.
// Equal entry speed, starting point, throttle and charge. For the probe,
// even allow the shortcut to start already pointed towards the exit.
// Every mode uses the actual tyres, suspension, steering and throttle.
// A run counts only at the common exit, one straight after rejoining.
// Boost column 0 = save it, 1 = hold, 2 = 0.85 s at entry then lift.
fn compare(base: Race, args: &[String]) {
    let w = base.track();
    let centred = args.iter().any(|s| s == "centre");
    let starts = if args.first().is_some_and(|s| s == "bedroom") {
        vec![
            (180., 306.),
            (300., 510.),
            (330., 630.),
            (488., 608.),
            (660., 960.),
            (960., w.length + 30.),
            (990., w.length + 30.),
        ]
    } else if args.len() >= 2 {
        vec![(args[0].parse().unwrap(), args[1].parse().unwrap())]
    } else {
        vec![
            (0., 68.),
            (72., 164.),
            (108., 176.),
            (306., 502.),
            (390., 482.),
            (510., 682.),
            (612., 672.),
            (660., 856.),
            (750., 826.),
            (900., 1016.),
        ]
    };
    println!(
        "start,target,toy,boost,line,metres,progress,max_offset,time,exit_speed,contacts,resets,finished"
    );
    for (start, target) in starts {
        let a = w.frame(start, 0.);
        let b = w.frame(target, 0.);
        let side = if a.right.dot(b.at - a.at) < 0. {
            -1.
        } else {
            1.
        };
        let aim = b.at + b.right * side * 2.7;
        // Enter a split from the centre so either branch is reachable.
        let fork = [w.fork, track::MOON[0]]
            .into_iter()
            .any(|d| start < d && target > d);
        let ruler = start < w.cut_limits().0 && target > w.cut_limits().1;
        let entry = if centred || fork {
            0.
        } else if ruler {
            3.2
        } else {
            side * 4.9
        };
        let delta = aim - a.at - a.right * entry;
        let incoming = -delta.dot(a.right).atan2(delta.dot(a.forward));
        for toy in 0..6 {
            for boost in [0, 1, 2] {
                let lanes = ["cut", "middle", "apex", "inside"];
                let choices: &[&str] = if fork {
                    &["cut", "left", "right"]
                } else if ruler {
                    &["cut", "middle", "ruler"]
                } else {
                    &lanes
                };
                for &lane in choices {
                    let shortcut = lane == "cut";
                    let mut r = base;
                    let k = Kit::new(toy);
                    r.kit[0] = k;
                    let yaw = if shortcut { incoming } else { 0. };
                    let mut p = Driver {
                        d: start,
                        x: entry,
                        speed: 22.,
                        dx: -22. * yaw.sin(),
                        yaw,
                        clean: 2.,
                        fuel: 1.,
                        ..Default::default()
                    };
                    p.height = w.ramp(start, p.x);
                    p.climbing = p.height > 0.;
                    p.approach_ramp(w);
                    p.repose(w, k);
                    r.players[0] = p;
                    // Both drivers may use a bridge just dropped by the leader.
                    if ruler {
                        r.bridge_clock = 0.5;
                        r.bridge_lap = 0;
                    }
                    let mut branch = 0;
                    let mut crossed = false;
                    let mut home = false;
                    let (mut length, mut far, mut t) = (0., 0f32, 0.);
                    let final_mark: f32 = target + 23.;
                    for _ in 0..(24. / STEP) as usize {
                        let frame = p.frame(w);
                        let at = frame.at.with_y(0.);
                        let steer = if shortcut {
                            let mut wish = (aim - at).with_y(0.);
                            home |= wish.length() < 8.
                                || wish.dot(b.forward) < 0. && wish.length() < 15.;
                            if home {
                                wish =
                                    (w.frame((p.d + 11.).max(target + 8.), 0.).at - at).with_y(0.);
                            }
                            let turn = wish
                                .dot(frame.right)
                                .atan2(wish.dot(frame.forward.with_y(0.).normalize_or_zero()))
                                + p.yaw;
                            driving::thumb(
                                (turn.sin().atan2(turn.cos()) * 3.47 + 0.38 * p.tyres.yaw_rate)
                                    .clamp(-1., 1.),
                            )
                        } else {
                            let inside = match lane {
                                "apex" => 2.81 * side,
                                "inside" => 4.9 * side,
                                _ => 0.,
                            };
                            // Taper to the middle after the bend. Commit to one
                            // branch of a split instead of following the join.
                            let mut target_x =
                                inside * track::smooth((final_mark - p.d - 4.) / 19.);
                            if lane == "ruler" && p.d < w.cut_limits().1 {
                                target_x = if p.shortcut { 3.75 } else { 5.05 };
                            } else if ruler && p.d < w.cut_limits().0 {
                                target_x = -2.35;
                            } else if fork && (w.inside(w.wrap(p.d + 25.)) || w.inside(w.wrap(p.d)))
                            {
                                target_x = if lane == "left" { -3.58 } else { 3.58 };
                            } else if w.inside(w.wrap(p.d + 10.)) || w.inside(w.wrap(p.d)) {
                                target_x = side * target_x.abs().max(2.917);
                            }
                            drivers::aim_stick(&p, k, w, target_x, 1.)
                        };
                        r.tick([
                            Input {
                                x: steer,
                                gas: 1.,
                                a: boost == 1 || boost == 2 && t < 0.85,
                                ..Default::default()
                            },
                            Input::default(),
                        ]);
                        p = r.players[0];
                        crossed |= p.shortcut;
                        if p.route != 0 {
                            branch = p.route;
                        }
                        length += (p.frame(w).at - at).with_y(0.).length();
                        far = far.max(p.x.abs());
                        t += STEP;
                        if p.contact.resets > 0
                            || p.contact.count > 0
                            || p.d >= final_mark
                            || p.speed < 5.
                            || p.finish.is_some()
                        {
                            break;
                        }
                    }
                    let used_line = match lane {
                        "left" => branch == -1,
                        "right" => branch == 1,
                        "ruler" => crossed,
                        "cut" => true,
                        _ => !crossed,
                    };
                    let pass = used_line
                        && p.d >= final_mark
                        && p.floor.is_none()
                        && p.x.abs() < 7.3
                        && p.speed > 10.
                        && p.contact.count == 0
                        && p.contact.resets == 0;
                    println!(
                        "{start},{target},{toy},{},{lane},{length:.2},{:.2},{far:.2},{t:.3},{:.2},{},{},{}",
                        boost,
                        p.d - start,
                        p.speed,
                        p.contact.count,
                        p.contact.resets,
                        u8::from(pass)
                    );
                }
            }
        }
    }
}

fn main() {
    let mut r = Race {
        extras: false,
        ..Race::two_players()
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    let w = r.track();
    r.players[1].d = w.length * 0.5;
    r.players[1].finish = Some(0.);
    if std::env::args().nth(1).as_deref() == Some("compare") {
        compare(r, &std::env::args().skip(2).collect::<Vec<_>>());
        return;
    }
    if std::env::args().nth(1).as_deref() == Some("path") {
        trace(r, &std::env::args().skip(2).collect::<Vec<_>>());
        return;
    }
    let requested = std::env::args()
        .skip(1)
        .map(|a| a.parse::<f32>().unwrap())
        .collect::<Vec<_>>();
    println!(
        "start,target,side,metres,progress,banked,far,time,contacts,finish,still_short,resets"
    );
    for seg in 0..(w.length / 6.) as u32 {
        let start = seg as f32 * 6.;
        if w.inside(start) {
            continue;
        }
        for n in 0..26 {
            let target = start + 28. + 8. * n as f32;
            if w.inside(w.wrap(target)) || target > w.length + 16. {
                continue;
            }
            if !requested.is_empty() && requested[..2] != [start, target] {
                continue;
            }
            let a = w.frame(start, 0.);
            let b = w.frame(target, 0.);
            if (b.at - a.at).length() > (target - start) * 0.949 {
                continue;
            }
            let side = if a.right.dot(b.at - a.at) < 0. {
                -1.
            } else {
                1.
            };
            let aim = b.at + b.right * side * 2.7;
            let mut game = r;
            let k = Kit::new(0);
            game.kit[0] = k;
            let pace = 22.;
            let yaw = -(aim - a.at - a.right * side * 4.9)
                .dot(a.right)
                .atan2((aim - a.at).dot(a.forward));
            if yaw.abs() > 1.24 {
                continue;
            }
            let mut p = Driver {
                d: start,
                x: 4.9 * side,
                speed: pace,
                dx: -yaw.sin() * pace,
                yaw,
                fuel: 1.,
                clean: 1.,
                ..Default::default()
            };
            p.height = w.ramp(start, p.x);
            p.climbing = p.height > 0.;
            p.approach_ramp(w);
            p.repose(w, k);
            game.players[0] = p;
            let [mut metres, mut banked, mut far, mut t] = [0_f32; 4];
            let mut home = false;
            for step in 0..(((target - start + 45.) / 15.) / STEP) as i32 {
                let frame = p.frame(w);
                let dir = frame.forward.with_y(0.).normalize_or_zero();
                let at = frame.at.with_y(0.);
                let mut wish = (aim - at).with_y(0.);
                if wish.length() < 8. || wish.dot(b.forward) < 0. && wish.length() < 15. {
                    home = true;
                }
                if home {
                    wish = (w.frame((p.d + 11.).max(target + 8.), 0.).at - at).with_y(0.);
                }
                let ang = wish.dot(frame.right).atan2(wish.dot(dir)) + p.yaw;
                let turn = ang.sin().atan2(ang.cos());
                let steer = driving::thumb((turn * 3.47 + 0.38 * p.tyres.yaw_rate).clamp(-1., 1.));
                if !requested.is_empty() && step % 20 == 0 {
                    eprintln!(
                        "{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2}",
                        p.d, p.x, at.x, at.z, p.speed, metres, steer, p.yaw
                    );
                }
                game.tick([
                    Input {
                        gas: 1.,
                        x: steer,
                        ..Default::default()
                    },
                    Input::default(),
                ]);
                p = game.players[0];
                metres += (p.frame(w).at - at).with_y(0.).length();
                banked = banked.max((p.d - start) - metres);
                far = far.max(p.x.abs());
                t += STEP;
                if p.contact.resets > 0
                    || p.contact.count > 0
                    || p.d >= target + 23.
                    || p.speed < 5.
                    || p.finish.is_some()
                {
                    break;
                }
            }
            let clear = p.d >= target
                && p.floor.is_none()
                && p.x.abs() < 7.3
                && p.speed > 10.
                && p.contact.count == 0;
            println!(
                "{start},{target},{side},{metres:.1},{:.1},{banked:.1},{far:.1},{t:.2},{},{},{:.1},{}",
                p.d - start,
                p.contact.count,
                u8::from(clear),
                target - p.d,
                p.contact.resets
            );
        }
    }
}
