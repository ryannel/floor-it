//! Last bend, isolated from the pack. Same toy, speed, reaction time and
//! controller quantisation. Cross every path with the same boost choices.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;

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
    let (a, b) = w.cut_limits();
    let args: Vec<_> = std::env::args().skip(1).collect();
    let trace = !args.is_empty();
    let trace_car: usize = args
        .first()
        .and_then(|s| s.parse().ok())
        .unwrap_or_default();
    let trace_burn: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or_default();
    if trace {
        println!("toy,line,t,station,x,dx,v,cut,hit,grind,slip,boost,pad,h")
    } else {
        println!(
            "toy,line,button,entry,merge,finish,slowest,last,rail,air,burn,hits,uses,off,reset"
        )
    }
    for toy in 0..6 {
        for (line, x) in [-2.4, -0.36, 1.56, 2.52, 4.87].into_iter().enumerate() {
            for (press, at) in [f32::INFINITY, a - 20., a + 21., b - 21., b - 7.]
                .into_iter()
                .enumerate()
            {
                if trace && (press != trace_burn || toy != trace_car) {
                    continue;
                }
                let mut g = r;
                let k = Kit::new(toy);
                g.kit[0] = k;
                let mut p = Driver {
                    d: w.length + a - 54.,
                    speed: 24.,
                    x: -0.36,
                    clean: 2.,
                    fuel: 1.,
                    ..Default::default()
                };
                p.repose(w, k);
                g.players[0] = p;
                let mut pad = Input::default();
                let (mut entry, mut merge, mut exit, mut rail, mut burn, mut off, mut air) =
                    (0., 0., 0., 0., 0., 0., 0.);
                let mut low = 100_f32;
                let mut used = false;
                for n in 0..1440 {
                    let s = p.d - w.length;
                    let lane = if p.shortcut {
                        3.71
                    } else if s >= a && line >= 3 {
                        1.6
                    } else {
                        x
                    };
                    if n % 12 == 0 {
                        pad = Input {
                            gas: 1.,
                            x: (drivers::aim_stick(&p, k, w, lane, 1.) * 7.).round() / 7.,
                            a: s >= at && s - at < 49.,
                            ..Default::default()
                        };
                    }
                    g.tick([pad, Input::default()]);
                    p = g.players[0];
                    if trace && n % 12 == 0 {
                        println!(
                            "{toy},{line},{:.2},{:.2},{:.2},{:.2},{:.2},{},{},{:.2},{:.2},{},{:.2},{:.2}",
                            g.elapsed,
                            s,
                            p.x,
                            p.dx,
                            p.speed,
                            p.shortcut as i32,
                            p.contact.count,
                            p.contact.grind,
                            p.yaw,
                            p.burn as i32,
                            pad.x,
                            p.rise(w)
                        )
                    }
                    if entry == 0. && p.d >= w.length + a {
                        entry = g.elapsed;
                    }
                    if merge == 0. && p.d >= w.length + b {
                        merge = g.elapsed;
                        exit = p.speed
                    }
                    if p.shortcut {
                        used = true;
                    }
                    if p.rubbing {
                        rail += STEP
                    }
                    if p.burn {
                        burn += STEP
                    }
                    if p.x.abs() >= 7.88 {
                        off += STEP
                    }
                    if p.rise(w) > 0.21 {
                        air += STEP
                    }
                    if p.finish.is_some() {
                        break;
                    }
                    low = low.min(p.speed);
                }
                if !trace {
                    println!(
                        "{toy},{line},{press},{entry:.3},{merge:.3},{:.3},{low:.2},{exit:.2},{rail:.3},{air:.3},{burn:.3},{},{},{off:.3},{}",
                        p.finish.unwrap_or(0.),
                        p.contact.count,
                        used as i32,
                        p.contact.resets
                    );
                }
            }
        }
    }
}
