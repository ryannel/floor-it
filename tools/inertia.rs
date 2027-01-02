//! Compare the actual travel and heading in room coordinates against what
//! wheel physics and the speedometer report on an entire lap. This exposes
//! hidden lane guidance, teleporting cuts and uncommanded cornering.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::io::{BufWriter, Write};
fn main() {
    let mut out = BufWriter::new(std::io::stdout());
    writeln!(out,"t,seat,d,x,angle,yaw,v,actual,delta,artificial,split,rail,contact,impact,air,power,front,brake,stick,gas,boost,rpm,gear").unwrap();
    let mut r = Race {
        extras: false,
        ..Race::two_players()
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    let w = r.track();
    let mut input = [Input::default(); 2];
    for f in 0..120 * 75 {
        let old = r.players;
        if f % 4 == 0 {
            input = std::array::from_fn(|i| {
                let p = &old[i];
                let s = w.wrap(p.d);
                let two = (w.fork - 25.0..w.merge).contains(&s)
                    || (track::MOON[0] - 19.0..track::MOON[1]).contains(&s);
                let lane = if two {
                    3.75
                } else if i == 1 && s >= w.bridge - 15. {
                    3.85
                } else {
                    1.96
                } * if i == 0 { -1. } else { 1. };
                let steer = drivers::aim_stick(p, r.kit[i], w, lane, 1.);
                Input {
                    gas: 1.,
                    x: steer,
                    ..Default::default()
                }
            })
        }
        r.tick(input);
        for i in 0..2 {
            let before = &old[i];
            let p = &r.players[i];
            if p.d > w.length {
                continue;
            }
            let a = before.frame(w);
            let b = p.frame(w);
            let speed = (before.speed + p.speed) * 0.5;
            let change = (b.yaw() + p.yaw) - (a.yaw() + before.yaw);
            let yaw = change.sin().atan2(change.cos()) / STEP;
            let actual = b.at.distance(a.at) / STEP;
            let physics = (p.tyres.yaw_rate + before.tyres.yaw_rate) * 0.5;
            writeln!(out,"{:.4},{i},{:.3},{:.3},{:.3},{yaw:.3},{speed:.3},{actual:.3},{:.3},{:.4},{},{},{},{},{},{:.3},{:.3},{},{:.3},{},{},{:.0},{}",
        r.elapsed,p.d,p.x,-p.yaw,(actual-speed).abs(),yaw-physics,p.route,p.contact.grind>0. || p.rubbing,p.contact.count,p.hits!=before.hits || p.stun>0.,p.air>0.,
        p.tyres.forward_force,p.springs.pitch,input[i].brake,input[i].x,input[i].gas,p.burn,p.power.shaft.rpm,p.power.shaft.gear).unwrap();
        }
        if r.players[..2].iter().all(|p| p.d > w.length) {
            break;
        }
    }
}
