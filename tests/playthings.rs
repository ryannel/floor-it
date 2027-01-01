//! The player's way through each fork, exercising the real fixed-step race.
use super::{go, race::*};

fn stage(room: usize, back: bool, kind: Kind, on_line: bool) -> Race {
    let mut r = go(room, false);
    r.returning = back;
    let a = r
        .course_toys()
        .into_iter()
        .flatten()
        .find(|a| a.kind == kind)
        .unwrap();
    let w = r.track();
    let d = a.d - 4.8;
    let x = if on_line {
        a.clean_x()
    } else if a.kind == Kind::Sprinkler {
        5.58
    } else {
        a.x
    };
    let route = if w.inside(d) { x.signum() as i8 } else { 0 };
    r.players[0] = Driver {
        d,
        x,
        route,
        speed: 22.,
        fuel: 0.23,
        ..Driver::default()
    };
    r.players[1].d = 12.;
    r
}
#[test]
fn the_fast_lane_has_a_gap_and_the_model_is_solid_on_both_laps() {
    for back in [false, true] {
        for (room, kind) in [
            (1, Kind::Apple),
            (2, Kind::Sprinkler),
            (2, Kind::Ball),
            (4, Kind::Duck),
        ] {
            for clean in [false, true] {
                let mut r = stage(room, back, kind, clean);
                let a = r
                    .obstacle_ahead(r.players[0])
                    .expect("the route has an early cue");
                assert_eq!(a.kind, kind);
                let target = if clean { a.clean_x() } else { r.players[0].x };
                for _ in 0..188 {
                    let p = r.players[0];
                    let x = if room < 3 {
                        drivers::aim_stick(&p, r.kit[0], r.track(), target, 1.)
                    } else {
                        ((target - p.x - 0.09 * p.dx) * 0.46
                            + r.track().bend(p.d) * 0.002 * p.speed * p.speed)
                            .clamp(-1., 1.)
                    };
                    r.tick([
                        Input {
                            x,
                            gas: 1.,
                            ..Default::default()
                        },
                        Input::default(),
                    ]);
                    assert_eq!((r.players[0].height, r.players[0].launches), (0., 0));
                    if r.players[0].d > r.track().paw + 14. && kind != Kind::Ball {
                        break;
                    }
                }
                let p = r.players[0];
                assert_eq!(
                    p.hits,
                    u32::from(!clean),
                    "{kind:?} return {back} clean {clean}, {}",
                    p.toast
                );
                if clean && kind != Kind::Ball {
                    assert!(p.fuel > 0.418, "{kind:?} {}", p.fuel);
                }
                if clean {
                    assert_eq!(p.contacted, 0);
                } else {
                    assert_ne!(p.contacted, 0);
                }
            }
        }
    }
}

#[test]
fn both_seats_get_the_same_deflection_and_bumpers_soften_it() {
    let mut r = stage(1, false, Kind::Apple, false);
    r.players[0].d = r.course_toys()[0].unwrap().d - 1.42;
    r.players[1] = r.players[0];
    r.players[1].padded = true;
    // Equal longitudinal contact. Keep separate halves of the apple.
    let a = r.course_toys().into_iter().flatten().next().unwrap();
    r.players[0].x = a.x + 1.12;
    r.players[1].x = a.x - 1.12;
    r.tick([Input::default(); 2]);
    assert_eq!((r.players[0].hits, r.players[1].hits), (1, 1));
    assert!(r.players[0].stun > r.players[1].stun && r.players[0].speed < r.players[1].speed);
    assert!(r.deflected[0] > 0.);
    let start = r.course_toys()[0].unwrap();
    for _ in 0..21 {
        r.tick([Input::default(); 2]);
    }
    assert!(r.course_toys()[0].unwrap().d > start.d + 2.);
}

#[test]
fn a_bubble_gets_you_through_a_whole_family_of_ducks() {
    let mut r = stage(4, false, Kind::Duck, false);
    r.players[0].shield = 1.6;
    for _ in 0..120 {
        r.tick([Input::default(); 2]);
    }
    let p = r.players[0];
    assert!(p.shield == 0. && p.hits == 0 && p.contacted != 0);
    assert_eq!(p.launches, 0);
}

#[test]
fn the_gold_hoop_moves_to_the_low_line_on_the_return_flight() {
    for back in [false, true] {
        let mut r = stage(3, back, Kind::Ring, true);
        let ring = r.obstacle_ahead(r.players[0]).unwrap();
        assert_eq!(ring.x > 0., back);
        assert_eq!(ring.y < 0., back);
        let mut level = r.clone();
        let stick = Input {
            y: ring.y.signum(),
            ..Default::default()
        };
        for _ in 0..101 {
            r.tick([stick, Input::default()]);
            level.tick([Input::default(); 2]);
        }
        let p = r.players[0];
        let q = level.players[0];
        assert!(p.gold && !q.gold && p.pads == 1 && q.pads == 0);
        assert!(p.fuel > q.fuel + 0.29 && p.d > q.d + 1.);
        assert_eq!((p.bursts, p.launches, p.hits), (0, 0, 0));
    }
}

#[test]
fn lap_change_cannot_move_a_hazard_in_front_of_a_driver() {
    for room in 1..5 {
        let mut r = go(room, false);
        let w = r.track();
        r.players[0].d = w.length + 2.;
        r.players[1].d = w.paw - 14.;
        r.tick([Input::default(); 2]);
        assert!(!r.back_lap());
        r.players[1].d = w.length - 36.;
        r.tick([Input::default(); 2]);
        assert!(r.back_lap());
        r.start(true);
        assert!(!r.back_lap());
        assert!(r.deflected.iter().all(|v| *v < 0.));
    }
}
#[test]
fn pausing_preserves_both_the_punch_and_the_shared_obstacles() {
    let mut r = stage(4, false, Kind::Duck, true);
    r.players[0].fuel = 1.;
    let z = Input::default();
    r.tick([Input { a: true, ..z }, z]);
    r.tick([Input { pause: true, ..z }, z]);
    assert_eq!(r.stage, Phase::Pause);
    let d = r.course_toys()[4].unwrap().d;
    let time = r.players[0].boost_age;
    for _ in 0..360 {
        r.tick([z; 2]);
    }
    assert!(r.players[0].burn);
    assert_eq!(r.players[0].boost_age, time);
    assert_eq!(r.course_toys()[4].unwrap().d, d);
}
