//! Match the triangle contacts used by the game to small controlled experiments.
use super::*;
use race::road::Surface::{self, *};
use suspension::{Road, TOYS};
use track::TRACKS;
#[path = "../tools/dynamometer.rs"]
mod dynamometer;
use dynamometer::*;

fn manual(i: usize) -> Kit {
    Kit {
        auto: false,
        gear: 1,
        ..Kit::new(i)
    }
}

#[test]
fn the_same_throttle_spins_the_driven_end_only_on_low_grip() {
    for k in [manual(0), manual(1), manual(2), manual(4), manual(5)] {
        let mut p = cell(k, [Milk; 4], 0.);
        roll(&mut p, k, 0., 0.);
        let mut peak = [0.0_f32; 4];
        for _ in 0..73 {
            roll(&mut p, k, 25., 0.);
            for (j, t) in p.tyres.wheel.into_iter().enumerate() {
                peak[j] = peak[j].max(t.slip());
                assert!(t.forward.hypot(t.lateral) <= t.capacity + 0.001);
                assert!((0.0..=1.).contains(&t.used));
            }
        }
        for (i, s) in peak.into_iter().enumerate() {
            assert_eq!(s > 0.1, k.powered(i) > 0., "{k:?} {peak:?}");
        }
    }
    let [_, front, ..] = start(manual(0), [Soil; 4]);
    let [_, four, ..] = start(manual(3), [Soil; 4]);
    assert!(front > 0.5 && four < 0.05);
}

#[test]
fn braking_and_turning_share_grip_and_mixed_surfaces_yaw_the_car() {
    for car in 0..6 {
        let k = manual(car);
        let [dry, _, ..] = stop(k, [Tile; 4], 0.);
        let [milk, lock, ..] = stop(k, [Milk; 4], 0.);
        let [corner, ..] = stop(k, [Milk; 4], 11.);
        assert!(
            dry * 1.72 < milk && corner > milk * 1.02 && lock > 0.46,
            "{car} {dry} {milk} {corner} {lock}"
        );
        let [_, _, a, ..] = stop(k, [Oak, Milk, Oak, Milk], 0.);
        let [_, _, b, ..] = stop(k, [Milk, Oak, Milk, Oak], 0.);
        assert!(a > 0.04 && b < -0.04 && (a + b).abs() < 0.012);
        let mut p = cell(k, [Milk; 4], 23.);
        for _ in 0..420 {
            roll(&mut p, k, 0., 0.)
        }
        assert_eq!(p.speed, 0.);
        let x = p.d;
        for _ in 0..120 {
            roll(&mut p, k, 0., 0.)
        }
        assert_eq!(p.d, x);
    }
}

#[test]
fn unloaded_tyres_spin_but_cannot_brake_or_steer_the_chassis() {
    let k = manual(0);
    let mut p = cell(k, [Oak; 4], 15.);
    roll(&mut p, k, 15., 0.);
    p.height = 3.;
    for _ in 0..60 {
        roll(&mut p, k, 26., 0.);
        assert!(
            p.tyres
                .wheel
                .iter()
                .all(|t| t.used == 0. && t.capacity == 0. && t.forward == 0. && t.lateral == 0.)
        );
    }
    assert!(p.speed < 15. && p.tyres.wheel[0].tread > p.tyres.wheel[2].tread + 6.);
    let mut free = p;
    for _ in 0..22 {
        roll(&mut p, k, 0., 11.);
        roll(&mut free, k, 25., 0.);
        // Only drag slows the airborne car. Locked front tyres or
        // free-spinning ones must give exactly the same trajectory.
        assert_eq!(
            (p.speed, p.d, p.x, p.yaw),
            (free.speed, free.d, free.x, free.yaw)
        );
    }
    assert!(
        free.tyres.wheel[0].tread > p.speed
            && p.tyres.wheel[0].tread < 0.01
            && p.tyres.side_force == 0.,
        "{:?}",
        (p.speed, p.tyres.wheel[0].tread, p.tyres.side_force)
    );
}

#[test]
fn the_firm_option_reduces_body_roll_and_follows_each_seats_toy() {
    let mut r = Race::default();
    let press = Input {
        springs: true,
        ..Default::default()
    };
    for _ in 0..45 {
        r.tick([press, Input::default()]);
    }
    assert!(r.kit[0].firm && !r.kit[1].firm);
    once(
        &mut r,
        Input {
            x: 1.,
            ..Default::default()
        },
    );
    assert_eq!(r.kit[0].toy, 1);
    assert!(!r.kit[0].firm);
    once(
        &mut r,
        Input {
            x: -1.,
            ..Default::default()
        },
    );
    assert_eq!(r.kit[0].toy, 0);
    assert!(r.kit[0].firm);
    r.tick([
        Input::default(),
        Input {
            x: -1.,
            ..Default::default()
        },
    ]);
    assert_eq!(r.kit[1].toy, 0);
    assert!(!r.kit[1].firm);
    for car in 0..6 {
        let k = manual(car);
        let stock = steer(k, [Turf; 4])[3];
        let firm = steer(Kit { firm: true, ..k }, [Turf; 4])[3];
        assert!(
            firm < stock * 0.7 && firm > stock * 0.38,
            "{car} {firm} vs {stock}"
        );
    }
}

#[test]
fn all_four_contacts_use_the_assembled_surfaces() {
    for (room, d, x, material) in [
        (0, 72., 3.8, Cloth),
        (1, 96., -2.9, Milk),
        (1, 494., 2.48, Milk),
        (2, 308., 2.64, Soil),
    ] {
        let k = manual(3);
        let mut p = Driver {
            d,
            x,
            ..Default::default()
        };
        p.repose(&TRACKS[room], k);
        let here = p.ground.map(|patch| patch.material);
        assert!(here.contains(&material), "{room} {d} {x} {here:?}");
        for (i, g) in p.ground.iter().enumerate() {
            assert_ne!(g.material, Surface::Air);
            assert!(g.normal.is_normalized());
            assert!(p.springs.wheel(TOYS[3], i) - TOYS[3].radius(i) >= g.height - 0.00001);
        }
    }
}

#[test]
fn the_truck_articulates_over_the_actual_molehills() {
    let w = &TRACKS[2];
    let k = manual(3);
    let trial = |speed: f32| {
        let mut p = Driver {
            d: 287.,
            x: 2.86,
            speed,
            ..Default::default()
        };
        p.repose(w, k);
        let mut worst = 0_f32;
        let mut lean = 0_f32;
        let mut unweighted = 0;
        let ticks = (72. / speed / STEP).round() as usize;
        for _ in 0..ticks {
            p.d += p.speed * STEP;
            p.set_down(
                w,
                k,
                Road {
                    speed: p.speed,
                    tread: Some([p.speed; 4]),
                    ..Default::default()
                },
            );
            let s = p.springs;
            for (i, g) in p.ground.iter().enumerate() {
                let gap = s.wheel(TOYS[3], i) - TOYS[3].radius(i) - g.height;
                assert!(gap >= -0.00001);
                if s.contacts & (1 << i) != 0 {
                    assert!(gap.abs() < 0.0001)
                } else {
                    unweighted += 1;
                }
            }
            let [a, b, c, d] = s.travel;
            worst = worst.max(((a - b) - (c - d)).abs());
            lean = lean.max((s.tilt[0] - s.tilt[1]).abs());
        }
        (worst, lean, unweighted as f32 / (4. * ticks as f32))
    };
    let crawl = trial(7.);
    let trail = trial(14.);
    let fast = trial(26.);
    println!(
        "Grape Stomper / molehills, opposing travel, axle split and fraction without contact. 7 {crawl:?} 14 {trail:?} 26 {fast:?}"
    );
    assert!(trail.0 > 0.095 && trail.1 > 0.055 && trail.2 < 0.03);
    assert!(
        crawl.2 < 0.01 && fast.2 > trail.2 + 0.02 && fast.2 < 0.25,
        "{crawl:?} {trail:?} {fast:?}"
    );
}

#[test]
fn the_ruler_stays_ordered_across_both_curves_and_meets_the_floor() {
    let w = &TRACKS[0];
    let (a, b) = w.cut_limits();
    for x in [0.424, 3.8, 7.176] {
        let mut f = w.route(a, x, true);
        for i in 1..=1140 {
            let next = w.route((a + i as f32 * 0.05).min(b), x, true);
            assert!(
                (next.at - f.at).dot(f.forward) > 0.008,
                "runner at x={x}, knot={i}"
            );
            f = next;
        }
        for d in [a, b] {
            let cut = w.route(d, x, true);
            let floor = w.frame(d, x);
            assert!((cut.at - floor.at).length() < 0.024 && cut.forward.dot(floor.forward) > 0.998);
        }
    }
}
