//! Reproducible bedroom sessions. This driver sits upstream of Race::tick.
//! Inputs are allowed to read public course hints but never write race state.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::fmt::Write as _;
use track::{MOON, RAIL, REWIND, SNOOZE, TV};
const STYLE: [&str; 6] = ["watch", "tap", "read", "mixed", "delay", "mirror"];
const MODES: [Pace; 3] = [Pace::Easy, Pace::Club, Pace::Quick];
fn press(r: &Race, i: usize, style: usize) -> Input {
    if r.stage != Phase::Run {
        return Input::default();
    }
    let p = &r.players[i];
    let w = r.track();
    let s = w.wrap(p.d);
    let elapsed = r.elapsed;
    let mut a = Input::default();
    let player = (r.heat as usize - 1) % 2;
    let active = match style {
        0 => return a,
        1 => false,
        2 => true,
        3 | 4 => player != i,
        _ => true,
    };
    if style == 4 && !active && elapsed < 2.35 {
        return Input { brake: 1., ..a };
    }
    a.a = (elapsed + 0.37 * i as f32 + 1.57 * (r.heat % 3) as f32) % 6.73 < 0.187;
    if active {
        let mut x = (w.bend(s + 9.) * 91.).clamp(-3.78, 3.78);
        if (SNOOZE[0] - 37.0..SNOOZE[0] + 1.0).contains(&s) && r.ringing() {
            x = SNOOZE[1]
        }
        if (TV - 39.0..TV).contains(&s) {
            x = if (r.heat + i as u32) % 3 == 0 {
                -3.4
            } else {
                3.4
            }
        }
        if (REWIND - 37.0..REWIND + 1.).contains(&s) {
            x = saturday::key((p.d / w.length).floor() as i32)
        }
        if (w.fork - 24.0..w.merge).contains(&s) {
            x = if (r.heat + i as u32 + (p.d / w.length).floor().max(0.) as u32) % 2 == 1 {
                -3.63
            } else {
                3.66
            };
        }
        if r.paw_warning(*p) {
            x = 1.48
        }
        if (MOON[0] - 26.0..MOON[0]).contains(&s) {
            x = if p.fuel > 0.63 { 3.85 } else { -4.1 }
        }
        if w.moon(s) {
            x = if p.route < 0 {
                if s < MOON[0] + 22. { -4.91 } else { -2.49 }
            } else {
                3.73
            }
        }
        if (RAIL - 48.0..RAIL).contains(&s) {
            x = if r.station_warning(p) { -3.13 } else { 3.04 }
        }
        if (w.bridge - 14.0..w.bridge + 49.).contains(&s) {
            x = if p.place != 1 || r.crossing(*p) || p.shortcut {
                3.73
            } else {
                -3.13
            };
        }
        a.x = ((x - p.x - 0.088 * p.dx) * 0.292).clamp(-1., 1.);
        a.a = p.charged()
            && elapsed > 0.93
            && (w.bend(p.d + 10.).abs() < 0.033 || p.tow > 0.29 || r.distance() - p.d < 62.);
        a.b = elapsed > 4.5
            && p.trick_cd <= 0.
            && match r.kit[i].trick {
                0 => p.place != 1 && !p.burn && !a.a && (elapsed * 2.).fract() < 0.19,
                1 => p.place < r.active() && p.route == 0,
                _ => p.place > 1 || p.route == 1,
            };
    }
    a
}
#[derive(Copy, Clone, Default)]
struct Record {
    ticks: u32,
    close: u32,
    near: u32,
    group: u32,
    clear: u32,
    away: u32,
    back: u32,
    crowded: u32,
    blocked: u32,
    wheels: u32,
    swaps: u32,
    passes: u32,
    passed: u32,
    tap: u32,
    first: f32,
    cuts: u32,
    high: u32,
    low: u32,
    paw: u32,
    dirty: u32,
    pumps: u32,
    burns: u32,
    left: u32,
    braked: u32,
    cruise: u32,
    drift: u32,
    jams: u32,
    marks: u32,
    overlaps: u32,
    burst_area: f32,
    risk: f32,
}
fn run(task: usize, count: usize, trace: bool, calibrate: bool) -> String {
    let scenario = if calibrate {
        STYLE.len() + 2
    } else {
        task / count
    };
    let level = scenario / STYLE.len();
    let style = scenario % STYLE.len();
    let n = task % count;
    let car = (n / 2) % 6;
    let opp = (car + 1 + (n / 12) % 5) % 6;
    let mut r = Race {
        pace: MODES[level],
        heat: n as u32,
        field: std::env::var("FLOOR_FIELD")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(STANDARD),
        ..Race::default()
    };
    r.kit[n % 2] = Kit::new(car);
    r.kit[1 - n % 2] = Kit::new(if style == 5 { car } else { opp });
    if calibrate {
        // Cross-over design. Swap ONLY the accessory or the car. Equal
        // samples per seat, heat, toy and opponent, grid seed unchanged.
        let code = task / count;
        let mut a = Kit::new((code / 12) % 6);
        let mut b = a;
        match code % 12 {
            pair @ 0..=5 => {
                let route = pair % 3;
                let other = (route + 1) % 3;
                if pair < 3 {
                    a.trick = route;
                    b.trick = other;
                } else {
                    a.gear = route;
                    b.gear = other;
                }
            }
            6 => {
                b.firm = true;
            }
            _ => {
                b = Kit::new((a.toy + code % 12 - 6) % 6);
            }
        }
        let swap = code / 72;
        r.kit[swap] = a;
        r.kit[1 - swap] = b;
    }
    r.start(true);
    let mut record = [Record::default(); SLOTS];
    let mut ahead = [[0_i32; SLOTS]; SLOTS];

    let mut output = String::new();
    let mut jam = [0; SLOTS];
    let mut prev_leader = 0;
    for step in 0..(120 * 175) {
        let input = [press(&r, 0, style), press(&r, 1, style)];
        let prev = r.players;
        r.tick(input);
        if r.stage == Phase::Results {
            break;
        }
        if r.stage != Phase::Run {
            continue;
        }
        let lead = r.sorted()[0];
        let now = r.elapsed;
        for i in 0..r.active() {
            let p = &r.players[i];
            let old = &prev[i];
            if old.finish.is_some() {
                continue;
            }
            let m = &mut record[i];
            m.ticks += 1;
            if p.burn {
                m.burns += 1;
            }
            if p.bursts > old.bursts {
                m.burst_area += p.d;
                if m.first == 0. {
                    m.first = now
                }
            }
            if p.trick_cd > old.trick_cd {
                m.pumps += 1
            }
            if p.shortcut && !old.shortcut {
                m.cuts += 1
            }
            if !p.shortcut && p.route != 0 && old.route == 0 && !r.track().moon(r.track().wrap(p.d))
            {
                if p.route < 0 { m.high += 1 } else { m.low += 1 }
            }
            if p.hits > old.hits {
                match p.struck {
                    Impact::Paw => m.paw += 1,
                    Impact::Mustard | Impact::Marbles => m.dirty += 1,
                    _ => (),
                }
            }
            if p.wall > old.wall {
                m.marks += 1;
            }
            let key = if i < 2 { input[i] } else { r.brains[i].pad };
            if key.brake > 0.03 {
                m.braked += 1
            }
            if p.skid > 0. {
                m.drift += 1
            }
            if p.d > 0. && p.draft > 0.34 {
                m.cruise += 1
            }
            if trace && (step % 12 == 0 || p.finish.is_some()) {
                writeln!(output,"{now:0.3},{i},{:0.3},{:0.2},{:0.2},{},{:0.2},{},{},{},{},{},{:0.2},{:?},{:0.2},{:0.2},{},{},{},{},{},{:0.2},{:0.2},{:0.2},{:0.2},{},{},{},{},{},{},{},{},{},{},{},{},{},{:0.2},{:0.2},{:0.2}",p.d,p.x,p.speed,p.place,p.fuel,p.burn as u8,p.hits,p.route,p.shortcut as u8,p.pads,r.brains[i].aim,r.brains[i].goal,key.gas,key.brake,key.a as u8,key.b as u8,p.bursts,p.launches,p.trick_cd,p.tow,p.draft,p.height,p.tyres.scrub,p.toast,if p.say>0.{1}else{0},r.kit[i].toy,r.kit[i].guest as u8,r.ringing() as u8,r.morning.asleep() as u8,p.trip.snoozed as u8,p.trip.rewinds,p.trip.jumps,p.trip.knocks,p.drift.caught,p.trip.express,p.springs.contacts,p.boost_age,key.x,p.dx).unwrap();
            }
            if now < 2.25 {
                continue;
            }
            if p.place == 1 {
                m.left += 1;
                if lead != prev_leader {
                    m.swaps += 1;
                }
            }
            let mut crowd = 0;
            let mut overlap = false;
            for (j, q) in r.players[..r.active()].iter().enumerate() {
                if j == i {
                    continue;
                }
                let delta = p.d - q.d;
                let side = (p.x - q.x).abs();
                let apart = p.shortcut != q.shortcut || p.route * q.route < 0;
                let shadow = !apart && (p.height - q.height).abs() < 1.14;
                if i < 2 && j < 2 && delta.abs() < 15. && !apart {
                    m.close += 1
                }
                if delta.abs() < 14. && shadow {
                    crowd += 1
                }
                if shadow && delta.abs() < 2.34 && side < 1.375 {
                    overlap = true
                }
                if shadow && (2.12..4.24).contains(&-delta) && side < 1.5 && !p.burn {
                    m.blocked += 1;
                }
                if delta.abs() > 3.3 {
                    let sign = delta.signum() as i32;
                    if ahead[i][j] == -sign {
                        if sign == 1 {
                            m.passes += 1
                        } else {
                            m.passed += 1
                        }
                        if i < 2 && j < 2 {
                            m.tap += 1
                        }
                    }
                    ahead[i][j] = sign;
                }
            }
            jam[i] = if overlap { jam[i] + 1 } else { 0 };
            m.jams = m.jams.max(jam[i]);
            m.overlaps += overlap as u32;
            m.away += 1;
            m.near += (crowd > 0) as u32;
            m.crowded += (crowd >= 5) as u32;
            if p.tow > 0.6 {
                m.back += 1
            }
        }
        prev_leader = lead;
    }

    assert_eq!(r.stage, Phase::Results);
    if trace {
        return output;
    }
    let first = r.players[r.sorted()[0]].finish.unwrap();
    for i in 0..r.active() {
        let p = &r.players[i];
        let t = r.kit[i];
        let m = &record[i];
        let frac = |n: u32| n as f32 / m.away.max(1) as f32;
        let ratio = |n: u32| n as f32 / m.ticks.max(1) as f32;
        let effort = if i >= 2 {
            "rival"
        } else {
            match style {
                3 | 4 if n % 2 == i => STYLE[style],
                3 | 4 | 5 => "read",
                _ => STYLE[style],
            }
        };
        write!(
            output,
            "{},{},{},{},{effort},{},{},{:0.4},{:0.4},{:0.4},{:0.4}",
            r.pace.label(),
            STYLE[style],
            n + 1,
            i,
            t.name(),
            p.place,
            p.finish.unwrap_or(999.),
            first,
            p.last_lap,
            m.first
        )
        .unwrap();
        for v in [
            p.bursts,
            m.pumps,
            p.pads,
            p.launches,
            p.hits,
            m.high,
            m.low,
            m.cuts,
            m.paw,
            m.dirty,
            p.trip.express as u32,
            p.drift.caught as u32,
            p.trip.jumps as u32,
            p.trip.knocks as u32,
            p.trip.snoozed as u32,
            p.trip.rewinds as u32,
            (p.trip.restored * 1000.) as u32,
            m.swaps,
            m.tap,
            m.passes,
            m.passed,
            m.marks,
            r.brains[i].decisions,
        ] {
            write!(output, ",{}", v).unwrap()
        }
        for v in [
            frac(m.close),
            frac(m.near),
            frac(m.crowded),
            frac(m.back),
            frac(m.overlaps),
            m.jams as f32 * STEP,
            frac(m.blocked),
            ratio(m.burns),
            ratio(m.braked),
            ratio(m.drift),
            ratio(m.cruise),
            frac(m.left),
        ] {
            write!(output, ",{:0.4}", v).unwrap()
        }
        let test = match (task / count) % 12 {
            0..=2 => "trick",
            3..=5 => "gear",
            6 => "spring",
            _ => "body",
        };
        writeln!(
            output,
            ",{},{},{},{},{},{}",
            if calibrate { test } else { "grid" },
            task,
            t.trick,
            t.gear,
            t.firm as u8,
            r.heat
        )
        .unwrap();
    }
    output
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.first().is_some_and(|s| s == "--trace") {
        println!(
            "time,car,d,x,speed,place,fuel,burn,hits,route,cut,stars,aim,intent,gas,brake,a,b,boosts,launches,cooldown,tow,draft,height,scrub,toast,visible,toy,guest,alarm,asleep,pressed,rewinds,vaults,rail,pairs,tubes,contacts,age,stick,dx"
        );
        let run_id: usize = args[1].parse().unwrap();
        let style: usize = args[2].parse().unwrap();
        let tier: usize = args[3].parse().unwrap();
        print!(
            "{}",
            run(
                (tier * STYLE.len() + style) * 120 + run_id - 1,
                120,
                true,
                false
            )
        );
        return;
    }
    let count: usize = args.first().map_or(Ok(12), |t| t.parse()).unwrap();
    let dim: usize = args.get(1).map_or(Ok(3), |t| t.parse()).unwrap();
    let calibrate = dim == 4;
    let levels: Vec<_> = if dim < 3 { vec![dim] } else { (0..3).collect() };
    let mut tasks: Vec<usize> = levels
        .iter()
        .flat_map(|l| l * STYLE.len() * count..(l + 1) * STYLE.len() * count)
        .collect();
    if calibrate {
        // Ordered car matchups already include the reversed seats.
        tasks = (0..144 * count)
            .filter(|&j| j / count < 72 || (j / count) % 12 <= 6)
            .collect()
    }
    let threads = args.get(2).map_or(Ok(4), |t| t.parse()).unwrap();
    let mut parts: Vec<(usize, String)> = std::thread::scope(|s| {
        let tasks = &tasks;
        let workers: Vec<_> = (0..threads)
            .map(|id| {
                s.spawn(move || {
                    tasks
                        .iter()
                        .skip(id)
                        .step_by(threads)
                        .map(|&job| (job, run(job, count, false, calibrate)))
                        .collect::<Vec<_>>()
                })
            })
            .collect();
        workers
            .into_iter()
            .flat_map(|work| work.join().unwrap())
            .collect()
    });
    println!(
        "pace,style,race,seat,effort,toy,place,time,first,lap,launch,boosts,tricks,stars,jumps,hits,high,low,cuts,paws,dirty,tubes,pairs,vaults,rail,snoozed,rewinds,restored_ms,changes,switches,passes,lost,wall,decisions,duel,near,crowd,tow,overlap,jam,boxed,burn,brake,skid,draft,lead,trial,task,trick,gear,firm,heat"
    );
    parts.sort_unstable_by_key(|(id, _)| *id);
    for (_, msg) in parts {
        print!("{msg}")
    }
}
