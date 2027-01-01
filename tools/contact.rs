//! Measure the actual animated wheel, not just the solver's target height.
//! Re-query the road at the final arm position after each physics update.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
mod roads;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
mod tread_check;
use glam::{Quat as Q, Vec3 as V};
use race::road::Surface;
fn main() {
    let decks = [0, 1, 2].map(tread_check::Deck::new);
    let mut peaks = [[0f32; 7]; 3];
    let mut counts = [[0usize; 5]; 3];
    let mut materials = [0usize; 11];
    let mut record = [(0f32, 0f32, 0, 0, 0); 3];
    let k = race::RIVALS.iter().position(|t| *t == "Static").unwrap();
    roads::drive(k - 1..k + 1, 4, |room, index, mode, tick, r, seat| {
        if index != k {
            return;
        }
        let d = r.kit[seat].spec();
        let links = d.linkage().unwrap();
        let p = r.players[seat];
        let s = p.springs;
        let body = Q::from_rotation_x(s.pitch) * Q::from_rotation_z(s.roll);
        let fresh = p.ground;
        let q = &mut peaks[room];
        let n = &mut counts[room];
        for (j, h) in fresh.iter().enumerate() {
            n[0] += 1;
            let fit = links.fit(d, &s, j);
            let world = body * (V::from(fit.hub) - V::Y * d.r) + V::Y * (d.r + s.heave);
            let (x, _) = d.location(j);
            q[0] = q[0].max((world.y - s.wheel(d, j)).abs());
            q[1] = q[1].max((fit.hub[0] - x).abs());
            let shock = V::from(fit.tower).distance(V::from(fit.eye));
            q[2] = q[2].max(shock - fit.barrel * 2.);
            q[3] = q[3].max(fit.barrel - shock);
            q[6] = q[6].max(fit.swivel.abs());
            if !p.grounded() {
                n[1] += 1;
                continue;
            }
            if h.material == Surface::Air {
                n[2] += 1;
            }
            let (origin, root) = p.chassis(r.track(), r.clock);
            let dir = root * body * Q::from_rotation_y(d.steering_angle(j, s.rack));
            let diff = decks[room].penetration(
                r.track(),
                p,
                origin + root * world,
                dir,
                0.715 * d.h,
                d.radius(j),
            );
            if diff > 0.0001 {
                eprintln!(
                    "cut room {room} mode {mode} at {tick} d={} j{j} diff={diff}",
                    p.d
                );
            }
            if diff > q[4] {
                q[4] = diff;
                record[room] = (p.d, p.x, mode, tick, j);
            }
            if s.contacts & (1 << j) != 0 {
                materials[h.material as usize] += 1;
                n[3] += 1;
                let (root, car) = p.chassis(r.track(), r.clock);
                let point = p.ground[j].point - (root + car * world);
                let axis = car * body * Q::from_rotation_y(d.steering_angle(j, s.rack)) * V::X;
                let axial = point.dot(axis);
                let radius = (point - axis * axial).length();
                let side = axial.abs() - d.h * 0.715;
                let surface = radius - d.radius(j);
                let error = if side.min(surface) > 0. {
                    side.hypot(surface)
                } else {
                    side.max(surface).abs()
                };
                q[5] = q[5].max(error);
                if error > 0.0001 {
                    eprintln!(
                        "detached room {room} mode {mode} at {tick} d={} j{j} diff={diff} physical={error} axial={axial} radial={surface}",
                        p.d
                    );
                }
            }
            if diff > 0.0001 {
                n[4] += 1;
            }
        }
    });
    println!(
        r#"{{"toy":"Static","hz":120,"runs_per_course":4,"contacts_by_surface":{materials:?},"courses":["#
    );
    for (i, (q, n)) in peaks.iter().zip(counts).enumerate() {
        let (d, x, mode, tick, j) = record[i];
        let end = if i < 2 { "," } else { "" };
        println!(
            r#"{{"track":{i},"positions":{},"airborne":{},"off_road":{},"loaded":{},"over_tolerance":{},"hub_error":{},"side_motion":{},"piston_out":{},"bottomed":{},"penetration":{},"loaded_error":{},"largest_swing":{},"peak":[{d},{x},{mode},{tick},{j}]}}{end}"#,
            n[0], n[1], n[2], n[3], n[4], q[0], q[1], q[2], q[3], q[4], q[5], q[6]
        );
    }
    println!("]}}");
    for q in peaks {
        assert!(q[0] < 0.000002 && q[1] > 0.01 && q[2] == 0. && q[3] == 0.);
        assert!(q[4] < 0.0001 && q[5] < 0.0001);
    }
}
