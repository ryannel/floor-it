//! Controlled back-to-back drives through the long cassette turn. Full power, cut power or spend one boost.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
fn start(k: Kit) -> Race {
    let mut r = Race {
        course: 0,
        extras: false,
        ..Race::two_players()
    };
    r.kit[0] = k;
    r.kit[1] = Kit::new(0);
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    r
}

fn main() {
    let every = std::env::args().any(|a| a == "steps");
    println!(
        "car,line,power,entry,seal,apex,exit,pull,station,offset,angle,loose,hit,wide,energy,heat,scrub,peak,catch,spurts"
    );
    for idx in 0..20 {
        let kit = if idx < 6 {
            Kit::new(idx)
        } else {
            Kit::guest(idx - 6)
        };
        for power in ["gas", "boost", "lift"] {
            for line in ["normal", "tap", "drift"] {
                let mut r = start(kit);
                let w = r.track();
                let p = &mut r.players[0];
                *p = Driver {
                    d: 754.,
                    speed: 22.,
                    fuel: 1.,
                    clean: 2.,
                    ..Default::default()
                };
                p.repose(w, kit);
                let mut read = [0f32; 5];
                let mut q = [0f32; 10];
                for n in 0..390 {
                    let line_x = drivers::aim_stick(&r.players[0], kit, w, 0., 1.);
                    let press = if line == "drift" {
                        match n {
                            12..264 => line_x.clamp(0.39, 0.84),
                            264..284 => 0.,
                            _ => line_x,
                        }
                    } else if line == "tap" && (24..36).contains(&n) {
                        0.
                    } else {
                        line_x
                    };
                    let brake = if line != "normal" && (24..36).contains(&n) {
                        1.
                    } else {
                        0.
                    };
                    let gas = if power == "lift" && (60..264).contains(&n) {
                        0.
                    } else {
                        1.
                    };
                    let last = r.players[0];
                    r.tick([
                        Input {
                            x: press,
                            brake,
                            gas,
                            a: power == "boost" && (60..258).contains(&n),
                            ..Default::default()
                        },
                        Input {
                            brake: 1.,
                            ..Default::default()
                        },
                    ]);
                    let p = r.players[0];
                    for (j, m) in [24, 60, 162, 264, 390].into_iter().enumerate() {
                        if n + 1 == m {
                            read[j] = p.speed;
                        }
                    }
                    let degrees = p.slip_angle().abs().to_degrees();
                    if n == 263 {
                        q[0] = p.d;
                        q[1] = p.x;
                    }
                    q[2] = q[2].max(degrees);
                    if degrees > 20. {
                        q[3] += STEP;
                    }
                    if p.rubbing || p.stun > 0. {
                        q[4] += STEP;
                    }
                    q[5] = q[5].max(p.x.abs());
                    let mut work = [0.; 2];
                    for (i, t) in p.tyres.wheel.iter().enumerate() {
                        work[i / 2] += (t.side * t.lateral).abs();
                    }
                    q[6] += STEP * work[0];
                    q[7] += STEP * work[1];
                    q[8] += STEP * p.tyres.scrub;
                    q[9] = q[9].max(p.speed);
                    if every && idx == 0 && n % 12 == 11 {
                        let a = p.tyres.wheel;
                        eprintln!(
                            "{line} {power} t={:4.2} x={:5.2} v={:5.2} dv={:5.2} deg={:4.1} grip={:4.2} side={:5.1} slip={:4.1},{:4.1} fwd={:5.1} work={:4.1},{:4.1} load={:x}",
                            (n + 1) as f32 * STEP,
                            p.x,
                            p.speed,
                            (p.speed - last.speed) / STEP,
                            degrees,
                            p.springs.grip(),
                            p.tyres.side_force,
                            a[0].side,
                            a[2].side,
                            a.iter().map(|t| t.forward).sum::<f32>(),
                            work[0] / p.speed,
                            work[1] / p.speed,
                            p.springs.contacts
                        );
                    }
                }
                let p = r.players[0];
                print!("{},{line},{power}", kit.name());
                for x in read.into_iter().chain(q) {
                    print!(",{x:.3}");
                }
                println!(",{},{}", p.drift.caught, p.bursts);
            }
        }
    }
}
