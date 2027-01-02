#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
mod bedroom;
mod buggy;
#[path = "driving.rs"]
mod drive_tests;
mod horns;
#[path = "../src/keyboard.rs"]
mod keyboard;
#[path = "listening.rs"]
mod listening;
#[path = "../src/marks.rs"]
mod marks;
#[path = "../src/players.rs"]
mod players;
#[path = "playthings.rs"]
mod playthings;
#[path = "../src/powertrain.rs"]
mod powertrain;
#[path = "../src/split.rs"]
mod split;
mod traction;
#[path = "../src/tray.rs"]
mod tray;
#[path = "../tools/tread_check.rs"]
mod tread_check;

fn go(w: usize, extras: bool) -> Race {
    let mut r = Race {
        course: w,
        extras,
        ..Race::two_players()
    };
    r.start(true);
    for _ in 0..380 {
        r.tick([Input::default(); 2]);
    }
    assert_eq!(r.stage, Phase::Run);
    r
}
fn once(r: &mut Race, command: Input) {
    r.tick([command, Input::default()]);
    r.tick([Input::default(); 2])
}
#[test]
fn neutral_pads_and_the_old_toggle_leave_both_drivers_parked() {
    for room in 0..5 {
        let mut r = go(room, false);
        let before = r.players.map(|p| p.d);
        for f in 0..960 {
            let press = Input {
                previous: f == 4,
                ..Input::default()
            };
            r.tick([press, Input::default()]);
        }
        for i in 0..2 {
            let p = r.players[i];
            assert!(
                (p.d - before[i]).abs() < 0.02 && p.speed < 0.03,
                "{room} {i} from {} to {} speed {}",
                before[i],
                p.d,
                p.speed
            );
            assert_eq!(p.power.pedal, 0.);
        }
    }
}
#[test]
fn explicit_pedals_and_steering_finish_all_cars_and_tracks() {
    for course in 0..5 {
        for pair in 0..3 {
            let mut r = go(course, true);
            r.kit[0] = Kit::new(2 * pair);
            r.kit[1] = Kit::new(2 * pair + 1);
            let mut pilots: [Brain; 2] = std::array::from_fn(|i| Brain::start(13, i, r.kit[i]));
            for _ in 0..120 * 112 {
                let pads = std::array::from_fn(|i| pilots[i].drive(&r, i).0);
                r.tick(pads);
                if r.stage == Phase::Results {
                    break;
                }
                for (i, p) in r.players.iter().enumerate() {
                    assert!(
                        p.x.abs() <= if course < 3 { 21. } else { 6.53 }
                            && p.speed.is_finite()
                            && p.height >= 0.
                            && p.height < 14.
                            && p.speed <= 42.,
                        "room {course} pair {pair} seat {i} s {} x {} height {} speed {}",
                        p.d,
                        p.x,
                        p.height,
                        p.speed
                    );
                    if r.track().inside(r.track().wrap(p.d)) {
                        assert_eq!(p.x.signum(), p.route as f32);
                    }
                    let spec = r.kit[i].spec();
                    for t in p.springs.travel {
                        assert!(t >= -spec.drop && t <= spec.up);
                    }
                }
            }
            println!(
                "{} {:0.1}s {:?} {:?}",
                r.track().name,
                r.elapsed,
                r.players.map(|p| p.finish),
                r.players.map(|p| p.launches)
            );
            assert_eq!(r.stage, Phase::Results);
            assert!(r.players[..2].iter().all(|p| p.finish.is_some()));
        }
    }
}
#[test]
fn two_people_pick_the_same_car_then_have_independent_glass_lights_and_wheels() {
    let mut r = Race::two_players();
    let z = Input::default();
    r.tick([z, Input { x: -1., ..z }]);
    r.tick([z; 2]);
    r.tick([Input { a: true, ..z }; 2]);
    assert_eq!(r.stage, Phase::Map);
    assert_eq!(r.kit[0].toy, r.kit[1].toy);
    r.tick([z; 2]);
    once(&mut r, Input { a: true, ..z });
    assert_eq!(r.stage, Phase::Grid);
    for _ in 0..378 {
        r.tick([z; 2])
    }
    for _ in 0..76 {
        r.tick([
            Input {
                lights: true,
                x: -1.,
                a: true,
                ..z
            },
            Input { brake: 1., ..z },
        ])
    }
    let [p, q, ..] = r.players;
    assert!(
        p.springs.lift > 0.98
            && q.springs.lift < 0.01
            && q.springs.brake > 0.91
            && p.springs.brake < 0.1
    );
    assert!(
        // Full thumb travel at speed is no longer full steering lock. Test
        // the actual turn, axle motion and stationary car independently.
        p.springs.rack > 0.15
            && p.yaw > 0.11
            && p.x < -2.72
            && q.springs.rack.abs() < 0.03
            && q.speed < 0.1
            && p.springs.spin[1] != q.springs.spin[1],
        "{:?}",
        (
            p.springs.rack,
            p.springs.spin[1],
            q.springs.spin[1],
            p.x,
            p.speed,
            p.yaw
        )
    );
}
#[test]
fn catchup_offers_a_real_way_back_and_just_braking_stops() {
    let mut r = go(0, false);
    let z = Input::default();
    let mut pair = [Brain::start(1, 0, r.kit[0]), Brain::start(1, 1, r.kit[1])];
    // Let the slower launch reach the same 26-unit gap as the earlier motor.
    for _ in 0..360 {
        if r.players[0].d - r.players[1].d > 26. {
            break;
        }
        r.tick([
            Input {
                gas: 1.,
                a: false,
                b: false,
                ..pair[0].drive(&r, 0).0
            },
            Input { brake: 1., ..z },
        ]);
    }
    assert!(r.players[1].speed < 0.001);
    let behind = r.players[0].d - r.players[1].d;
    assert!(behind > 25.);
    let first = r.players[0].d;
    let mut closest = behind;
    for _ in 0..1200 {
        let old = r.players[1].d;
        let control = std::array::from_fn(|i| Input {
            gas: 1.,
            a: i == 1,
            b: false,
            ..pair[i].drive(&r, i).0
        });
        r.tick(control);
        assert!(r.players[1].d - old < 0.62);
        closest = closest.min(r.players[0].d - r.players[1].d)
    }
    assert!(r.players[0].d > first + 152.);
    assert!(closest < 8., "from {behind} to {closest}");
}
#[test]
fn pause_freezes_inputs_and_holding_boost_does_not_repeat() {
    let mut r = go(1, false);
    let z = Input::default();
    once(&mut r, Input { pause: true, ..z });
    assert_eq!(r.stage, Phase::Pause);
    let before = r.clock;
    let pos = r.players[0].d;
    for _ in 0..36 {
        r.tick([z; 2]);
    }
    assert_eq!((r.clock, r.players[0].d), (before, pos));
    once(&mut r, Input { b: true, ..z });
    let full_cycle = r.kit[0].burn_time() + race::charge::REST + 0.5;
    for _ in 0..(full_cycle / STEP).ceil() as usize {
        r.tick([Input { a: true, ..z }, z]);
        let p = r.players[0];
        assert!((0.0..=1.).contains(&p.fuel));
        assert_eq!(p.bursts, 1);
    }
    assert!(r.players[0].charged());
    r.tick([z; 2]);
    // Do not rely on the current apple position to exercise this edge case.
    r.players[0].stun = 0.342;
    r.tick([Input { a: true, ..z }, z]);
    assert!(!r.players[0].burn);
    for _ in 0..44 {
        r.tick([z; 2]);
    }
    assert!(
        !r.players[0].burn,
        "no delayed launch after the driver let go"
    );
    r.tick([Input { a: true, ..z }, z]);
    assert!(r.players[0].burn);
    assert_eq!(r.players[0].bursts, 2);
}
#[test]
fn setup_button_never_changes_a_race_even_in_the_air() {
    for course in 0..5 {
        let mut r = go(course, true);
        let mut plain = r.clone();
        let mut drivers: [Brain; 2] = std::array::from_fn(|i| Brain::start(7, i, r.kit[i]));
        // Include the full two-lap field. Faster or slower guests
        // change when the last car arrives, never which buttons launch it.
        for t in 0..120 * 128 {
            let keys = std::array::from_fn(|i| Input {
                a: false,
                b: false,
                ..drivers[i].drive(&plain, i).0
            });
            let mut altered = keys;
            altered[0].setup = t % 11 == 0;
            altered[1].setup = t % 13 < 11;
            r.tick(altered);
            plain.tick(keys);
            for i in 0..r.active() {
                let a = r.players[i];
                let b = plain.players[i];
                assert_eq!(
                    (a.d, a.x, a.speed, a.height, a.vy, a.bursts, a.launches),
                    (b.d, b.x, b.speed, b.height, b.vy, b.bursts, b.launches),
                    "at {t} in room {course}"
                );
            }
            if r.stage == Phase::Results {
                break;
            }
        }
        assert_eq!(r.stage, Phase::Results);
        assert!(r.players[..2].iter().all(|p| p.bursts == 0));
    }
}
#[test]
fn a_ramp_lip_is_the_only_launch_source_and_landing_is_single() {
    let z = Input::default();
    let mut ramps = 0;
    for course in 0..5 {
        let mut r = go(course, false);
        for j in r.track().jumps {
            ramps += 1;
            r.players[0] = Driver {
                x: j.x,
                d: j.lip - 1.6,
                speed: 24.,
                ..Default::default()
            };
            r.players[1].d = 0.;
            let mut up = false;
            let mut down = false;
            for t in 0..171 {
                let b = r.players[0];
                r.tick([
                    Input {
                        setup: t % 8 == 0,
                        ..z
                    },
                    z,
                ]);
                let p = r.players[0];
                if p.launches > b.launches {
                    assert!(!up && b.d <= j.lip && p.d > j.lip && p.vy > 5.);
                    up = true;
                }
                if up && p.grounded() {
                    down = true
                }
                if down {
                    assert!(p.vy <= 0. && p.launches == 1);
                }
            }
            assert!(up && down, "room {course} lip {}", j.lip);
        }
    }
    assert!(ramps >= 4);
    let mut p = Driver {
        speed: 23.,
        ..Default::default()
    };
    assert!(p.bump(12., 1.));
    assert_eq!((p.height, p.vy, p.launches), (0., 0., 0));
}
#[test]
fn continuously_metered_boost_reserves_the_unused_part_and_resumes_on_hold() {
    for toy in 0..20 {
        let k = if toy < 6 {
            Kit::new(toy)
        } else {
            Kit::guest(toy - 6)
        };
        let mut p = Driver {
            fuel: 1.,
            ..Default::default()
        };
        for _ in 0..48 {
            p.powering(k, true, 0.);
        }
        let saved = p.fuel;
        assert!(p.burn && (saved - (1. - 0.4 / k.burn_time())).abs() < 0.00002);
        p.powering(k, false, 0.);
        assert!(!p.burn && p.fuel == saved);
        for _ in 0..14 {
            p.powering(k, true, 0.);
            assert!(!p.burn);
        }
        for _ in 0..12 {
            p.powering(k, true, 0.);
        }
        assert!(p.burn && p.fuel < saved && p.bursts == 2);
        p.powering(k, true, 0.74);
        assert!(!p.burn);
        let stopped = p.fuel;
        for _ in 0..61 {
            p.powering(k, false, 0.);
        }
        assert!(p.fuel > stopped && p.fuel < 1.);
        let full = p.fuel;
        let mut ticks = 0;
        while p.fuel > 0. && ticks < 450 {
            p.powering(k, true, 0.);
            assert!(p.burn && (0.0..=1.).contains(&p.meter(k)));
            ticks += 1;
        }
        assert!((STEP * ticks as f32 - full * k.burn_time()).abs() < 1.01 * STEP);
        for _ in 0..120 {
            p.powering(k, true, 0.);
        }
        assert!(!p.burn && p.fuel > 0.09 && p.bursts == 3);
        p.powering(k, false, 0.);
        p.powering(k, true, 0.);
        assert!(p.burn && p.bursts == 4);
    }
}
#[test]
fn hold_through_green_to_launch_and_lift_to_cancel() {
    let z = Input::default();
    let a = Input { a: true, ..z };
    let mut r = Race::two_players();
    r.start(true);
    while !r.launch_window() {
        r.tick([z; 2]);
    }
    r.tick([a; 2]);
    while r.stage == Phase::Grid {
        assert!(r.players[..2].iter().all(|p| p.charged() && p.bursts == 0));
        r.tick([a, z]);
    }
    r.tick([a, z]);
    assert!(r.players[0].burn && r.players[0].bursts == 1);
    assert!(!r.players[1].burn && r.players[1].bursts == 0);
}
#[test]
fn menu_confirm_is_consumed_and_partial_tanks_can_fire() {
    let z = Input::default();
    let a = Input { a: true, ..z };
    let mut r = Race::two_players();
    r.start(true);
    for _ in 0..411 {
        r.tick([a; 2]);
    }
    assert_eq!(r.stage, Phase::Run);
    assert!(r.players[..2].iter().all(|p| p.bursts == 0 && p.charged()));
    r.tick([z; 2]);
    r.players[0].fuel = 0.18;
    r.players[1].fuel = 0.68;
    r.tick([a; 2]);
    assert!(r.players[..2].iter().all(|p| p.burn && p.bursts == 1));
    r.tick([z; 2]);
    assert!(r.players[..2].iter().all(|p| !p.burn && p.fuel > 0.16));
}
#[test]
fn recovery_prevents_a_single_impact_from_counting_twice() {
    let mut p = Driver {
        speed: 20.,
        ..Driver::default()
    };
    assert!(p.bump(16., 1.));
    assert!(!p.bump(16., 1.));
    assert_eq!(p.hits, 1);
}
#[test]
fn the_rollers_drive_the_real_mechanisms_and_leave_the_other_choice_intact() {
    let z = Input::default();
    let mut r = Race::two_players();
    let other = r.kit[1];
    once(&mut r, Input { inspect: true, ..z });
    assert_eq!(r.stage, Phase::Bench);
    for k in 0..6 {
        assert_eq!(r.kit[0].toy, k);
        let spec = suspension::TOYS[k];
        let lamps = r.bench.lights;
        once(&mut r, Input { lights: true, ..z });
        for j in 0..4 {
            let ang = r.bench.springs.spin;
            for step in 0..69 {
                r.tick([
                    Input {
                        a: true,
                        setup: step < 60,
                        ..z
                    },
                    z,
                ]);
                let b = r.bench;
                for i in 0..4 {
                    let travel = b.springs.travel[i];
                    assert!((-spec.drop..=spec.up).contains(&travel));
                    assert!(b.springs.wheel(spec, i) >= spec.radius(i) + b.platforms[i] - 0.0002);
                }
            }
            let b = r.bench;
            assert_eq!(b.lifted, j);
            assert!(b.platforms[j] > 0.089);
            assert_ne!(b.springs.spin, ang);
            assert_eq!(b.springs.lift > 0.9, !lamps);
            assert!(b.springs.roll.abs() > 0.003);
            r.tick([z; 2]);
            assert!(r.bench.springs.brake > 0.1);
            for _ in 0..111 {
                r.tick([z; 2]);
            }
        }
        once(&mut r, Input { gear: true, ..z });
    }
    once(&mut r, Input { b: true, ..z });
    assert_eq!(r.kit[1], other);
    assert_eq!(r.stage, Phase::Box);
}
#[test]
fn you_can_dodge_the_swipe_or_take_the_other_road() {
    let z = Input::default();
    for (lane, steer) in [(3.68, false), (3.68, true), (-3.68, false)] {
        let mut r = go(0, false);
        let paw = r.track().paw;
        r.players[0].x = lane;
        r.players[0].d = paw - 24.1;
        r.players[0].speed = 23.5;
        r.players[0].repose(r.track(), r.kit[0]);
        let mut warned = false;
        let mut reward = false;
        let mut touched = false;
        for _ in 0..198 {
            let p = r.players[0];
            warned |= r.paw_warning(p);
            let target = if steer && r.paw_warning(p) {
                1.64
            } else {
                lane
            };
            let x = drivers::aim_stick(&p, r.kit[0], r.track(), target, 1.);
            r.tick([Input { x, gas: 1., ..z }, z]);
            assert_eq!(r.players[0].vy, 0.);
            reward |= r.players[0].pad_flash > 0.;
            touched |= r.players[0].hits > 0;
        }
        assert_eq!(warned, lane > 0.);
        assert_eq!(touched, lane > 0. && !steer, "lane {lane} steered {steer}");
        assert_eq!(reward, steer);
    }
}
#[test]
fn one_physical_ruler_opens_for_leader_and_chaser_without_a_seat_filter() {
    let mut r = go(0, false);
    let s = r.track().bridge;
    for i in 0..2 {
        let p = &mut r.players[i];
        p.d = s - 1. - i as f32 * 17.;
        p.x = 3.831;
        p.speed = 23.46;
    }
    let mut used = [false; 2];
    for _ in 0..594 {
        let a = std::array::from_fn(|i| Input {
            x: drivers::aim_stick(&r.players[i], r.kit[i], r.track(), 3.72, 1.),
            gas: 1.,
            ..Default::default()
        });
        r.tick(a);
        for i in 0..2 {
            used[i] |= r.players[i].shortcut;
        }
        if r.players[1].shortcut || r.players[0].shortcut {
            assert_eq!(fold(r.bridge_clock), 1.);
        }
    }
    assert_eq!(used, [true, true]);
    assert_eq!(r.leader, 0);
    assert!(!r.players[1].shortcut);
}
#[test]
fn the_ruler_reopens_smoothly_for_a_late_starter_and_waits_for_a_stopped_car() {
    let r = go(0, false);
    let w = r.track();
    for clock in [4.899, 5.1, 5.4, 6.12, 12.] {
        let mut game = r;
        game.bridge_clock = clock;
        game.bridge_lap = 0;
        game.players[1].d = w.bridge + 0.25;
        game.players[1].x = 0.;
        let old = fold(clock);
        game.tick([Input::default(); 2]);
        assert!((old - fold(game.bridge_clock)).abs() < 0.001);
        for _ in 0..800 {
            game.tick([Input::default(); 2]);
        }
        let p = game.players[1];
        assert!((p.d - w.bridge - 0.25).abs() < 0.12, "moved parked car");
        assert!(game.crossing(p));
        assert_eq!(fold(game.bridge_clock), 1.);
    }
}
#[test]
fn all_five_cup_rounds_preserve_the_roster_and_score_once() {
    let mut r = Race::two_players();
    let z = Input::default();
    let accept = Input { a: true, ..z };
    r.tick([accept; 2]);
    assert_eq!(r.stage, Phase::Map);
    r.tick([z; 2]);
    once(&mut r, Input { y: 1., ..z });
    assert!(r.cup);
    let kit = [r.kit[0], r.kit[1]];
    let mut earned = 0u16;
    let mut roster = None;
    for room in 0..5 {
        once(&mut r, accept);
        assert_eq!(r.course, room);
        assert_eq!(r.laps(), 1);
        assert_eq!(r.stage, Phase::Grid);
        assert_eq!(kit, r.kit[..2]);
        assert_eq!(
            *roster.get_or_insert(r.kit),
            r.kit,
            "Every cup entrant keeps one identity for the whole series"
        );
        let mut drivers: [Brain; 2] = std::array::from_fn(|i| Brain::start(8, i, r.kit[i]));
        for _ in 0..120 * 62 {
            let keys = std::array::from_fn(|i| {
                if r.stage == Phase::Run {
                    drivers[i].drive(&r, i).0
                } else {
                    z
                }
            });
            r.tick(keys);
            if r.stage == Phase::Results {
                break;
            }
        }
        assert_eq!(r.stage, Phase::Results);
        for _ in 0..65 {
            r.tick([z; 2]);
        }
        earned += 11;
        assert_eq!(r.total.iter().sum::<u16>(), earned);
        assert_eq!(r.more(), room < 4);
    }
    once(&mut r, accept);
    assert_eq!(r.total, [0; SLOTS]);
    assert_eq!(r.course, 0);
}
#[test]
fn the_cat_cue_leaves_time_to_steer() {
    // At 120 Hz. Try reading the hint immediately or after a short hesitation.
    for toy in 0..6 {
        for speed in [19.5, 23., 28., 33.] {
            for delay in [0_u32, 14, 26, 34] {
                let mut r = go(0, false);
                let paw = r.track().paw;
                r.kit[0] = Kit::new(toy);
                r.players[0].x = 3.92;
                r.players[0].d = paw - 28.;
                r.players[0].speed = speed;
                let mut hint = None;
                let mut dodged = false;
                for t in 0..229 {
                    let p = r.players[0];
                    if r.paw_warning(p) && hint.is_none() {
                        hint = Some(t)
                    }
                    let steer = hint.is_some_and(|start| start + delay <= t) && r.paw_warning(p);
                    dodged |= steer;
                    r.tick([
                        Input {
                            x: if steer { -0.76 } else { 0. },
                            ..Default::default()
                        },
                        Input::default(),
                    ]);
                    if r.players[0].d > paw + 5.0 {
                        break;
                    }
                }
                let p = r.players[0];
                assert!(
                    dodged && p.hits == 0,
                    "toy {toy}, start {speed}, reaction {delay}/120, hint {hint:?}, {}, hits {}",
                    p.toast,
                    p.hits
                );
            }
        }
    }
}

#[test]
fn airborne_bumps_respect_visible_altitude() {
    let z = Input::default();
    let mut r = go(3, false);
    for (i, p) in r.players[..2].iter_mut().enumerate() {
        p.x = 0.;
        p.d = 34. - i as f32 * 2.67;
        p.speed = 21.;
        p.elevation = if i == 0 { 3.4 } else { -2.6 };
    }
    for _ in 0..6 {
        r.tick([Input { y: 1., ..z }, Input { y: -1., ..z }]);
    }
    assert_eq!(r.players[1].hits, 0);
    assert!(r.players.iter().take(2).all(|p| p.x.abs() < 0.25));
}

#[test]
fn the_rear_axle_uses_its_own_radius_for_contact_and_spin() {
    use suspension::{Road, Springs};
    for d in suspension::TOYS {
        let mut s = Springs::default();
        for _ in 0..24 {
            s.advance(
                d,
                Road {
                    speed: 4.,
                    ..Default::default()
                },
                STEP,
            );
        }
        for j in 0..4 {
            assert!((s.spin[j] * d.radius(j) - 0.8).abs() < 0.0001);
            assert!((s.wheel(d, j) - d.radius(j)).abs() < 0.0001);
        }
        if d.rear_ratio > 1. {
            assert!(s.spin[2] < s.spin[0])
        }
    }
}
#[test]
fn route_advice_takes_priority_and_tracks_the_inside_lane() {
    let mut r = go(0, false);
    let w = r.track();
    let mut p = r.players[1];
    p.d = w.paw - 31.;
    p.speed = 26.;
    p.x = 3.;
    p.route = 1;
    p.toast = "Nudged!";
    p.say = 1.;
    r.players[1] = p;
    assert_eq!(r.guide(1), Some(Guide::Cat));
    r.players[1].d = w.paw - 17.;
    assert_eq!(r.guide(1), Some(Guide::Cat));
    r.players[1].x = 1.86;
    assert_eq!(r.guide(1), Some(Guide::Inside));
    r.players[1].pad_flash = 0.93;
    r.players[1].d = w.paw + 2.;
    assert_eq!(r.guide(1), Some(Guide::Cleared));
    r.players[0].d = w.bridge - 23.;
    r.players[1].d = w.bridge - 26.;
    assert_eq!(r.guide(0), Some(Guide::Release));
    assert_eq!(r.guide(1), Some(Guide::Ruler));
    r.bridge_clock = 0.79;
    r.bridge_lap = 0;
    r.leader = 0;
    r.players[0].d = w.bridge + 21.;
    for s in 1..21 {
        r.players[1].d = w.bridge + s as f32;
        assert_eq!(r.guide(1), Some(Guide::Open));
        assert_ne!(r.guide(0), Some(Guide::Open));
    }
}
#[test]
fn the_paw_retracts_before_it_reaches_the_chase_camera() {
    for toy in 0..6 {
        for speed in [19.5, 23., 28., 33., 40.] {
            for dodge in [false, true] {
                for boost in [false, true] {
                    let mut r = go(0, false);
                    let paw = r.track().paw;
                    r.kit[0] = Kit::new(toy);
                    // Boot a rolling start at the gate. Retaining first
                    // gear and the grid's stationary wheels was a brake test.
                    r.players[0] = Driver {
                        x: 3.92,
                        d: paw - 28.,
                        speed,
                        fuel: 1.,
                        clean: 1.,
                        ..Default::default()
                    };
                    r.players[0].repose(r.track(), r.kit[0]);
                    let mut clear = false;
                    for _ in 0..660 {
                        let p = r.players[0];
                        let target = if dodge && r.paw_warning(p) {
                            1.64
                        } else {
                            3.92
                        };
                        let x = drivers::aim_stick(&p, r.kit[0], r.track(), target, 1.);
                        r.tick([
                            Input {
                                x,
                                gas: 1.,
                                a: boost,
                                ..Default::default()
                            },
                            Input::default(),
                        ]);
                        let p = r.players[0];
                        let passed = p.d - paw;
                        if passed >= 4.0 {
                            assert!(
                                r.paw_reach() < 0.2 && !r.paw_warning(p),
                                "car {toy} speed {speed} steered {dodge} boost {boost} reach {} at {}",
                                r.paw_reach(),
                                passed
                            );
                        }
                        if passed > 12. {
                            clear = true;
                            break;
                        }
                    }
                    assert!(
                        clear,
                        "car={toy} entry={speed} steer={dodge} boost={boost} end={:?}",
                        (
                            r.players[0].d - paw,
                            r.players[0].x,
                            r.players[0].speed,
                            r.players[0].yaw
                        )
                    );
                }
            }
        }
    }
}
#[test]
fn each_player_can_choose_a_seat_without_moving_the_other_camera_or_car() {
    let z = Input::default();
    for course in 0..5 {
        let mut r = go(course, true);
        let mut control = go(course, true);
        let car = r.kit[1];
        for tick in 0..390 {
            let p1 = (20..=94).contains(&tick);
            let p2 = (43..=132).contains(&tick) || (191..209).contains(&tick);
            r.tick([Input { view: p1, ..z }, Input { gear: p2, ..z }]);
            control.tick([z; 2]);
            assert_eq!(r.onboard, [tick >= 20, (43..191).contains(&tick)]);
            for i in 0..r.active() {
                assert_eq!(r.players[i].d, control.players[i].d);
                assert_eq!(r.players[i].x, control.players[i].x);
            }
            assert_eq!(r.kit[1], car);
        }
        once(&mut r, Input { pause: true, ..z });
        assert_eq!(r.stage, Phase::Pause);
        assert!(r.onboard[0]);
        once(&mut r, Input { pause: true, ..z });
        assert!(r.onboard[0]);
        once(&mut r, Input { gear: true, ..z });
        assert!(!r.onboard[0]);
    }
}
#[test]
fn dimming_the_room_and_powering_the_lamps_are_independent() {
    let z = Input::default();
    let mut r = Race::two_players();
    r.tick([z, Input { inspect: true, ..z }]);
    assert_eq!(r.bench.owner, 1);
    let dark = Input { rear: true, ..z };
    r.tick([dark, z]);
    assert!(!r.bench.evening);
    for _ in 0..89 {
        r.tick([z, dark]);
    }
    assert!(r.bench.evening);
    assert_eq!(r.bench.dim, 1.);
    assert!(!r.bench.lights);
    r.tick([
        z,
        Input {
            lights: true,
            gear: true,
            ..z
        },
    ]);
    for _ in 0..68 {
        r.tick([z, z]);
    }
    assert!(r.bench.lights);
    assert_eq!(r.bench.springs.lift, 1.);
    assert_eq!(r.bench.dim, 1.);
    r.tick([z, dark]);
    for _ in 0..80 {
        r.tick([z, z]);
    }
    assert_eq!(r.bench.dim, 0.);
    assert!(r.bench.lights);
    r.tick([z, Input { b: true, ..z }]);
    assert_eq!(r.stage, Phase::Box);
}
#[test]
fn the_bench_has_six_interior_views_and_the_driver_can_look_around() {
    let z = Input::default();
    let mut r = Race::default();
    once(&mut r, Input { inspect: true, ..z });
    assert_eq!(r.stage, Phase::Bench);
    assert!(!r.bench.inside);
    once(&mut r, Input { view: true, ..z });
    let parked = r.bench.yaw;
    for toy in 0..6 {
        assert_eq!(r.kit[0].toy, toy);
        let spec = suspension::TOYS[toy];
        assert_eq!(spec.dials.len(), if toy == 2 || toy == 5 { 2 } else { 3 });
        for pin in spec.dials {
            assert!(pin[2] < spec.steering[2]);
            assert!(pin.iter().all(|n| n.is_finite()));
        }
        assert!(r.bench.inside);
        for _ in 0..55 {
            r.tick([
                Input {
                    x: 1.,
                    y: -1.,
                    a: true,
                    ..z
                },
                z,
            ]);
        }
        assert!(r.bench.glance[0] > 1.31 && r.bench.glance[1] < -0.44);
        assert!(r.bench.speed > 2.);
        assert_eq!(parked, r.bench.yaw);
        for _ in 0..55 {
            r.tick([z; 2]);
        }
        assert!(r.bench.glance[0].abs() < 0.005);
        assert!(r.bench.glance[1].abs() < 0.005);
        once(&mut r, Input { gear: true, ..z });
    }
    once(&mut r, Input { view: true, ..z });
    assert!(!r.bench.inside);
    assert_eq!(r.bench.glance, [0.; 2]);
}
#[test]
fn checking_behind_has_a_momentary_camera_on_the_correct_screen() {
    let z = Input::default();
    for course in 0..5 {
        let mut r = go(course, true);
        r.tick([z, Input { gear: true, ..z }]);
        for _ in 0..36 {
            r.tick([Input { rear: true, ..z }, z]);
            assert!(r.looking_back(0));
            assert!(!r.looking_back(1));
            assert!(r.seated(1));
            assert_eq!(r.cockpit(1), course < 3);
            assert!(!r.cockpit(0));
        }
        r.tick([z, Input { rear: true, ..z }]);
        assert!(!r.looking_back(0));
        assert!(r.looking_back(1));
        assert!(!r.seated(1));
        assert!(!r.cockpit(1));
        r.tick([z; 2]);
        assert!(!r.looking_back(1));
        assert!(r.seated(1));
        assert_eq!(r.cockpit(1), course < 3);
    }
}
#[test]
fn the_wake_reaches_an_adjacent_toy_only_on_the_same_path() {
    let mut setup = go(0, false);
    setup.players[0].d = 38.;
    setup.players[1].d = 29.;
    setup.players[0].x = -1.55;
    setup.players[1].x = 1.55;
    for p in &mut setup.players[..2] {
        p.draft = 0.;
        p.tow = 0.;
        p.route = 0;
        p.height = 0.;
        p.shortcut = false;
    }
    let sample = |other: Driver| {
        let mut r = setup.clone();
        r.players[0] = other;
        r.tick([Input::default(); 2]);
        assert_eq!(r.players[0].draft, 0.);
        r.players[1].draft
    };
    let road = setup.players[0];
    let adjacent = sample(road);
    let aligned = sample(Driver { x: 1.55, ..road });
    assert!(adjacent > 0. && aligned > adjacent);
    assert_eq!(sample(Driver { x: -3., ..road }), 0.);
    assert_eq!(
        sample(Driver {
            height: 3.2,
            ..road
        }),
        0.
    );
    assert_eq!(sample(Driver { route: 1, ..road }), 0.);
    assert_eq!(
        sample(Driver {
            shortcut: true,
            ..road
        }),
        0.
    );
}

#[test]
fn extra_charge_goes_to_the_trailer_without_holding_the_leader_back() {
    let mut close = go(0, false);
    for (i, p) in close.players[..2].iter_mut().enumerate() {
        p.d = 64. - 2. * i as f32;
        p.x = if i == 0 { -3. } else { 3. };
        p.tow = 0.;
        p.draft = 0.;
        p.fuel = 0.1;
    }
    let mut far = close.clone();
    far.players[1].d = 28.;
    let idle = [Input::default(); 2];
    close.tick(idle);
    far.tick(idle);
    assert_eq!(close.players[0].d, far.players[0].d);
    assert_eq!(close.players[0].speed, far.players[0].speed);
    assert_eq!(close.players[0].fuel, far.players[0].fuel);
    assert_eq!(close.players[1].tow, 0.);
    assert!(far.players[1].tow > 0. && far.players[1].fuel > close.players[1].fuel);
}
#[test]
fn the_direction_of_a_rear_bump_is_independent_of_the_seat() {
    for lead in [0, 1] {
        for offset in [-0.31, 0.31] {
            let mut r = go(0, false);
            r.players[lead] = Driver {
                d: 39.,
                x: offset,
                speed: 21.,
                ..Driver::default()
            };
            r.players[1 - lead] = Driver {
                d: 36.56,
                x: -offset,
                speed: 31.,
                fuel: 1.,
                ..Driver::default()
            };
            let mut keys = [Input::default(); 2];
            keys[1 - lead].a = true;
            r.tick(keys);
            let hit = r.players[lead];
            assert_eq!(hit.hits, 1);
            assert!(
                hit.dx * offset > 0.,
                "Seat {lead} pushed toward the car that hit it from behind at {offset}"
            );
            assert_eq!(r.players[1 - lead].hits, 0);
        }
    }
}
#[test]
fn companion_tag_stays_in_the_correct_view_and_on_the_same_route() {
    let mut r = go(3, false);
    r.onboard = [true, false];
    r.players[0].x = -1.24;
    r.players[1].x = 1.16;
    r.players[1].d = r.players[0].d + 1.4;
    r.players[1].elevation = 1.;
    let (side, dy, alpha) = r.alongside(0).unwrap();
    assert!(side == 1. && dy > 0.9 && alpha > 0.98);
    assert!(r.alongside(1).is_none());
    r.onboard[1] = true;
    assert_eq!(r.alongside(1).unwrap().0, -1.);
    r.players[1].route = 1;
    assert!(r.alongside(0).is_none());
    r.players[1].route = 0;
    r.players[1].d += 9.;
    assert!(r.alongside(0).is_none());
    r.players[1].d -= 9.;
    r.tick([
        Input {
            rear: true,
            ..Input::default()
        },
        Input::default(),
    ]);
    assert!(r.alongside(0).is_none() && r.alongside(1).is_some());
    r.cpu = true;
    assert!(r.alongside(0).is_none() && r.alongside(1).is_none());
}
#[test]
fn the_cup_belongs_to_the_points_leader_and_tied_players_share_it() {
    let mut r = go(4, true);
    r.stage = Phase::Results;
    r.cup = true;
    for (i, p) in r.players.iter_mut().enumerate() {
        p.place = i + 1;
        p.finish = Some(18. + i as f32);
    }
    r.total[..4].copy_from_slice(&[11, 19, 10, 15]);
    assert_eq!(r.sorted()[..4], [0, 1, 2, 3]);
    assert_eq!(r.results_order()[..4], [1, 3, 0, 2]);
    assert_eq!(r.result_title(0), "3rd overall");
    assert_eq!(r.result_title(1), "Cup winner!");
    r.total[..4].copy_from_slice(&[18, 18, 14, 5]);
    assert_eq!(r.result_rank(0), 1);
    assert_eq!(r.result_rank(1), 1);
    assert_eq!(r.result_title(0), "Shared cup!");
    assert_eq!(r.result_title(1), "Shared cup!");
    assert_eq!(r.result_rank(2), 3);
    r.extras = false;
    r.total[..4].copy_from_slice(&[13, 14, 99, 14]);
    assert_eq!(r.result_title(1), "Cup winner!");
    r.course = 3;
    assert_eq!(r.result_title(0), "Room win!");
    assert_eq!(r.result_rank(1), 1);
    assert_eq!(r.results_order()[..2], [1, 0]);
    assert_eq!(r.result_title(1), "2nd this room");
    assert_eq!(r.room_points(0), 5);
    assert_eq!(r.room_points(1), 3);
    r.players[1].finish = None;
    assert_eq!(r.room_points(1), 0);
    r.cup = false;
    assert_eq!(r.result_rank(1), 2);
    assert_eq!(r.result_title(0), "You won!");
}
#[test]
fn the_same_car_races_identically_for_either_player() {
    let z = Input::default();
    let mut r = Race::two_players();
    let button = Input { x: -1., ..z };
    // Menu and inspection controls cannot change the car's tuning.
    r.tick([
        Input {
            gear: true,
            setup: true,
            ..z
        },
        button,
    ]);
    r.tick([z; 2]);
    r.tick([z, Input { springs: true, ..z }]);
    r.tick([z; 2]);
    let pair = [r.kit[0], r.kit[1]];
    assert_eq!(pair[0].toy, pair[1].toy);
    assert_eq!(pair[0], pair[1]);
    r.tick([Input { x: 1., ..z }; 2]);
    r.tick([z; 2]);
    assert_eq!(r.kit[0], Kit::new(1));
    assert_eq!(r.kit[1], Kit::new(1));
    r.tick([button; 2]);
    r.tick([z; 2]);
    assert_eq!(r.kit[..2], pair);
    for seat in 0..2 {
        let mut tap = |key| {
            let mut keys = [z; 2];
            keys[seat] = key;
            r.tick(keys);
            r.tick([z; 2]);
        };
        tap(Input { inspect: true, ..z });
        for _ in 0..6 {
            tap(Input { gear: true, ..z });
        }
        tap(Input { b: true, ..z });
        assert_eq!(r.stage, Phase::Box);
        assert_eq!(r.kit[..2], pair);
    }
}

#[test]
fn a_solo_guest_borrows_then_returns_player_twos_seat() {
    let z = Input::default();
    let mut r = Race::two_players();
    r.tick([z, Input { x: 1., ..z }]);
    r.tick([z; 2]);
    let saved = r.kit[1];
    once(&mut r, Input { north: true, ..z });
    assert_eq!((r.stage, r.humans()), (Phase::Box, 1));
    once(&mut r, Input { a: true, ..z });
    assert_eq!(r.stage, Phase::Map);
    once(&mut r, Input { a: true, ..z });
    assert_eq!(r.stage, Phase::Grid);
    once(&mut r, Input { pause: true, ..z });
    assert_eq!(r.stage, Phase::Pause);
    once(&mut r, Input { x: -1., ..z });
    once(&mut r, Input { a: true, ..z });
    assert_eq!(r.stage, Phase::Box);
    assert_eq!(r.humans(), 1);
    once(&mut r, Input { north: true, ..z });
    assert_eq!(r.humans(), 2);
    assert_eq!(r.kit[1], saved);
}
#[test]
fn the_twenty_two_pins_have_nineteen_manual_controls_and_three_linked_shafts() {
    let z = Input::default();
    let mut r = Race::default();
    let trigger = Input { inspect: true, ..z };
    // A held trigger opens the bench only. No accidental toggle on entry.
    for _ in 0..28 {
        r.tick([trigger, z]);
    }
    r.tick([z; 2]);
    for (toy, n) in [4, 5, 1, 4, 4, 1].into_iter().enumerate() {
        let spec = suspension::TOYS[toy];
        assert_eq!(r.stage, Phase::Bench);
        assert_eq!(r.kit[0].toy, toy);
        assert_eq!(Bench::panel_count(toy), n);
        assert!(spec.joints[n..].iter().all(|j| j.ratio != 0.));
        assert_eq!(r.bench.stroke, [0.; 5]);
        for i in 0..n {
            assert_eq!(r.bench.selected, i);
            let u = Input { panel: [0, 1], ..z };
            once(&mut r, u);
            for _ in 0..105 {
                r.tick([z, z]);
            }
            assert_eq!(r.bench.open_amount(i), 1.);
            assert_eq!(r.bench.latches.iter().filter(|x| **x).count(), 1);
            once(
                &mut r,
                Input {
                    panel: [0, -1],
                    ..z
                },
            );
            for _ in 0..95 {
                r.tick([z, z]);
            }
            assert_eq!(r.bench.open_amount(i), 0.);
            once(&mut r, Input { panel: [1, 0], ..z });
        }
        assert_eq!(r.bench.selected, 0);
        for _ in 0..120 {
            r.tick([trigger, z]);
        }
        assert!(r.bench.all(toy));
        for j in 0..n {
            assert_eq!(r.bench.open_amount(j), 1.);
        }
        r.tick([z, z]);
        once(&mut r, trigger);
        for _ in 0..24 {
            r.tick([z, z]);
        }
        let mid = r.bench.open_amount(0);
        assert!(mid > 0. && mid < 1.);
        once(&mut r, trigger);
        assert!((r.bench.open_amount(0) - mid).abs() < 0.05);
        once(&mut r, Input { gear: true, ..z });
    }
    assert_eq!(r.kit[0].toy, 0);
    once(&mut r, Input { b: true, ..z });
    assert_eq!(r.stage, Phase::Box);
}

#[test]
fn gears_do_not_reverse_at_a_wheel_angle_wrap() {
    let mut b = Bench::open(0);
    let z = Input::default();
    let s = suspension::TOYS[5];
    let mut wraps = 0;
    for _ in 0..1800 {
        let spin = b.springs.spin[0];
        let before = b.spindle;
        b.tick(5, Input { a: true, ..z }, z);
        if b.springs.spin[0] < spin {
            wraps += 1;
        }
        assert!(b.spindle > before);
        assert!((b.spindle - before - (b.speed * STEP / s.r) as f64).abs() < 0.00001);
    }
    assert!(wraps > 10);
}
