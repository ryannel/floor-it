//! Same race with one factor at a time reversed. Mirroring the grid does
//! not change a controller ID. Change course side after the launch ramp so
//! the physical starting slot is independent of the two fork decisions.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::fmt::Write;

fn run(heat: usize, pair: usize, bits: usize) -> String {
    let slot = bits & 1;
    let car = (bits >> 1) & 1;
    let line = (bits >> 2) & 1;
    let timing = (bits >> 3) & 1;
    let mut r = Race {
        pace: Pace::Club,
        heat: heat as u32,
        ..Race::two_players()
    };
    for i in 0..2 {
        r.kit[i] = Kit::new(pair * 2 + (i ^ car));
    }
    r.start(true);
    let w = r.track();
    if slot == 1 {
        for i in 0..2 {
            r.players[i].x = -r.players[i].x;
            r.players[i].repose(w, r.kit[i]);
        }
    }
    let mut pad = [Input::default(); 2];
    let mut leads = [f32::NAN; 14];
    let goals = [
        36.,
        175.,
        w.merge,
        track::MOON[1],
        975.,
        w.length,
        w.length + 36.,
        w.length + w.merge,
        w.length + track::MOON[1],
        w.length + 953.,
        w.length + w.bridge,
        w.length + w.cut_limits().0,
        w.length + w.cut_limits().1,
        2. * w.length - 2.,
    ];
    let mut burn = [0.; 2];
    let mut edge = [0.; 2];
    let mut cut = [0; 2];
    for n in 0..120 * 145 {
        if n % 18 == 0 {
            pad = std::array::from_fn(|i| {
                let p = r.players[i];
                let s = w.wrap(p.d);
                let pick = if p.d < 54. { slot } else { line };
                let x: f32 = if i ^ pick == 0 { -1.97 } else { 1.97 };
                let lane = if p.shortcut {
                    3.71
                } else if (w.fork - 26.0..w.merge).contains(&s) {
                    x.signum() * 3.63
                } else {
                    x
                };
                match r.stage {
                    Phase::Run => Input {
                        a: (r.elapsed - [0.40, 1.26][i ^ timing]).abs() < 0.108,
                        x: (drivers::aim_stick(&p, r.kit[i], w, lane, 1.) * 6.).round() / 6.,
                        gas: 1.,
                        ..Default::default()
                    },
                    Phase::Grid if i ^ timing == 0 && r.countdown < 1.32 => Input {
                        gas: 0.7,
                        ..Default::default()
                    },
                    _ => Input::default(),
                }
            });
        }
        let prior = [r.players[0].shortcut, r.players[1].shortcut];
        r.tick(pad);
        if r.stage == Phase::Results {
            break;
        }
        let [a, b, ..] = r.players;
        for (marker, at) in leads.iter_mut().zip(goals) {
            if marker.is_nan() && a.d.max(b.d) >= at {
                *marker = a.d - b.d;
            }
        }
        for i in 0..2 {
            let p = r.players[i];
            if p.burn {
                burn[i] += STEP;
            }
            if p.rubbing {
                edge[i] += STEP;
            }
            if p.shortcut && !prior[i] {
                cut[i] += 1;
            }
        }
    }
    let [a, b, ..] = r.players;
    let mut line = format!("{heat},{pair},{slot},{car},{line},{timing}");
    for m in leads {
        write!(line, ",{m:.2}").unwrap();
    }
    write!(
        line,
        ",{:.2},{:.2},{:.2},{:.2},{},{},{},{},{:.3},{:.3},{}",
        burn[0],
        burn[1],
        edge[0],
        edge[1],
        cut[0],
        cut[1],
        a.hits,
        b.hits,
        a.finish.unwrap_or(0.),
        b.finish.unwrap_or(0.),
        r.players[..r.active()]
            .iter()
            .filter(|p| p.finish.is_some())
            .count()
    )
    .unwrap();
    line
}

fn main() {
    let count = std::env::args()
        .nth(1)
        .and_then(|n| n.parse::<usize>().ok())
        .unwrap_or(2);
    println!(
        "heat,pair,slot,car,line,early,launch,alarm,fort,moon,town,lap,launch2,fort2,moon2,town2,hinge,entry,merge,flag,boost1,boost2,rail1,rail2,cut1,cut2,hits1,hits2,t1,t2,finishers"
    );
    let group: Vec<_> = (0..4)
        .map(|shard| {
            std::thread::spawn(move || {
                let mut log = String::new();
                for heat in 0..count {
                    for pair in 0..3 {
                        for i in 0..4 {
                            writeln!(log, "{}", run(heat, pair, shard + 4 * i)).unwrap();
                        }
                    }
                }
                log
            })
        })
        .collect();
    for j in group {
        print!("{}", j.join().unwrap());
    }
}
