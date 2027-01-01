//! Same actual corner, road mesh, tyres and driver inputs as tools/arc.rs.
use super::{Driver, Input, Kit, Race, STEP, go};
fn solo(k: Kit, d: f32, x: f32, speed: f32) -> Race {
    let mut r = go(0, false);
    r.kit[0] = k;
    r.kit[1].auto = false;
    let w = r.track();
    r.players[0] = Driver {
        d,
        x,
        speed,
        clean: 2.,
        fuel: 1.,
        ..Default::default()
    };
    r.players[0].repose(w, k);
    r
}
fn tick(r: &mut Race, x: f32, brake: f32, a: bool) -> Driver {
    r.tick([
        Input {
            x,
            gas: 1.,
            brake,
            a,
            ..Default::default()
        },
        Input {
            brake: 1.,
            ..Default::default()
        },
    ]);
    r.players[0]
}
#[test]
fn powered_arc_sheds_speed_and_hooks_up_again_in_every_toy() {
    for i in 0..20 {
        let k = if i < 6 {
            Kit::new(i)
        } else {
            Kit::guest(i - 6)
        };
        let base = solo(k, 754., 0., 22.);
        for burn in [false, true] {
            let mut rolling = base;
            let mut drift = base;
            let mut sideways = 0.;
            let mut travel = [0.; 2];
            let mut peak = 0f32;
            let mut heat = 0.;
            let mut exit = 0.;
            let mut caught = false;
            for frame in 0..390 {
                let jet = burn && frame == 60;
                let clean = tick(&mut rolling, 0., 0., jet);
                let press = if (12..264).contains(&frame) { 0.62 } else { 0. };
                let brake = if (24..36).contains(&frame) { 1. } else { 0. };
                let p = tick(&mut drift, press, brake, jet);
                let angle = p.slip_angle().abs().to_degrees();
                peak = peak.max(angle);
                travel[0] += clean.speed * STEP;
                travel[1] += p.speed * STEP;
                if angle > 17. {
                    sideways += STEP;
                }
                assert!(
                    !p.rubbing && p.contact.rewinds == 0,
                    "{} at {}",
                    k.name(),
                    p.d
                );
                heat += p.tyres.slide_drag * STEP;
                if frame == 263 {
                    let ratio = p.speed / clean.speed;
                    assert!(
                        (0.66..if burn { 0.97 } else { 0.93 }).contains(&ratio),
                        "{} {burn} {ratio}",
                        k.name()
                    );
                    assert!(
                        // Taking a shorter inside line can win ground even at
                        // lower speed. Compare actual distance over the floor.
                        travel[1] < travel[0] - 1.0,
                        "{} entered a slide and gained speed",
                        k.name()
                    );
                    exit = p.speed;
                }
                if frame > 264 && p.slip_angle().abs() < 5f32.to_radians() {
                    caught = true;
                }
            }
            let p = drift.players[0];
            assert!(
                heat > 2. && sideways > 1.55 && peak > 20. && peak < 33. && caught,
                "{} {heat} {sideways} {caught}",
                k.name()
            );
            assert_eq!(p.bursts, burn as u32);
            assert_eq!(p.drift.caught, 1);
            if !burn {
                assert!(p.speed > exit + 0.8, "{} {exit} {}", k.name(), p.speed);
            }
        }
    }
}
#[test]
fn button_builds_speed_and_short_inputs_stay_small() {
    let mut r = solo(Kit::new(0), 0., 0., 0.);
    let mut last = 0.;
    for i in 0..240 {
        let p = tick(&mut r, 0., 0., false);
        if i % 60 == 59 {
            assert!(p.speed > last + 1.6);
            last = p.speed;
        }
    }
    assert!((15.0..19.5).contains(&last), "{last}");
    let mut distance = 0.;
    for steering in [0.35, 0.65, 1.] {
        let mut r = solo(Kit::new(0), 0., 0., 21.);
        for _ in 0..48 {
            tick(&mut r, steering, 0., false);
        }
        let x = r.players[0].x;
        assert!(x > distance && x < 1.78, "{steering} {x}");
        if steering < 0.4 {
            assert!(x < 0.32);
        }
        distance = x;
    }
}
#[test]
fn brake_tap_without_a_turn_cannot_collect_a_slide() {
    let mut r = solo(Kit::new(0), 754., 0., 22.);
    for n in 0..325 {
        let p = tick(
            &mut r,
            0.,
            if (20..28).contains(&n) { 1. } else { 0. },
            false,
        );
        assert_eq!((p.drift.side, p.drift.caught), (0., 0));
    }
}
#[test]
fn a_long_stop_does_not_trigger_a_rescue() {
    let mut r = solo(Kit::new(0), 8., 7.14, 0.);
    for _ in 0..480 {
        tick(&mut r, 1., 1., false);
    }
    let p = r.players[0];
    assert_eq!(p.contact.rewinds + p.contact.reversals, 0);
    assert!(!p.contact.retracing && (p.d - 8.).abs() < 0.1);
}
#[test]
fn the_floor_remains_open_across_the_tape() {
    let mut r = solo(Kit::new(0), 0., 5.92, 16.);
    r.players[0].dx = 5.;
    // Enter the shoulder already rolling outwards. A sideways impulse
    // with an unturned car is scrubbed off by the tyre contact.
    r.players[0].yaw = -r.players[0].velocity().angle;
    let mut farthest = 5.92f32;
    for _ in 0..43 {
        let p = tick(&mut r, 0.74, 0., false);
        farthest = farthest.max(p.x);
        assert!(!p.rubbing && p.contact.count == 0, "{} {}", p.x, p.d);
    }
    assert!(farthest > 7.23, "{farthest}");
}
