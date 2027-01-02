//! A racing line is a bargain. A little kerb can be worth the bumps,
//! a long excursion through a rug should cost time against a clean exit.
//! Compare the same toy, entry, throttle and stick observation interval.
//! Only steering changes. No warp, boosting, CPU pace or recorded ghost.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn corner(r0: &Race, toy: usize, case: &str, stations: [f32; 4], depth: f32, look: f32) {
    let mut r = *r0;
    let [start, enter, leave, end] = stations;
    let w = r.track();
    let k = Kit::new(toy);
    r.kit[0] = k;
    let mut p = Driver {
        d: start,
        speed: 22.,
        fuel: 1.,
        clean: 2.,
        ..Default::default()
    };
    p.repose(w, k);
    r.players[0] = p;
    r.players[1].d = -15.;
    r.players[1].finish = Some(0.);
    let mut length = 0.;
    let mut peak = 0_f32;
    let mut high = 0_f32;
    let mut out = 0.;
    let mut carpet = 0.;
    let mut low = 100_f32;
    let mut stop = 0.;
    let mut x = 0_f32;
    let mut last = 0_f32;
    let mut total = 0.;
    let mut drift = 0_f32;
    let mut old = p;
    let mut moved = 0_f32;
    let mut off = 0_f32;
    let diagnostics = std::env::var_os("SHOW_CUT").is_some();
    let mut width = 0.;
    let mut exit = 0.;
    let step = 6;
    let trial = |v: f32| {
        let a = v.clamp(0., 1.);
        a * a * (3. - 2. * a)
    };
    for frame in 0..1800 {
        let sight = p.frame(w);
        if frame % step == 0 {
            let span = (p.speed * look).clamp(7.5, 23.);
            let s = p.d + span;
            let f = trial((s - start) / (enter - start)) * trial((end - s) / (end - leave));
            let select = depth * f;
            let goal = (w.route(s, select, false).at - sight.at)
                .with_y(0.)
                .normalize_or_zero();
            let dir = sight.forward * p.yaw.cos() - sight.right * p.yaw.sin();
            let e = goal.cross(dir).y.atan2(goal.dot(dir));
            let turn = e + ((e - last) * 0.141 / (STEP * step as f32)).clamp(-0.24, 0.24);
            last = e;
            x = (turn * 2.83).clamp(-1., 1.);
        }
        let mut input = [Input::default(); 2];
        input[0].x = x;
        input[0].gas = 1.;
        r.tick(input);
        old = p;
        p = r.players[0];
        let after = p.frame(w);
        let ds = after.at.distance(sight.at);
        if diagnostics && ds > 0.6 && ds - (old.speed * STEP) > 0.21 {
            eprintln!(
                "{case} toy {toy} {depth} t{total:.2} {ds:.3}m d{:.2}->{:.2}, x{:.2}->{:.2} free {}>{} hit {}>{} {}/{} pos {:?}->{:?}",
                old.d,
                p.d,
                old.x,
                p.x,
                old.floor.is_some(),
                p.floor.is_some(),
                old.contact.count,
                p.contact.count,
                p.contact.tag,
                p.route,
                sight.at,
                after.at
            );
        }
        length += ds;
        total += STEP;
        if p.x.abs() > 7.82 {
            out += STEP;
            off += ds;
            peak = peak.max(p.x.abs());
        }
        if p.d > enter && p.d < leave {
            width += p.x * ds;
            moved += ds;
        }
        if p.d >= end {
            total -= (p.d - end) / (p.d - old.d).max(0.001) * STEP;
            exit = p.speed;
            break;
        }
        high = high.max(p.height);
        low = low.min(p.speed);
        drift = drift.max((ds - (p.speed + old.speed) * 0.5 * STEP).abs());
        if p.speed < 3. {
            stop += STEP;
        }
        if p.tyres.drag > 0.67 {
            carpet += STEP;
        }
    }
    let complete = if p.d >= end { 1 } else { 0 };
    let touches = p.contact.count;
    let resets = p.contact.resets;
    let mean = width / moved.max(0.001);
    let delta = p.d - old.d;
    println!(
        "{case},{toy},{depth:.2},{look:.2},{complete},{total:.4},{length:.2},{mean:.3},{peak:.3},{out:.2},{off:.2},{carpet:.3},{drift:.4},{low:.2},{exit:.2},{high:.3},{touches},{resets},{stop:.2},{delta:.3}"
    );
}
fn main() {
    let mut base = Race {
        extras: false,
        ..Race::two_players()
    };
    base.start(true);
    while base.stage != Phase::Run {
        base.tick([Input::default(); 2]);
    }
    println!(
        "bend,toy,aim,look,finished,seconds,length,mean,peak,out,off,carpet,stepdiff,minimum,exit,height,hits,resets,crawl,delta"
    );
    let full = std::env::args().nth(1).as_deref() == Some("all");
    for (name, side, stations) in [
        ("clock", 1., [67., 93., 157., 191.]),
        ("screen", 1., [335., 366., 457., 506.]),
        ("train", -1., [602., 616., 641., 667.]),
        ("cassette", 1., [735., 762., 847., 880.]),
        ("home", 1., [990., 1012., 1043., 1075.]),
    ] {
        for toy in 0..6 {
            for look in [0.36, 0.48, 0.65] {
                if !full && (look != 0.48 || (toy != 0 && toy != 3)) {
                    continue;
                }
                for aim in [
                    -2., 0., 2., 4., 5.5, 6.6, 7.4, 8., 9., 10.5, 12., 14., 17., 20.,
                ] {
                    corner(&base, toy, name, stations, aim * side, look);
                }
            }
        }
    }
}
