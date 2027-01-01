//! Run both household tyres and visitor gear through the actual render transforms.
//! The collision oracle clips unmodified road triangles in the local wheel frame.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
mod roads;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
mod tread_check;
use glam::{Quat as Q, Vec3 as V, vec3 as v};
#[derive(Clone, Copy, Debug, Default)]
struct Samples {
    grounded: usize,
    lifted: usize,
    air: usize,
    embedded: usize,
    gap: usize,
    peak: f32,
    high: f32,
    worst: (usize, usize, usize, usize, f32, f32),
}

fn main() {
    let decks = [0, 1, 2].map(tread_check::Deck::new);
    let mut all = vec![Samples::default(); roads::count()];
    let pair = std::env::args()
        .nth(1)
        .map(|p| p.parse::<usize>().unwrap() / 2 * 2);
    let runs = pair.map_or(0..all.len(), |i| i..i + 2);
    roads::drive(runs, 4, |room, index, mode, tick, r, seat| {
        let d = r.kit[seat].spec();
        let p = r.players[seat];
        let (origin, root) = p.chassis(r.track(), r.clock);
        let s = p.springs;
        let summary = &mut all[index];
        let body = Q::from_rotation_x(s.pitch) * Q::from_rotation_z(s.roll);
        for j in 0..4 {
            let (x, z) = d.location(j);
            let (local, lean) = if let Some(arms) = d.linkage() {
                let pose = arms.fit(d, &s, j);
                (
                    body * (V::from(pose.hub) - V::Y * d.r) + V::Y * (d.r + s.heave),
                    body,
                )
            } else {
                (v(x, s.wheel(d, j), z), Q::from_rotation_z(s.tilt[j / 2]))
            };
            let dir = root * lean * Q::from_rotation_y(d.steering_angle(j, s.rack));
            let tandem = d.tandem() && j >= 2;
            let mut worst = -1f32;
            for i in 0..if tandem { 2 } else { 1 } {
                if !p.grounded() {
                    summary.air += 1;
                    continue;
                }
                let delta = if tandem {
                    let q = lean * Q::from_rotation_x(s.rocker[j - 2]);
                    q * V::Z * (suspension::Spec::SPACING * (i as f32 - 0.5))
                } else {
                    V::ZERO
                };
                let position = origin + root * (local + delta);
                let cut =
                    decks[room].overlap(r.track(), p, position, dir, 0.715 * d.h, d.radius(j));
                summary.grounded += 1;
                if cut > 0.0001 {
                    summary.embedded += 1;
                }
                worst = worst.max(cut);
            }
            if worst > summary.peak {
                summary.peak = worst;
                summary.worst = (room, mode, tick, j, p.d, p.x);
            }
            if !p.grounded() {
                continue;
            }
            if s.contacts & (1 << j) == 0 {
                summary.lifted += 1;
                continue;
            }
            let err = if tandem {
                // The two actual treads may have different support heights.
                // At least one must touch independently of the virtual pivot.
                worst.abs()
            } else {
                let ray = dir.conjugate() * (p.ground[j].point - (origin + root * local));
                let x = ray.x.abs() - d.h * 0.715;
                let y = ray.y.hypot(ray.z) - d.radius(j);
                if x.min(y) > 0. {
                    x.hypot(y)
                } else {
                    x.max(y).abs()
                }
            };
            // A plausible support point also has to lie on the built road.
            let err = err.max(worst.abs());
            if err > 0.0001 {
                if summary.gap < 2 {
                    eprintln!(
                        "missing wheel {index} on track {room} mode {mode} tick {tick} corner {j}. expected {err}, actual {worst}, local {local:?}, surface {:?}, pose {:?}, origin {origin:?}, root {root:?}",
                        p.ground[j], s
                    );
                }
                summary.gap += 1;
            }
            summary.high = summary.high.max(err);
        }
    });
    println!(
        "toy,positions,airborne,unloaded,embedded,missed,depth,support,room,run,tick,corner,d,x"
    );
    for (i, s) in all.iter().enumerate() {
        if s.grounded == 0 {
            continue;
        }
        let (room, run, tick, j, d, x) = s.worst;
        println!(
            "{},{},{},{},{},{},{},{},{room},{run},{tick},{j},{d},{x}",
            roads::driver(i).name(),
            s.grounded,
            s.air,
            s.lifted,
            s.embedded,
            s.gap,
            s.peak,
            s.high
        );
    }
    for s in &all {
        assert!(s.embedded + s.gap == 0, "{s:?}");
    }
}
