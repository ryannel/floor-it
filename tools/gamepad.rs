//! Same pad tape on each release. Start timing at green, stop as Button clears the line.
//! No second car to shove Button through the corners. The idle seat waits on the grid.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
mod test_drive;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn start() -> Race {
    let mut r = Race {
        course: 0,
        extras: false,
        ..Race::two_players()
    };
    r.kit[0] = Kit::new(0);
    r.kit[1] = Kit::new(0);
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    r
}
fn pad(r: &mut Race, a: Input) {
    r.tick([
        a,
        Input {
            brake: 1.,
            ..Default::default()
        },
    ])
}
fn main() {
    for style in ["coast", "burst", "sweep"] {
        let mut r = start();
        let mut top = 0f32;
        let mut vmax = 0f32;
        let mut wall = 0;
        let mut samples = [0f32; 8];
        let mut to20 = 0.;
        let mut to10 = 0.;
        for n in 0..(180 * 120) {
            let t = n as f32 * STEP;
            let lane = if style == "sweep" {
                (t * 1.72).sin() * 0.72
            } else {
                0.
            };
            let a = style != "coast" && n % (12 * 120) == 150;
            let x = test_drive::lane(&r, 0, -1.87 + lane * 3.);
            pad(
                &mut r,
                Input {
                    x,
                    a,
                    gas: 1.,
                    ..Default::default()
                },
            );
            let p = r.players[0];
            top = top.max(p.speed);
            vmax = vmax.max(p.dx.abs());
            if p.wall > 0. {
                wall += 1;
            }
            if to10 == 0. && p.speed >= 10. {
                to10 = t + STEP;
            }
            if to20 == 0. && p.speed >= 20. {
                to20 = t + STEP;
            }
            if (n + 1) % 60 == 0 && n < 480 {
                samples[n / 60] = p.speed
            }
            if p.finish.is_some() {
                break;
            }
        }
        let p = r.players[0];
        println!(
            "{style:>7} {:.2}x{} {:.3}s to10={:.3} to20={:.3} v0..4s={:.1?} max={:.2} dx={:.2} impacts={:.2}s boost={}",
            r.track().length,
            r.laps(),
            p.finish.unwrap_or(0.),
            to10,
            to20,
            samples,
            top,
            vmax,
            wall as f32 * STEP,
            p.bursts
        );
    }
    for turn in [0.35, 0.65, 1.] {
        let mut r = start();
        r.players[0].x = 0.;
        r.players[0].d = 4.;
        r.players[0].speed = 21.;
        let mut trace = vec![];
        for n in 0..240 {
            let cmd = Input {
                x: if n < 48 { turn } else { 0. },
                gas: if n < 96 { 1. } else { 0. },
                ..Default::default()
            };
            pad(&mut r, cmd);
            let p = r.players[0];
            if [11, 23, 47, 83, 119, 215].contains(&n) {
                trace.push([p.x, p.dx, p.speed])
            }
        }
        println!(
            "stick={turn:.2} x/dx/speed @ .1 .2 .4 .7 1. 1.8: {:.2?}",
            trace
        )
    }
}
