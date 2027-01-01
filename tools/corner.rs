//! Hold a turn with the left trigger tapped and released, on the actual road,
//! then centre the stick. The acceleration tape in gamepad.rs has a matching
//! run against the original app. No display, sound or hardware pad is needed.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
fn start(k: Kit) -> Race {
    let mut r = Race {
        course: 0,
        extras: false,
        ..Default::default()
    };
    r.kit[0] = k;
    r.kit[1] = Kit {
        auto: false,
        ..Kit::new(0)
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    r
}
fn tick(r: &mut Race, stick: f32, brake: f32, boost: bool) {
    r.tick([
        Input {
            x: stick,
            gas: 1.,
            brake,
            a: boost,
            ..Default::default()
        },
        Input {
            brake: 1.,
            ..Default::default()
        },
    ])
}
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let verbose = args.iter().any(|a| a == "trace");
    let run = args.iter().any(|a| a == "lap");
    let boost = args.iter().any(|a| a == "boost");
    let print = |t: f32, r: &Race| {
        let p = r.players[0];
        let w = r.track();
        println!(
            "{t:5.2} d={:7.2} x={:6.2} dx={:6.2} v={:5.2} yaw={:5.1} slip={:5.1} rack={:5.2} bend={:6.3} steer={:5.2} dir={:2.0} grip={:4.1} force={:5.1} drag={:0.2} ground={:02} height={:4.2} wall={:0.2} skid={:0.2} fuel={:0.2} count={}",
            p.d,
            p.x,
            p.dx,
            p.speed,
            -p.yaw.to_degrees(),
            p.slip_angle().to_degrees(),
            p.springs.rack,
            w.bend(p.d),
            p.steer,
            p.drift.side,
            p.springs.grip(),
            p.tyres.side_force,
            p.tyres.drag,
            p.springs.contacts,
            p.height,
            p.wall,
            p.tyres.scrub,
            p.fuel,
            p.drift.caught
        );
    };
    if run {
        let mut r = start(Kit::new(0));
        for n in 0..18000 {
            let last = r.players[0];
            tick(&mut r, 0., 0., boost && n % 1440 == 150);
            let p = r.players[0];
            if n % 12 == 0 || p.wall > last.wall || (p.dx - last.dx).abs() > 1. {
                print(n as f32 * STEP, &r);
            }
            if p.finish.is_some() {
                break;
            }
        }
        return;
    }
    for i in 0..20 {
        let k = if i < 6 {
            Kit::new(i)
        } else {
            Kit::guest(i - 6)
        };
        let d = args
            .iter()
            .find_map(|s| s.strip_prefix("d=")?.parse::<f32>().ok())
            .unwrap_or(754.);
        let held = args
            .iter()
            .find_map(|s| s.strip_prefix("x=")?.parse::<f32>().ok())
            .unwrap_or(0.62);
        let mut r = start(k);
        let w = r.track();
        let p = &mut r.players[0];
        *p = Driver {
            d,
            x: 0.,
            speed: 22.,
            fuel: 0.33,
            clean: 2.,
            ..Default::default()
        };
        p.repose(w, k);
        let mut peak = [0f32; 10];
        peak[5] = 30.;
        for n in 0..390 {
            let press = if (12..264).contains(&n) { held } else { 0. };
            let brake = if (24..36).contains(&n) { 1. } else { 0. };
            tick(&mut r, press, brake, false);
            let p = r.players[0];
            let angle = p.slip_angle().to_degrees().abs();
            peak[0] = peak[0].max(angle);
            peak[1] = peak[1].max(p.x.abs());
            if angle > 20. {
                peak[2] += STEP;
            }
            if n >= 264 && (p.dx.abs() > 0.96 || angle > 4.) {
                peak[3] = (n - 264) as f32 * STEP;
            }
            if p.rubbing {
                peak[4] += STEP;
            }
            peak[5] = peak[5].min(p.speed);
            if n > 325 {
                peak[6] = peak[6].max(angle);
            }
            peak[7] = peak[7].max(p.springs.rack * held.signum());
            if p.stun > 0. {
                peak[8] += STEP;
            }
            if p.springs.contacts == 0 {
                peak[9] += STEP;
            }
            if verbose && n % 12 == 0 {
                print(n as f32 * STEP, &r);
            }
        }
        let p = r.players[0];
        println!(
            "{:17} beta={:4.1} x={:5.2} duration={:4.2} catch={:4.2} rub={:0.2} slow={:4.1} rem={:4.1} lock={:0.2} hit={:0.2} air={:0.2} credit={} fuel={:0.2}",
            k.name(),
            peak[0],
            peak[1],
            peak[2],
            peak[3],
            peak[4],
            peak[5],
            peak[6],
            peak[7],
            peak[8],
            peak[9],
            p.drift.caught,
            p.fuel
        );
        if verbose {
            break;
        }
    }
}
