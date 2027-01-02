//! Measure clutch engagement, loaded shifts, real acceleration and steering
//! over a fixed start or a known bend. Output is sampled directly at 120 Hz.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;

use race::*;
fn main() {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let number = |i: usize, d: f32| args.get(i).and_then(|s| s.parse().ok()).unwrap_or(d);
    let id = number(0, 0.) as usize;
    let scenario = args.get(1).map(|s| s.as_str()).unwrap_or("start");
    let stop = number(2, 520.) as usize;
    let on = number(3, 60.) as usize;
    let press = number(4, 0.62);
    let kick = number(5, -1.);
    // Override the hold in frames at argument 9. A press now powers
    // the car only while the driver holds the button.
    let hold = number(8, 104.) as usize;
    let k = if id < 6 {
        Kit::new(id)
    } else {
        Kit::guest(id - 6)
    };
    let mut r = Race {
        course: 0,
        extras: false,
        ..Race::two_players()
    };
    r.kit[0] = k;
    r.kit[1] = Kit::new(0);
    r.start(true);
    println!(
        "i d x speed accel u dx yaw vel slip rate stick rack ff fr rf rr lat pull boost rpm gear shift pedal torque cut spin bf bl br heave pitch roll contact grip s1 s2 sat front rear angle aim corner anglefront anglerear fire trans slipcrank crank"
    );
    let mut old = 0.;
    let mut log = |i: i32, r: &Race| {
        let p = r.players[0];
        let t = p.tyres;
        let w = t.wheel;
        let s = p.springs;
        let m = p.power;
        let a = m.shaft;
        let vel = p.velocity();
        print!("{i}");
        let arr = [
            p.d,
            p.x,
            p.speed,
            (p.speed - old) / STEP,
            vel.components()[0],
            p.dx,
            -p.yaw.to_degrees(),
            vel.angle.to_degrees(),
            p.slip_angle().to_degrees(),
            -t.yaw_rate,
            p.steer,
            s.rack,
            w[0].forward + w[1].forward,
            w[0].lateral + w[1].lateral,
            w[2].forward + w[3].forward,
            w[2].lateral + w[3].lateral,
            t.side_force,
            t.forward_force,
            m.thrust,
            a.rpm,
            a.gear as f32 + 1.,
            a.shift,
            m.pedal,
            m.wheel_torque,
            m.intervention,
            t.spin,
            s.travel[0],
            s.travel[1],
            s.travel[2],
            s.heave,
            s.pitch.to_degrees(),
            s.roll.to_degrees(),
            s.contacts as f32,
            s.grip(),
            w[0].slip(),
            w[2].slip(),
            w[2].used,
            w[0].load + w[1].load,
            w[2].load + w[3].load,
            p.drift.angle.to_degrees(),
            p.drift.loose,
            r.track().bend(p.d),
            w[0].side,
            w[2].side,
            p.burn as u8 as f32,
            a.transmitted,
            a.slip,
            m.rev,
        ];
        for x in arr {
            print!(" {x:0.5}");
        }
        println!();
        old = p.speed;
    };
    let mut i = -375;
    while r.stage != Phase::Run {
        r.tick([
            Input {
                gas: kick.max(0.),
                ..Default::default()
            },
            Input::default(),
        ]);
        if scenario == "start" {
            log(i, &r);
        }
        i += 1;
    }
    if scenario != "start" {
        let w = r.track();
        let p = &mut r.players[0];
        *p = Driver {
            d: number(6, 754.),
            speed: number(7, 22.),
            fuel: 1.,
            clean: 2.,
            ..Default::default()
        };
        p.repose(w, k);
    }
    for n in 0..stop {
        let mut pad = Input {
            gas: 1.,
            ..Default::default()
        };
        if scenario == "drift" || scenario == "driftboost" {
            if (12..264).contains(&n) {
                pad.x = press;
            }
            if (24..36).contains(&n) {
                pad.brake = 1.;
            }
        }
        if scenario == "slalom" {
            pad.x = press * (n as f32 * STEP * 3.1).sin();
        }
        if scenario == "steer" && n < on {
            pad.x = press;
        }
        if scenario == "brake" && (on..on + 180).contains(&n) {
            pad.brake = 1.;
        }
        if scenario == "lift" && n >= on {
            pad.gas = 0.;
        }
        if ["start", "driftboost", "boost"].contains(&scenario) && n >= on && n - on < hold {
            pad.a = true;
        }
        r.tick([
            pad,
            Input {
                brake: 1.,
                ..Default::default()
            },
        ]);
        log(n as i32, &r);
    }
}
