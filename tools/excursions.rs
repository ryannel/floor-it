//! Deliberate mistakes in the bedroom, starting in a clear lane and driving
//! through the tape. Look for artificial direction changes or free speed.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
fn main() {
    let show = std::env::args()
        .skip(1)
        .map(|s| s.parse::<f32>().unwrap())
        .collect::<Vec<_>>();
    let mut r = Race {
        extras: false,
        ..Race::two_players()
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    let w = r.track();
    println!(
        "car,d,dir,angle,along,wide,low,hits,resets,alight,step,maxyaw,away,missing,verge,incidence,stopped,end,grind,tag,station"
    );
    for n in 0..108 {
        let start = n as f32 * 10. + 2.;
        if w.inside(start) {
            continue;
        }
        for toy in [0, 3] {
            for side in [-1., 1.] {
                for angle in [0.35_f32, 0.7] {
                    if !show.is_empty() && [start, toy as f32, side, angle] != show.as_slice() {
                        continue;
                    }
                    let v = 23.;
                    let mut game = r;
                    let k = Kit::new(toy);
                    game.kit[0] = k;
                    let mut p = Driver {
                        d: start,
                        x: side * 5.4,
                        speed: v,
                        yaw: -side * angle,
                        dx: side * angle.sin() * v,
                        clean: 2.,
                        fuel: 1.,
                        ..Default::default()
                    };
                    p.height = w.ramp(w.wrap(start), p.x);
                    p.climbing = p.height > 0.;
                    p.approach_ramp(w);
                    p.repose(w, k);
                    game.players[0] = p;
                    game.players[1].d = w.length * 0.5;
                    game.players[1].finish = Some(0.);
                    let mut low = v;
                    let mut incidence = 0_f32;
                    let mut stopped = 0.;
                    let mut skid_time = 0.;
                    let mut tag = 0;
                    let [mut far, mut step, mut yaw, mut away, mut missing, mut verge] = [0_f32; 6];
                    for count in 0..430 {
                        let old = p;
                        let (a, q) = old.chassis(w, 0.);
                        let steer = if count < 120 {
                            0.
                        } else if count < 240 {
                            -side * 0.73
                        } else {
                            0.
                        };
                        game.tick([
                            Input {
                                gas: 1.,
                                x: steer,
                                ..Default::default()
                            },
                            Input::default(),
                        ]);
                        p = game.players[0];
                        if p.contact.count > old.contact.count {
                            tag = p.contact.tag;
                            incidence = incidence.max(p.contact.speed / old.speed.max(0.1));
                        }
                        if p.contact.grind > 0. {
                            skid_time += STEP;
                        }
                        if p.speed < 3. {
                            stopped += STEP;
                        }
                        low = low.min(p.speed);
                        let (b, t) = p.chassis(w, 0.);
                        if !show.is_empty()
                            && (count % 30 == 0
                                || p.contact.count > old.contact.count
                                || a.distance(b) > 0.4
                                || q.angle_between(t) > 0.135)
                        {
                            let f = p.frame(w);
                            eprintln!(
                                "{count} {:.1}x{:.1} v{:.1} lat{:.1} yaw{:.1} vel{:.1} raw{:.1} touch{} {} {:.2}/{:.2} jump{:.2} y{:.2} room{:.1}/{:.1} power{:.1} ground{}",
                                p.d,
                                p.x,
                                p.speed,
                                p.dx,
                                -p.yaw,
                                p.velocity().angle,
                                steer,
                                p.rubbing as u8,
                                p.contact.count,
                                p.contact.normal,
                                p.contact.tangent,
                                a.distance(b),
                                b.y,
                                f.at.x,
                                f.at.z,
                                p.tyres.forward_force,
                                p.springs.contacts
                            );
                        }
                        step = step.max(a.distance(b));
                        yaw = yaw.max(q.angle_between(t));
                        far = far.max(p.x.abs());
                        if p.x.abs() > 9. {
                            away += STEP;
                            verge += p.speed * STEP;
                        }
                        if p.grounded() && p.springs.contacts == 0 {
                            missing += STEP;
                        }
                    }
                    println!(
                        "{toy},{start},{side},{angle:.2},{:.2},{far:.2},{low:.2},{},{},{},{step:.3},{yaw:.3},{away:.2},{missing:.2},{:.2},{incidence:.3},{stopped:.2},{:.2},{skid_time:.2},{tag},{}",
                        p.d - start,
                        p.contact.count,
                        p.contact.resets,
                        p.launches,
                        verge / away.max(0.01),
                        p.speed,
                        p.d
                    );
                }
            }
        }
    }
}
