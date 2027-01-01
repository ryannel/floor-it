//! Strike each end cap from both sides with all six starter toys.
//! Compare the slowest moment to the same unimpeded run up the ramp.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
fn main() {
    let mut r = Race {
        extras: false,
        ..Default::default()
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    let w = r.track();
    println!(
        "car,ramp,sign,offset,angle,start,slowest,end,seconds,progress,side,hit,back,reset,air"
    );
    for (n, j) in w.jumps.iter().enumerate() {
        for toy in 0..6 {
            for side in [-1., 1.] {
                for offset in [-1.28f32, -0.65, -0.06, 0., 0.38, 1.02] {
                    for angle in [0_f32, 0.21] {
                        let v = 22.;
                        let mut game = r;
                        let advance = 5.;
                        let start = j.lip - j.ramp - advance;
                        let x = j.x + side * (j.half + offset - angle.tan() * advance);
                        let k = Kit::new(toy);
                        game.kit[0] = k;
                        let mut p = Driver {
                            d: start,
                            x,
                            speed: v,
                            yaw: -side * angle,
                            dx: side * angle.sin() * v,
                            clean: 2.,
                            fuel: 1.,
                            ..Default::default()
                        };
                        p.repose(w, k);
                        game.players[0] = p;
                        game.players[1].d = w.length * 0.5;
                        game.players[1].finish = Some(0.);
                        let mut low = v;
                        let mut ticks = 0;
                        for _ in 0..240 {
                            game.tick([
                                Input {
                                    gas: 1.,
                                    ..Default::default()
                                },
                                Input::default(),
                            ]);
                            p = game.players[0];
                            low = low.min(p.speed);
                            ticks += 1;
                            if p.d > j.lip + 2. {
                                break;
                            }
                        }
                        println!(
                            "{toy},{n},{side},{offset:.2},{angle:.2},{v:.2},{low:.2},{:.2},{:.3},{:.2},{:.2},{},{},{},{}",
                            p.speed,
                            ticks as f32 * STEP,
                            p.d - start,
                            p.x,
                            p.contact.count,
                            p.contact.reversals,
                            p.contact.resets,
                            p.launches
                        );
                    }
                }
            }
        }
    }
}
