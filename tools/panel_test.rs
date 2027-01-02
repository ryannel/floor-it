//! Strike a second car using the real tyres, both broadside and end-on.
//! The control for each car gets the same pedals without the other vehicle.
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
        ..Race::two_players()
    };
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    let w = r.track();
    let z = Input::default();
    println!(
        "a,b,kind,seat,hit1,hit2,lock,v1,v2,free1,free2,dx1,dx2,turn1,turn2,step1,step2,energy"
    );
    for i in 0..6 {
        for j in 0..7 {
            let ka = Kit::new(i);
            let kb = if j < 6 { Kit::new(j) } else { Kit::guest(10) };
            let u = ka.footprint();
            let v = kb.footprint();
            for kind in 0..4 {
                for swap in 0..2 {
                    let side = kind >= 2;
                    let mut game = r;
                    let mut keys = [z; 2];
                    let maybe = if kind == 2 { 5.41_f32 } else { 2.25 };
                    let (l, x) = if side {
                        (if kind == 3 { -0.83 } else { 0. }, u[0] + v[0] + 0.194)
                    } else {
                        (-u[1] - v[2] - 0.29, if kind == 0 { 0. } else { 0.44 })
                    };
                    let (a, b) = (swap, 1 - swap);
                    for (seat, k, speed, dir) in [
                        (a, ka, if side { 22. } else { 31. }, 1.),
                        (b, kb, if side { 22. } else { 19. }, -1.),
                    ] {
                        let dx = if side { dir * maybe } else { 0. };
                        let mut p = Driver {
                            speed,
                            dx,
                            yaw: -(dx / speed).asin(),
                            d: 4.7 + dir * l * 0.5,
                            x: -dir * x * 0.5,
                            clean: 2.,
                            fuel: 1.,
                            ..Default::default()
                        };
                        p.repose(w, k);
                        game.players[seat] = p;
                        game.kit[seat] = k;
                        keys[seat] = Input {
                            gas: 1.,
                            a: !side && seat == a,
                            ..z
                        };
                    }
                    let mut first = game;
                    first.players[b].d = 700.;
                    let mut second = game;
                    second.players[a].d = 700.;
                    let mut max_jump = [0_f32; 2];
                    let mut lock = 0.;
                    let mut energy = 0_f32;
                    let ke = |p: Driver, k: Kit| {
                        let body = k.motor().body;
                        body.mass * p.speed.powi(2)
                            + body.yaw_inertia * (p.tyres.yaw_rate / motor::METRE).powi(2)
                    };
                    for _ in 0..19 {
                        let old = game.players;
                        game.tick(keys);
                        first.tick(keys);
                        second.tick(keys);
                        let ps = game.players;
                        for h in [a, b] {
                            max_jump[h] = max_jump[h].max(
                                ps[h].frame(w).at.distance(old[h].frame(w).at)
                                    - STEP * ps[h].speed.max(old[h].speed),
                            );
                            if ps[h].stun > 0. {
                                lock += STEP
                            }
                        }
                        energy = energy.max(
                            (ke(ps[a], ka) + ke(ps[b], kb))
                                / (ke(first.players[a], ka) + ke(second.players[b], kb)),
                        );
                    }
                    let (p, q) = (game.players[a], game.players[b]);
                    println!(
                        "{i},{j},{kind},{swap},{},{},{lock:.3},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.3},{:.3},{energy:.4}",
                        p.hits,
                        q.hits,
                        p.speed,
                        q.speed,
                        first.players[a].speed,
                        second.players[b].speed,
                        p.dx,
                        q.dx,
                        p.tyres.yaw_rate,
                        q.tyres.yaw_rate,
                        max_jump[a],
                        max_jump[b]
                    );
                }
            }
        }
    }
}
