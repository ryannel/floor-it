//! Two humans from the standing start. The chaser releases the brake
//! only when the leader is a measured distance up the road. They steer
//! with the same feedback controller and buy boost from their own tanks.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;

use race::*;
use std::fmt::Write;

fn go(base: &Race, a: usize, b: usize, gap: f32, plan: u32, watch: bool) {
    let mut r = *base;
    r.kit[0] = Kit::new(a);
    r.kit[1] = Kit::new(b);
    r.start(true);
    let z = Input::default();
    while r.stage != Phase::Run {
        r.tick([z; 2]);
    }
    let mut pair = [Brain::start(1, 0, r.kit[0]), Brain::start(1, 1, r.kit[1])];
    let mut early = 0;
    for _ in 0..800 {
        if r.players[0].d - r.players[1].d > gap {
            break;
        }
        r.tick([
            Input {
                gas: 1.,
                a: false,
                b: false,
                ..pair[0].drive(&r, 0).0
            },
            Input { brake: 1., ..z },
        ]);
        early += 1;
    }
    let mut closest = 1e6_f32;
    let mut maxgap = 0_f32;
    let mut marked = None;
    let mut lost = 0.;
    let mut approach = 0.;
    let mut gained = 0.;
    let mut road = String::new();
    for frame in 0..1200 {
        let keys = std::array::from_fn(|i| {
            let p = r.players[i];
            let auto = pair[i].drive(&r, i).0;
            let burst = match plan {
                1 => i == 1,
                2 => i == 1 && frame > 121,
                3 => auto.a,
                4 => i == 1 && frame > 134 && (p.d < 61. || p.d > 145.),
                _ => false,
            };
            Input {
                gas: 1.,
                a: burst,
                b: false,
                ..auto
            }
        });
        r.tick(keys);
        let x = r.players[0];
        let y = r.players[1];
        let ahead = x.d - y.d;
        closest = closest.min(ahead);
        maxgap = maxgap.max(ahead);
        if ahead < 6. && marked.is_none() {
            marked = Some(frame as f32 * STEP);
        }
        if y.burn {
            gained += STEP;
        }
        if y.x.abs() > 7.82 {
            lost += STEP;
        }
        if y.tow > 0.1 {
            approach += STEP;
        }
        if watch && frame % 60 == 0 {
            writeln!(road,"{:.1} d {:.1}x{:.1} / {:.1}x{:.1} gap{:.1} v{:.1}/{:.1} T{:2.0}% G{} F{:.2}{} touch{} toll:{:.2}",frame as f32*STEP,x.d,x.x,y.d,y.x,ahead,x.speed,y.speed,y.tow*100.,y.power.shaft.gear+1,y.fuel,if y.burn{"*"}else{" "},y.contact.count,y.tyres.drag).unwrap();
        }
    }
    if watch {
        eprint!("{road}");
    }
    let x = r.players[0];
    let y = r.players[1];
    let in_sight = marked.unwrap_or(-1.);
    println!(
        "{a},{b},{gap},{plan},{:.3},{closest:.2},{:.2},{maxgap:.2},{:.3},{lost:.3},{approach:.3},{gained:.3},{},{},{:.1},{:.1}",
        early as f32 * STEP,
        x.d - y.d,
        in_sight,
        x.contact.count,
        y.contact.count,
        x.d,
        y.d
    );
}
fn main() {
    let base = Race {
        course: 0,
        extras: false,
        ..Race::two_players()
    };
    println!(
        "leader,chaser,gap,plan,delay,closest,end,worst,reachable,outside,tow,boost,contacts,contacts2,d0,d1"
    );
    let full = std::env::args().nth(1).as_deref() == Some("all");
    let watch = std::env::args().nth(1).as_deref() == Some("watch");
    for i in 0..6 {
        for j in 0..6 {
            if !full && j != (i + 1) % 6 {
                continue;
            }
            for lead in [26., 8., 50., 85.] {
                if !full && lead != 26. {
                    continue;
                }
                for plan in 0..5 {
                    go(&base, i, j, lead, plan, watch && i == 0 && plan == 1);
                }
            }
        }
    }
}
