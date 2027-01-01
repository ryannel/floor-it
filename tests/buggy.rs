//! Independent checks on geometry, timing and contact at the final hub positions.
use super::{Driver, Kit, RIVALS, STEP};
use crate::{
    suspension::{Road, Springs},
    track::TRACKS,
};
use glam::{Quat as Q, Vec3 as V};

fn buggy() -> Kit {
    Kit::guest(RIVALS.iter().position(|&title| title == "Static").unwrap())
}

#[test]
fn the_parallel_links_stay_rigid_and_shocks_telescope() {
    let d = buggy().spec();
    let links = d.linkage().unwrap();
    let width = d.x - d.pin - links.inner;
    let mut ride = Springs::default();
    for j in 0..4 {
        let side = d.location(j).0.signum();
        let mut last = f32::INFINITY;
        for i in 0..=96 {
            ride.travel[j] = -d.drop + (d.drop + d.up) * i as f32 / 96.;
            let f = links.fit(d, &ride, j);
            let hub = V::from(f.hub);
            let arm = Q::from_rotation_z(f.swivel) * V::X * (side * width);
            for (p, h) in [(f.lower, -links.half), (f.upper, links.half)] {
                let upright = hub - V::X * (side * d.pin) + V::Y * h;
                assert!((V::from(p) + arm).distance(upright) < 2e-6);
            }
            let eye = V::from(f.lower) + arm * links.attachment + V::Z * links.stagger[j / 2];
            assert!(eye.distance(f.eye.into()) < 2e-6);
            let length = eye.distance(f.tower.into());
            assert!(length < last && length > f.barrel && length < 2. * f.barrel);
            last = length;
        }
    }
}

#[test]
fn arch_over_a_tape_edge_does_not_run_the_springs_or_wheels_twice() {
    let k = buggy();
    let d = k.spec();
    let w = &TRACKS[0];
    let mut p = Driver::default();
    p.d = 217.;
    p.x = -1.60;
    p.repose(w, k);
    let wheel = Road {
        tread: Some([10.; 4]),
        rack: 0.73,
        ..Road::default()
    };
    let mut height = 0.0_f32;
    let mut movement = 0.0_f32;
    for _ in 0..72 {
        p.d += 10. * STEP;
        let s = p.springs;
        p.set_down(w, k, wheel);
        assert!((p.springs.rack - s.steer_next(wheel.rack, STEP)).abs() < 2e-6);
        for j in 0..4 {
            let frame = d.linkage().unwrap().fit(d, &p.springs, j);
            let spin = (s.spin[j] + 10. * STEP / d.radius(j)).rem_euclid(std::f32::consts::TAU);
            assert!((spin - p.springs.spin[j]).abs() < 2e-6);
            if p.springs.contacts & (1 << j) != 0 {
                let b = Q::from_rotation_x(p.springs.pitch) * Q::from_rotation_z(p.springs.roll);
                let centre = b * (V::from(frame.hub) - V::Y * d.r) + V::Y * (d.r + p.springs.heave);
                let dy = centre.y - d.radius(j) - p.ground[j].height;
                assert!(
                    dy.abs() < 0.0001,
                    "d {} j {j} gap {dy} floor {:?} travel {:?}",
                    p.d,
                    p.ground[j],
                    p.springs.travel
                );
                height = height.max(p.ground[j].height.abs());
                movement = movement.max((frame.hub[0] - d.location(j).0).abs());
            }
        }
    }
    assert!(height > 0.02 && movement > 0.0001);
}

#[test]
fn all_four_follow_the_body_in_flight_with_no_ground_force() {
    let k = buggy();
    let d = k.spec();
    let mut p = Driver::default();
    let w = &TRACKS[0];
    p.repose(w, k);
    p.height = 3.;
    for _ in 0..56 {
        p.set_down(
            w,
            k,
            Road {
                flying: true,
                ..Road::default()
            },
        );
        assert_eq!(p.springs.contacts, 0);
        assert_eq!(p.springs.load, [0.; 4]);
    }
    assert!(p.springs.travel.into_iter().all(|v| v < -d.drop * 0.9));
}
