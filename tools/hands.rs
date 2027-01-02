//! Offline inputs only. The game has no controller with a target lane.
//! Measure steering latency in the room and rehearse a driver who can make
//! only a few corrections a second. Do not equate this with a play test.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use glam::Vec3;
use race::*;
fn at(k: Kit, d: f32, x: f32, speed: f32) -> Race {
    let mut r = Race {
        extras: false,
        ..Race::two_players()
    };
    r.kit[0] = k;
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    let w = r.track();
    let mut p = Driver {
        d,
        x,
        speed,
        clean: 2.,
        fuel: 1.,
        ..Default::default()
    };
    p.repose(w, k);
    r.players[0] = p;
    // Park behind the grid, out of the way of the entire lap.
    r.players[1].d = -14.;
    r.players[1].x = -7.93;
    r
}
fn roll(r: &mut Race, x: f32, digital: bool, brake: f32, a: bool) -> Driver {
    let input = Input {
        x,
        digital,
        gas: 1.,
        brake,
        a,
        ..Default::default()
    };
    r.tick([
        input,
        Input {
            brake: 1.,
            ..Default::default()
        },
    ]);
    r.players[0]
}
fn tap(toy: usize, base: Race) {
    for throttle in 0..3 {
        let mut start = base;
        start.players[0].speed = [13., 21.7, 30.][throttle];
        for _ in 0..21 {
            roll(&mut start, 0., false, 0., throttle == 2);
        }
        let w = start.track();
        let init = start.players[0];
        let axis = init.frame(w).right;
        for (digital, pressure) in [(true, 1.), (false, 1.), (false, 0.44)] {
            for frames in [6, 10, 16, 24, 36, 60, 90, 120] {
                let mut r = start;
                let mut straight = start;
                let mut first = 0;
                let mut yaw = 0_f32;
                let mut control = 0_f32;
                let mut max_angle = 0_f32;
                let mut peak = 0_f32;
                let mut diff = 0_f32;
                let mut released = 0_f32;
                let mut settle = 0;
                let mut clear = true;
                let mut quiet = 0;
                for i in 0..152 {
                    let p = roll(
                        &mut r,
                        if i < frames { pressure } else { 0. },
                        digital,
                        0.,
                        throttle == 2,
                    );
                    let q = roll(&mut straight, 0., false, 0., throttle == 2);
                    let turn = (q.tyres.yaw_rate - p.tyres.yaw_rate).to_degrees();
                    yaw += turn * STEP;
                    control += turn.abs() * STEP;
                    if i == frames - 1 {
                        released = yaw;
                    }
                    if turn.abs() > 1. && first == 0 {
                        first = i + 1;
                    }
                    if i >= frames && quiet < 6 {
                        if turn.abs() > 1. {
                            settle = i + 1 - frames;
                            quiet = 0;
                        } else {
                            quiet += 1;
                        }
                    }
                    if i == 119 && clear {
                        diff = (p.frame(w).at - q.frame(w).at).dot(axis);
                    }
                    max_angle = max_angle.max(p.slip_angle().abs().to_degrees());
                    peak = peak.max(turn);
                    clear &= !p.rubbing && p.contact.strikes == 0;
                }
                println!(
                    "{toy},{throttle},{},{pressure:.2},{:.0},{:.2},{:.0},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.0},{}",
                    digital as usize,
                    frames as f32 * STEP * 1000.,
                    init.speed,
                    first as f32 * STEP * 1000.,
                    released,
                    yaw,
                    diff,
                    max_angle,
                    peak,
                    control,
                    settle as f32 * STEP * 1000.,
                    clear as usize
                );
            }
        }
    }
}

fn line(p: &Driver, w: &track::Track, ahead: f32, side: f32) -> Vec3 {
    let d = p.d + ahead;
    let s = w.wrap(d);
    let align = |start: f32, end: f32| s >= start - 14. && s < end + 3.;
    let x = if align(w.fork, w.merge) || align(track::MOON[0], track::MOON[1]) {
        let sign = if p.route != 0 { p.route as f32 } else { side };
        sign * 3.47
    } else if p.shortcut {
        4.3
    } else if (389. ..441.).contains(&s) || (898. ..949.).contains(&s) {
        2.7
    } else if (659. ..708.).contains(&s) {
        -3.
    } else {
        -0.33
    };
    w.route(d, x, p.shortcut).at
}
// Use a single visible target and the angle from the previous observation.
// No access to wheel forces, upcoming curvature, hidden paths or contact.
fn drive(toy: usize, keys: bool, steps: usize, side: f32, look: f32, giving: bool) {
    let mut r = at(Kit::new(toy), 0., side * 2.35, 0.);
    let w = r.track();
    let mut error = 0_f32;
    let mut x = 0_f32;
    let mut last = 0_f32;
    let mut presses = 0;
    let mut flips = 0;
    let mut time_away = 0.;
    let mut low = 0.;
    let mut max_x = 0_f32;
    let mut total = 0.;
    let mut runs = 0;
    let mut sides = 0.;
    let mut scrape = 0.;
    let mut first_stop = -1_f32;
    let mut slide = 0.;
    let mut length = 0_f32;
    let mut started = false;
    for frame in 0..120 * 95 {
        let p = r.players[0];
        if p.d >= w.length || r.stage != Phase::Run {
            break;
        }
        let s = w.wrap(p.d);
        if frame % steps == 0 {
            // new observation
            let sight = p.frame(w);
            let dir = sight.forward * p.yaw.cos() - sight.right * p.yaw.sin();
            let span = (p.speed * look).clamp(8., 30.);
            let goal = (line(&p, w, span, side) - sight.at)
                .with_y(0.)
                .normalize_or_zero();
            let e = goal.cross(dir).y.atan2(goal.dot(dir));
            let x0 = x;
            let turn = e + ((e - error) * 0.141 / (STEP * steps as f32)).clamp(-0.24, 0.24);
            error = e;
            x = if keys {
                if turn.abs() > 0.110 || (turn * x > 0.077) {
                    turn.signum()
                } else {
                    0.
                }
            } else {
                let d = (turn * 2.44).clamp(-1., 1.);
                (d * 12.).round() / 12.
            };
            if x * x0 <= 0. && x != 0. {
                presses += 1;
                if x * last < 0. {
                    flips += 1;
                }
            }
            if x != 0. {
                last = x;
            }
        }
        if giving && (758. ..762.).contains(&s) && x > 0.32 && !started {
            started = true;
            slide = r.elapsed;
        }
        let brake = if started && r.elapsed - slide < 0.10 {
            1.
        } else {
            0.
        };
        let q = roll(&mut r, x, keys, brake, false);
        if q.x.abs() > 7.6 {
            time_away += STEP;
        }
        if q.rubbing {
            scrape += STEP;
        }
        if q.speed < 5. && frame > 240 {
            low += STEP;
            if first_stop < 0. {
                first_stop = s;
            }
        }
        if q.slip_angle().abs() > 0.27 {
            sides += STEP;
            if started && r.elapsed - slide < 3. {
                length += STEP;
            }
        }
        max_x = max_x.max(q.x.abs());
        total += q.x.abs();
        runs += 1;
        if std::env::var_os("HANDS_TRACE").is_some() && frame % 5 == 0 {
            eprintln!(
                "{:.3},{s:.2},{:.2},{:.2},{x:.2},{:.2},{:.2},{:.2},{:.3},{:.2},{:.2},{:.2},{},{}",
                r.elapsed,
                p.x,
                p.dx,
                p.steer,
                p.speed,
                p.yaw.to_degrees(),
                error,
                p.slip_angle().to_degrees(),
                p.drift.side,
                p.tyres.yaw_rate,
                p.contact.tag,
                p.contact.strikes
            );
        }
    }
    let p = r.players[0];
    let t = r.elapsed;
    println!(
        "{toy},{},{steps},{side},{look:.2},{},{:.1},{t:.2},{:.2},{:.2},{max_x:.1},{time_away:.2},{low:.2},{scrape:.2},{sides:.2},{:.2},{:.2},{:.2},{},{},{first_stop:.1},{length:.2}",
        keys as usize,
        giving as usize,
        p.d,
        p.d / t,
        total / runs as f32,
        presses as f32 / t,
        flips as f32 / t,
        p.x,
        p.contact.strikes,
        p.contact.resets
    );
}
// The other player has come to a dead stop. A halfway off-centre
// bumper, a straight impact, steering away, and keeping the power down.
fn parked() {
    println!(
        "toy,other,side,offset,pace,braking,progress,pass,low,worst,turn,sideways,contacts,resets,spin"
    );
    for i in 0..6 {
        let k = Kit::new(i);
        let base = at(k, 42., 0., 0.);
        for j in 0..6 {
            for side in [-1_f32, 1.] {
                for offset in [0., 0.82] {
                    for pace in [3.2, 24.] {
                        for braking in [false, true] {
                            let mut r = base;
                            let b = Kit::new(j);
                            r.kit[1] = b;
                            let w = r.track();
                            let mut p = r.players[0];
                            p.x = side * offset;
                            p.speed = pace;
                            p.repose(w, k);
                            r.players[0] = p;
                            let sep = b.footprint()[2] + k.footprint()[1];
                            let mut q = Driver {
                                d: 42. + sep + pace * 0.19,
                                ..Default::default()
                            };
                            q.repose(w, b);
                            r.players[1] = q;
                            let mut pass = -1.;
                            let mut low = 0.;
                            let mut turn = 0.;
                            let mut worst = pace;
                            let mut spin = 0_f32;
                            let mut sideways = 0.;
                            let mut want = 0.;
                            for n in 0..420 {
                                let p = r.players[0];
                                let q = r.players[1];
                                let across = (p.x - q.x) * side;
                                if n == 0 || n >= 49 && (n - 49) % 19 == 0 {
                                    want = if n < 49 {
                                        0.
                                    } else if p.d > q.d + sep {
                                        0.
                                    } else if across < 2.1 && -p.yaw * side < 0.79 {
                                        side
                                    } else if -p.yaw * side > 0.16 {
                                        -side
                                    } else {
                                        0.
                                    };
                                }
                                r.tick([
                                    Input {
                                        x: want,
                                        digital: true,
                                        gas: 1.,
                                        ..Default::default()
                                    },
                                    Input {
                                        brake: braking as u8 as f32,
                                        ..Default::default()
                                    },
                                ]);
                                if n >= 49 && p.speed < 3. {
                                    low += STEP;
                                }
                                worst = worst.min(p.speed);
                                spin = spin.max(p.slip_angle().abs());
                                if n == 160 {
                                    turn = -p.yaw * side;
                                    sideways = across;
                                }
                                if p.d > q.d + sep && pass < 0. {
                                    pass = n as f32 * STEP;
                                }
                            }
                            let p = r.players[0];
                            println!(
                                "{i},{j},{side},{offset:.2},{pace:.1},{},{:.2},{pass:.2},{low:.2},{worst:.2},{turn:.2},{sideways:.2},{},{},{spin:.2}",
                                braking as usize,
                                p.d - 42.,
                                p.rub.count,
                                p.contact.resets
                            );
                        }
                    }
                }
            }
        }
    }
}
// A child tries the same brake tap on the long bend with one finger down.
// Keep the steering fixed until the voluntary unwind. Measure a matching
// clean run rather than rewarding a drift for skipping part of the bend.
fn arcs() {
    println!(
        "toy,keys,power,trigger,hold,offset,pace,peak,long,wide,err,low,finish,speed,clear,catch,settle,charge,after,turn,side,maxturn"
    );
    for toy in 0..6 {
        let k = Kit::new(toy);
        let mut start = at(k, 748.6, 0., 22.);
        for _ in 0..31 {
            roll(&mut start, 0.64, false, 0., false);
        }
        for (keys, pressure) in [(true, 1.), (false, 1.), (false, 0.76), (false, 0.62)] {
            for trigger in [0, 12, 24] {
                for hold in [132, 216, 292] {
                    for offset in [0, 18] {
                        let mut r = start;
                        let mut long = 0_f32;
                        let mut wide = 0_f32;
                        let mut low = 100_f32;
                        let mut peak = 0_f32;
                        let mut error = 0.;
                        let mut contact = false;
                        let mut settle = 0;
                        let mut direction = 0.;
                        let mut exit = 0.;
                        let mut turn = 0.;
                        let mut maximum = 0_f32;
                        let mut across = 0.;
                        let mut end_x = 0.;
                        for n in 0..hold + 74 {
                            let pressed = n < hold;
                            let brake = if n >= offset && n < offset + trigger {
                                1.
                            } else {
                                0.
                            };
                            let p = roll(
                                &mut r,
                                if pressed { pressure } else { 0. },
                                keys,
                                brake,
                                false,
                            );
                            let angle = p.slip_angle().abs().to_degrees();
                            if pressed {
                                peak = peak.max(angle);
                                maximum = maximum.max(p.tyres.yaw_rate.abs().to_degrees());
                                if angle > 17. {
                                    long += STEP;
                                }
                                wide = wide.max(p.x.abs());
                                if p.x.abs() < 7. && !p.rubbing && angle > 17. {
                                    error += STEP;
                                }
                                low = low.min(p.speed);
                                contact |= p.rubbing || p.contact.strikes > 0;
                                exit = p.speed;
                                direction = p.yaw.to_degrees();
                                turn = p.d - 754.;
                                across = p.dx;
                                end_x = p.x;
                            } else if angle > 4.0 {
                                settle = n + 1 - hold;
                            }
                        }
                        let q = r.players[0];
                        println!(
                            "{toy},{},{pressure:.2},{trigger},{hold},{offset},{:.2},{peak:.2},{long:.3},{wide:.2},{error:.3},{low:.2},{end_x:.2},{exit:.2},{},{},{:.2},{:.2},{direction:.2},{turn:.2},{across:.2},{maximum:.1}",
                            keys as usize,
                            start.players[0].speed,
                            (!contact) as usize,
                            q.drift.caught,
                            settle as f32 * STEP,
                            q.fuel
                        );
                    }
                }
            }
        }
    }
}
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.first().is_some_and(|s| s == "slide") {
        arcs();
        return;
    }
    if args.first().is_some_and(|s| s == "park") {
        parked();
        return;
    }
    if args.is_empty() || args[0] == "tap" {
        println!(
            "toy,pace,keys,pressure,ms,speed,latency,release,yaw,lane,slip,peak,arc,settle,clear"
        );
        for i in 0..6 {
            tap(i, at(Kit::new(i), 31., 0., 12.));
        }
    } else {
        println!(
            "toy,keys,steps,side,look,drift,progress,time,avg,error,edge,out,slow,scrape,loose,taps,flips,final,contacts,resets,stall,slide"
        );
        if args[0] == "one" {
            drive(
                args[1].parse().unwrap(),
                args[2] == "key",
                args[3].parse().unwrap(),
                args[4].parse().unwrap(),
                args[5].parse().unwrap(),
                args[6] == "slide",
            );
            return;
        }
        let observation = [14, 20, 27];
        std::thread::scope(|s| {
            for toy in 0..6 {
                s.spawn(move || {
                    for keys in [false, true] {
                        for delay in observation {
                            for side in [-1., 1.] {
                                for look in [0.62, 0.81, 1.04] {
                                    drive(toy, keys, delay, side, look, false);
                                }
                            }
                        }
                    }
                });
            }
        });
    }
}
