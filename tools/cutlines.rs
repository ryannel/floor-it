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
    println!("time,x,z,s,side,along,speed,step,hit,tag,reset,handle,ix,heading");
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
            gas: ((pace - p.speed) * 0.45 + 0.72).clamp(0., 1.),
            x: steer,
            ..Default::default()
        };
        if tick % 6 == 0 || p.contact.count > 0 && tick % 2 == 0 {
            println!(
                "{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{tick},{},{},{},{:.2},{i},{:.2}",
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
                p.yaw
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
                "{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{tick},{},{},{},{:.2},{i},{:.2}",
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
                p.yaw
            );
            break;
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
