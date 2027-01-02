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
// Approach both ends as well as the crown. A tilt in the support geometry
// must never turn a book, a piece of tape or a rail post into a stop on top.
fn decks(r: Race) {
    let w = r.track();
    println!("car,board,side,start,x,pace,min,loss,end,progress,wall,tag,grind,resets");
    for toy in 0..SLOTS {
        let k = if toy < 6 {
            Kit::new(toy)
        } else {
            Kit::guest(toy - 6)
        };
        let [radius, ..] = k.footprint();
        for (board, [a, b, edge]) in [
            [w.fork, w.merge, 7.79],
            [track::MOON[0], track::MOON[1], 7.60],
        ]
        .into_iter()
        .enumerate()
        {
            for side in [-1., 1.] {
                let x = if side < 0. {
                    -edge + 0.18 + radius
                } else {
                    -0.33 - radius
                };
                for start in [a + 2.8, (a + b) * 0.5 - 15., b - 31.] {
                    for speed in [16_f32, 23., 30.] {
                        let mut game = r;
                        game.kit[0] = k;
                        let mut p = Driver {
                            d: start,
                            x,
                            route: -1,
                            speed,
                            clean: 2.,
                            fuel: 1.,
                            ..Default::default()
                        };
                        p.repose(w, k);
                        game.players[0] = p;
                        game.players[1].finish = Some(0.);
                        let mut low = speed;
                        let mut loss = 0_f32;
                        let mut grind = 0;
                        let mut tag = 0;
                        for _ in 0..270 {
                            let old = p;
                            game.tick([
                                Input {
                                    gas: 1.,
                                    x: side * 0.49,
                                    ..Default::default()
                                },
                                Input::default(),
                            ]);
                            p = game.players[0];
                            if p.contact.count > old.contact.count {
                                tag = p.contact.tag;
                            }
                            low = low.min(p.speed);
                            loss = loss.max(old.speed - p.speed);
                            grind += usize::from(p.contact.grind > 0.);
                            if p.d > start + 30. || p.d > b - 0.18 {
                                break;
                            }
                        }
                        println!(
                            "{toy},{board},{side},{start:.2},{x:.2},{speed:.1},{low:.2},{loss:.2},{:.2},{:.2},{},{tag},{grind},{}",
                            p.speed,
                            p.d - start,
                            p.contact.count,
                            p.contact.resets
                        );
                    }
                }
            }
        }
    }
}

fn main() {
    let mut r = Race {
        extras: false,
        ..Race::two_players()
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    if std::env::args().nth(1).as_deref() == Some("--decks") {
        decks(r);
        return;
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
