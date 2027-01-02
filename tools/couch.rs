//! Matched pairs race through the first room and press A on the results.
//! A pad script is a repeatable probe of the rules, never a fun score.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn drive(r: &Race, seat: usize, manner: usize, swap: bool) -> Input {
    let p = r.players[seat];
    let mut a = Input::default();
    if p.finish.is_some() {
        return a;
    }
    match r.stage {
        Phase::Grid => {
            if !swap && manner > 0 && r.countdown < 1.32 && seat == 0 {
                a.gas = 0.7;
            }
        }
        Phase::Run => {
            // Sample both pedals and the stick only every 150 ms. Use
            // coarse steps so this is not a continuous centreline servo.
            let t = r.elapsed;
            let w = r.track();
            let s = w.wrap(p.d);
            // In mirror runs swap racing lines while keeping grid, pace and motors fixed.
            let side = if swap && manner % 2 == 1 {
                1 - seat
            } else {
                seat
            };
            let mut lane = if side == 0 { -1.97 } else { 1.97 };
            if (w.fork - 26.0..w.merge).contains(&s) {
                lane = if side == 0 { -3.62 } else { 3.65 };
            }
            if manner == 4 {
                if r.paw_warning(p) {
                    lane = 1.61;
                } else if (w.bridge - 19.0..w.bridge + 38.).contains(&s) {
                    lane = if r.crossing(p) || p.shortcut {
                        3.71
                    } else {
                        -2.82
                    };
                } else if let Some(item) = r.obstacle_ahead(p) {
                    lane = item.clean_x();
                }
            }
            // The folding ruler is on the right, with a solid edge.
            // Both drivers have to stay on the plank until the exit.
            if p.shortcut {
                lane = if seat == 0 { 2.43 } else { 5.05 };
            }
            let steer = drivers::aim_stick(&p, r.kit[seat], w, lane, 1.);
            a.x = (steer * 6.).round() / 6.;
            a.gas = if (manner == 0 || swap && manner == 1) && steer.abs() > 0.63 {
                0.64
            } else {
                1.
            };
            let hold = p.burn && p.boost_age < 1.34 && p.dx.abs() < 6.3;
            let press =
                p.can_boost() && p.fuel >= 0.69 && p.grounded() && w.bend(p.d + 16.).abs() < 0.033;
            if swap {
                a.a = manner >= 2 && (press || hold) && t > 1.12;
            } else if manner == 1 {
                a.a = (t - [0.40, 1.26][seat]).abs() < 0.108;
            } else if manner == 2 || manner == 3 && seat == 0 || manner == 4 {
                a.a = (press || hold) && t > 0.65 + 0.38 * seat as f32;
            }
        }
        _ => {}
    }
    a
}

fn race_one(heat: usize, mode: usize, pace: Pace, swap: bool) -> String {
    let mut r = Race {
        pace,
        heat: heat as u32,
        ..Race::two_players()
    };
    let first = 2 * (heat % 3);
    for seat in 0..2 {
        r.kit[seat] = Kit::new(if swap {
            heat % 6
        } else {
            first + (seat + (heat / 3)) % 2
        });
    }
    let idle = [Input::default(); 2];
    let ok = Input {
        a: true,
        ..Default::default()
    };
    r.tick([ok; 2]);
    r.tick(idle);
    assert_eq!(r.stage, Phase::Map);
    r.tick([ok, idle[0]]);
    assert_eq!(r.stage, Phase::Grid);
    let mut near = 0.;
    let mut changes = 0;
    let mut lead = 0i32;
    let mut maxgap = 0f32;
    let mut sample = 0.;
    let mut lap = 0.;
    let mut pad = idle;
    for f in 0..120 * 170 {
        // React at a human scale rather than tracking the line at 120 Hz.
        if f % 18 == 0 {
            pad = std::array::from_fn(|i| drive(&r, i, mode, swap));
        }
        r.tick(pad);
        if r.stage == Phase::Results {
            break;
        }
        let (p, q) = (r.players[0], r.players[1]);
        if p.finish.is_some() || q.finish.is_some() || r.elapsed < 2.0 {
            continue;
        }
        let delta = p.d - q.d;
        maxgap = maxgap.max(delta.abs());
        if delta.abs() < 20. {
            near += STEP;
        }
        sample += STEP;
        if delta.abs() > 2.56 {
            let ahead = delta.signum() as i32;
            if lead != 0 && lead != ahead {
                changes += 1;
            }
            lead = ahead;
        }
        if p.d > r.track().length && lap == 0. {
            lap = delta;
        }
    }
    assert_eq!(r.stage, Phase::Results, "{} {heat} {mode}", pace.label());
    let win = r.duel_winner();
    let (a, b) = (r.players[0], r.players[1]);
    let cars = r.players[..r.active()]
        .iter()
        .filter(|p| p.finish.is_some())
        .count();
    let line = format!(
        "{},{heat},{mode},{},{},{:.3},{:.3},{},{},{:.1},{changes},{:.1},{lap:.1},{},{},{},{},{},{},{cars}",
        pace.label(),
        r.kit[0].name(),
        r.kit[1].name(),
        a.finish.unwrap_or(0.),
        b.finish.unwrap_or(0.),
        a.place,
        b.place,
        100. * near / sample,
        maxgap,
        a.bursts,
        b.bursts,
        a.hits,
        b.hits,
        a.contact.resets,
        b.contact.resets
    );
    for _ in 0..72 {
        r.tick(idle);
    }
    let score = r.wins;
    if let Some(i) = win {
        assert_eq!(score[i], 1);
    }
    let old = r.heat;
    r.tick([idle[0], ok]);
    assert_eq!(r.stage, Phase::Grid);
    assert_eq!(r.wins, score);
    assert_ne!(r.heat, old);
    line
}
fn main() {
    let n = std::env::args()
        .nth(1)
        .map(|s| s.parse().unwrap())
        .unwrap_or(6);
    let swap = std::env::args().any(|a| a == "swap");
    let all = std::env::args().any(|a| a == "all");
    let list = if all {
        vec![Pace::Easy, Pace::Club, Pace::Quick]
    } else {
        vec![Pace::Club]
    };
    println!(
        "pace,heat,run,left,right,t1,t2,p1,p2,near,passes,max_gap,lap_gap,boost1,boost2,hits1,hits2,reset1,reset2,finishers"
    );
    for pace in list {
        let runs: Vec<_> = (0..if swap { 4 } else { 5 })
            .map(|mode| {
                std::thread::spawn(move || {
                    (0..n)
                        .map(|heat| race_one(heat, mode, pace, swap))
                        .collect::<Vec<_>>()
                })
            })
            .collect();
        for worker in runs {
            for line in worker.join().unwrap() {
                println!("{line}");
            }
        }
    }
}
