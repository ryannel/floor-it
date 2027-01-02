//! A short repeatable camera and feedback check. Two ordinary controller
//! performances, one wide of the line, using exactly the shipped input path.
#![allow(dead_code)]
mod pad_take;
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::fmt::Write;
use std::fs;

fn main() {
    let out = std::env::args_os()
        .nth(1)
        .map(std::path::PathBuf::from)
        .unwrap();
    let edge = std::env::args()
        .nth(2)
        .and_then(|x| x.parse::<f32>().ok())
        .unwrap_or(6.6);
    fs::create_dir_all(&out).unwrap();
    let mut r = Race::default();
    let mut prev = [String::new(), String::new()];
    let mut steps = String::new();
    let mut record =
        String::from("frame,seat,time,d,x,v,burn,grind,side,launches,cards,walls,slide\n");
    let frames = 288;
    for f in 0..frames {
        let mut pads = std::array::from_fn(|i| {
            let p = &r.players[i];
            let k = r.kit[i];
            let w = r.track();
            let mut a = Input::default();
            match r.stage {
                Phase::Box => {
                    a.a = if i == 0 {
                        (9..12).contains(&f)
                    } else {
                        (2..4).contains(&f) || (16..19).contains(&f)
                    }
                }
                Phase::Map => a.a = i == 0 && (28..31).contains(&f),
                Phase::Grid => {
                    a.gas = if r.countdown < 0.76 + 0.35 * i as f32 {
                        1.
                    } else {
                        0.
                    }
                }
                Phase::Run => {
                    let lane = if i == 0 {
                        -1.44
                    } else if p.d < 18. {
                        edge
                    } else if p.d < 39. {
                        10.5
                    } else {
                        1.82
                    };
                    a.gas = 1.;
                    a.x = drivers::aim_stick(p, k, w, lane, 0.9);
                    a.a = (if i == 0 { 1.31..2.42 } else { 0.08..0.92 }).contains(&r.elapsed);
                }
                _ => {}
            }
            a
        });
        pad_take::append(&r, &mut pads, &mut prev, &mut steps, f);
        let last = r;
        for _ in 0..4 {
            r.tick(pads);
        }
        if r.stage == Phase::Run {
            for i in 0..2 {
                let p = r.players[i];
                let b = last.players[i];
                writeln!(
                    record,
                    "{f},{i},{:.2},{:.2},{:.2},{:.2},{},{:.2},{},{},{},{},{:.2}",
                    r.elapsed,
                    p.d,
                    p.x,
                    p.speed,
                    p.burn,
                    p.contact.flare,
                    p.contact.wall_side,
                    p.launches,
                    p.cards,
                    p.contact.count,
                    p.slip_angle()
                )
                .unwrap();
                if p.contact.strikes > b.contact.strikes
                    || p.launches > b.launches
                    || p.cards > b.cards
                    || p.contact.count > b.contact.count
                {
                    println!(
                        "{f} P{} d{:.1} x{:.2} v{:.1} grinds {} jumps {} folds {} hits {}",
                        i + 1,
                        p.d,
                        p.x,
                        p.speed,
                        p.contact.strikes,
                        p.launches,
                        p.cards,
                        p.contact.count
                    );
                }
            }
        }
    }
    fs::write(out.join("pads.json"), format!("{{\"steps\":[{steps}]}}\n")).unwrap();
    fs::write(
        out.join("plan.json"),
        format!("{{\"rate\":30,\"frames\":{frames}}}\n"),
    )
    .unwrap();
    fs::write(out.join("data.csv"), record).unwrap();
}
