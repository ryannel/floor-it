//! Write simulated poses for independent triangle-level testing in inspect_motion.py.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::{Bench, Input, Race, STEP};
use suspension::{Road, Springs};

fn record(k: usize, case_id: usize, tick: usize, s: Springs) {
    print!(
        "{k},{case_id},{tick},{},{},{},{},{},{}",
        s.heave, s.pitch, s.roll, s.rack, s.lift, s.contacts
    );
    let d = roads::driver(k).spec();
    for i in 0..4 {
        print!(
            ",{},{},{},{}",
            s.travel[i],
            s.wheel(d, i),
            s.spin[i],
            d.steering_angle(i, s.rack)
        );
    }
    println!(
        ",{},{},{},{}",
        s.tilt[0], s.tilt[1], s.rocker[0], s.rocker[1]
    );
}
mod roads;
fn main() {
    println!(
        "car,case,tick,ride,pitch,roll,rack,lights,contacts,c0,h0,r0,t0,c1,h1,r1,t1,c2,h2,r2,t2,c3,h3,r3,t3,front,rear,beam_2,beam_3"
    );
    for k in 0..roads::count() {
        if !cfg!(guests) {
            let mut b = Bench::open(0);
            for t in 0..840 {
                let edge = Input {
                    setup: t % 210 == 12,
                    lights: t % 210 == 31,
                    ..Input::default()
                };
                b.tick(
                    k,
                    Input {
                        a: t % 210 < 163,
                        ..edge
                    },
                    edge,
                );
                if t % 6 == 0 {
                    record(k, 0, t, b.springs);
                }
            }
        }
        let mut s = Springs::default();
        for t in 0..600 {
            let x = t as f32 * STEP;
            let steer = (x * 4.8).sin() * 1.34;
            let road = Road {
                rack: steer,
                lateral_accel: -steer * 43.,
                turn_rate: steer,
                speed: 20. + (x * 5.).sin() * 6.2,
                flying: (205..282).contains(&t),
                touchdown: if t == 282 { 18. } else { 0. },
                heights: std::array::from_fn(|i| {
                    if t >= 80 && t < 202 && i % 2 == 0 {
                        0.075 * ((x * 7. + i as f32).sin() + 1.)
                    } else {
                        0.
                    }
                }),
                ..Road::default()
            };
            s.advance(roads::driver(k).spec(), road, STEP);
            if t % 6 == 0 {
                record(k, 1, t, s);
            }
        }
        let mut r = Race::two_players();
        r.kit[0] = race::Kit::new(k % 6);
        if cfg!(guests) {
            r.field = race::SLOTS;
        }
        r.start(true);
        let seat = if cfg!(guests) {
            (2..r.active())
                .find(|&i| r.kit[i].guest && r.kit[i].toy == k)
                .unwrap()
        } else {
            0
        };
        for t in 0..120 * 120 {
            let steer = (t as f32 * 0.0093).sin() * 0.708;
            let a = Input {
                x: race::drivers::aim_stick(&r.players[0], r.kit[0], r.track(), steer * 3., 1.),
                gas: 1.,
                a: t % 360 < 210,
                lights: t % 905 == 1,
                ..Input::default()
            };
            r.tick([a, Input::default()]);
            if t % 56 == 0 {
                record(k, 2, t, r.players[seat].springs);
            }
            if r.players[seat].finish.is_some() {
                break;
            }
        }
    }

    // Preserve independent extremes for every wheel, car, surface and drive
    // style. Consecutive samples of the same extreme are not independent.
    // Eliminate duplicate poses before doing exact triangle intersections.
    use std::collections::BTreeMap;
    let mut peaks = BTreeMap::new();
    let mut samples = BTreeMap::new();
    roads::exercise(4, |room, k, mode, tick, r, seat| {
        let p = r.players[seat];
        let s = p.springs;
        let case = 3 + room * 4 + mode;
        let key = (k, case, tick);
        if tick % 148 == 0 {
            samples.insert(key, s);
        }
        let mut keep = |axis: usize, value: f32| {
            let item = peaks.entry((k, case, axis)).or_insert((value, key, s));
            if value > item.0 {
                *item = (value, key, s);
            }
        };
        for (i, x) in [
            s.pitch,
            s.roll,
            s.heave,
            s.rack,
            s.pitch + s.roll,
            s.pitch - s.roll,
        ]
        .into_iter()
        .enumerate()
        {
            keep(2 * i, x);
            keep(2 * i + 1, -x);
        }
        let d = roads::driver(k).spec();
        for i in 0..4 {
            let h = s.travel[i] / d.up;
            let turn = d.steering_angle(i, s.rack).abs();
            let base = 12 + i * 8;
            keep(base, h);
            keep(base + 1, -h);
            keep(base + 2, h + turn);
            keep(base + 3, turn - h);
            keep(base + 4, s.piston[i].abs());
            keep(base + 5, s.load[i]);
            keep(base + 6, s.height(d, i));
            keep(base + 7, -s.height(d, i));
        }
    });
    for (_, key, s) in peaks.into_values() {
        samples.insert(key, s);
    }
    for ((k, case, tick), s) in samples {
        record(k, case, tick, s);
    }
}
