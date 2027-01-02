//! Write a reproducible 12 Hz controller performance through all five
//! rounds. Play it back on the signed binary with house_cup.py.
#![allow(dead_code)]
mod pad_take;
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::fs;
use std::path::PathBuf;
fn main() {
    let out = PathBuf::from(std::env::args_os().nth(1).expect("output folder"));
    fs::create_dir_all(&out).unwrap();
    let mut r = Race::default();
    let mut steps = String::new();
    let mut prev = [String::new(), String::new()];
    let mut starts = [0; 5];
    let mut finishes = [0; 5];
    let mut f = 0;
    while f < 5 * 80 * 12 {
        let course = r.course;
        let mut keys = [Input::default(); 2];
        match r.stage {
            Phase::Box => {
                keys[0].a = f == 3;
                keys[1].a = f == 1 || f == 5;
            }
            Phase::Map => {
                if f == 9 {
                    keys[0].x = -1.;
                }
                if f == 14 {
                    keys[0].a = true;
                }
            }
            Phase::Grid => {
                if starts[course] == 0 {
                    starts[course] = f;
                }
                if r.countdown < 0.7 {
                    for a in &mut keys {
                        a.gas = 1.;
                    }
                }
            }
            Phase::Run => {
                for (i, a) in keys.iter_mut().enumerate() {
                    let p = &r.players[i];
                    if p.finish.is_some() {
                        continue;
                    }
                    let w = r.track();
                    let s = w.wrap(p.d);
                    let dir = if i == 0 { -1. } else { 1. };
                    let mut lane = dir * 1.95;
                    if (w.fork - 31.0..w.merge).contains(&s) {
                        lane = dir * 3.68;
                    }
                    if r.paw_warning(*p) {
                        lane = 1.6;
                    }
                    if let Some(item) = r.obstacle_ahead(*p) {
                        lane = item.clean_x();
                    }
                    let x = if w.id < 3 {
                        drivers::aim_stick(p, r.kit[i], w, lane, 1.)
                    } else {
                        ((lane - p.x - 0.09 * p.dx) * 0.27
                            + w.bend(p.d) * 0.0043 * p.speed * p.speed)
                            .clamp(-1., 1.)
                    };
                    a.x = (x * 10.).round() * 0.1;
                    a.gas = 1.;
                    if w.id == 3 {
                        a.y = r.obstacle_ahead(*p).map_or(0., |gate| gate.y / 3.97);
                    }
                }
            }
            Phase::Results => {
                if finishes[course] == 0 {
                    finishes[course] = f;
                    assert!(r.players[..2].iter().all(|p| p.finish.is_some()));
                    println!(
                        "Room {} at {:.1}s  {:.2?}",
                        course + 1,
                        f as f32 / 12.,
                        r.players[..4].iter().map(|p| p.finish).collect::<Vec<_>>()
                    );
                }
                if f - finishes[course] > 52 {
                    if course == 4 {
                        break;
                    }
                    keys[(course + 1) % 2].a = true;
                }
            }
            _ => unreachable!(),
        }
        pad_take::append(&r, &mut keys, &mut prev, &mut steps, f);
        for _ in 0..10 {
            r.tick(keys);
        }
        f += 1;
    }
    assert!(r.cup_final() && r.stage == Phase::Results && finishes.iter().all(|&x| x > 0));
    fs::write(out.join("pads.json"), format!("{{\"steps\":[{steps}]}}\n")).unwrap();
    fs::write(
        out.join("checkpoints.json"),
        format!("{{\"frames\":{f},\"starts\":{starts:?},\"finishes\":{finishes:?}}}\n"),
    )
    .unwrap();
}
