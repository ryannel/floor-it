//! Same race and inputs as the app. No teleportation in the full replay test.

#[test]
fn the_road_beside_both_rulers_carries_weight_and_takes_drive() {
    use race::road::Surface;
    for (d, x) in [(261., -11.), (558., -10.)] {
        for toy in 0..6 {
            let k = Kit::new(toy);
            let mut r = go(0, false);
            r.kit[0] = k;
            let w = r.track();
            let p = &mut r.players[0];
            *p = Driver {
                d,
                x,
                route: -1,
                ..Default::default()
            };
            assert!(w.beside_plank(d, x));
            p.repose(w, k);
            assert!(
                p.ground.iter().all(|t| t.material == Surface::Oak),
                "{} {d} {:?}",
                k.name(),
                p.ground.map(|t| t.material)
            );
            for _ in 0..60 {
                r.tick([
                    Input {
                        gas: 1.,
                        ..Default::default()
                    },
                    Input::default(),
                ]);
                let p = r.players[0];
                assert!(
                    p.springs.contacts != 0 && p.ground.iter().all(|t| t.material != Surface::Air)
                );
            }
            assert!(r.players[0].speed > 1.0 && r.players[0].d > d + 0.15);
        }
    }
}

// The end of the wooden ruler used to hide a second wall across the
// left lane. A horizontal slice of the books was above the sloping deck.
#[test]
fn the_side_of_a_supporting_book_stops_a_car_on_the_floor_only() {
    let base = go(0, false);
    let w = base.track();
    for toy in 0..race::SLOTS {
        let k = if toy < 6 {
            Kit::new(toy)
        } else {
            Kit::guest(toy - 6)
        };
        let mut r = base;
        let x = -7.79 + k.footprint()[0] + 0.18;
        r.kit[0] = k;
        let mut p = Driver {
            d: w.merge - 31.,
            x,
            route: -1,
            speed: 30.,
            ..Default::default()
        };
        p.repose(w, k);
        r.players[0] = p;
        let mut ground = false;
        for _ in 0..180 {
            r.tick([
                Input {
                    gas: 1.,
                    x: -0.49,
                    ..Default::default()
                },
                Input::default(),
            ]);
            let a = r.players[0];
            ground |= a.contact.grind > 0.;
            assert_eq!(a.contact.count, 0, "{} wedged at {}", k.name(), a.d);
            assert!(
                a.speed > 16. && a.contact.resets == 0,
                "{} stalled at {}",
                k.name(),
                a.d
            );
            if a.d > w.merge - 0.18 {
                break;
            }
        }
        assert!(ground && r.players[0].d > w.merge - 0.18, "{}", k.name());
    }

    let mut r = base;
    let k = Kit::new(0);
    r.kit[0] = k;
    let mut p = Driver {
        d: 172.,
        x: -5.4,
        speed: 23.,
        yaw: 0.35,
        dx: -23. * 0.35_f32.sin(),
        clean: 2.,
        fuel: 1.,
        ..Default::default()
    };
    p.repose(w, k);
    r.players[0] = p;
    for tick in 0..430 {
        let x = if (120..240).contains(&tick) { 0.73 } else { 0. };
        r.tick([
            Input {
                gas: 1.,
                x,
                ..Default::default()
            },
            Input::default(),
        ]);
        let p = r.players[0];
        if (9..=13).contains(&p.contact.tag) {
            assert!(p.frame(w).at.y < 0.24);
            assert!(w.beside_plank(p.d, p.x));
            return;
        }
    }
    panic!("drove through the book stack on the floor");
}

#[test]
fn each_trigger_loads_its_own_engine_before_the_clutch_connects() {
    let mut r = Race::two_players();
    r.start(true);
    let at = r.players.map(|p| p.d);
    let idle = Input::default();
    let rev = Input { gas: 0.73, ..idle };
    for _ in 0..69 {
        r.tick([rev, idle]);
    }
    assert!(r.players[0].power.rev > r.players[1].power.rev + 0.2);
    for _ in 0..138 {
        r.tick([idle, rev]);
    }
    assert_eq!(r.stage, Phase::Grid);
    assert_eq!(at, r.players.map(|p| p.d));
    assert!(r.players[1].power.rev > r.players[0].power.rev + 0.2);
    let guests = &r.players[2..r.active()];
    assert!(guests.iter().any(|p| p.power.pedal > 0.1));
    while r.stage == Phase::Grid {
        r.tick([idle, rev]);
    }
    for _ in 0..95 {
        r.tick([idle, rev]);
    }
    assert!(r.players[1].power.wheel_torque.abs() > 0.);
    assert!(r.players[1].d > at[1] + 1.0);
}

#[test]
fn the_two_people_have_a_match_even_when_a_guest_wins() {
    let mut r = go(0, true);
    let old = r.heat;
    for (seat, time) in [5., 4., 1., 2., 3., 6., 7., 8.].into_iter().enumerate() {
        r.players[seat].finish = Some(time);
        r.players[seat].d = r.distance();
    }
    r.first_finish = 1.;
    r.elapsed = 8.5;
    let idle = [Input::default(); 2];
    r.tick(idle);
    assert_eq!(r.stage, Phase::Results);
    assert_eq!(r.winner, Some(2));
    assert_eq!(r.duel_winner(), Some(1));
    for _ in 0..75 {
        r.tick(idle);
    }
    assert_eq!(r.wins, [0, 1]);
    r.tick([idle[0], Input { a: true, ..idle[1] }]);
    assert_eq!(r.stage, Phase::Grid);
    assert_eq!(r.wins, [0, 1]);
    assert_ne!(r.heat, old);
    assert!(r.players[..r.active()].iter().all(|p| p.finish.is_none()));
    r.players[0].finish = Some(91.1232);
    r.players[1].finish = Some(91.1233);
    assert_eq!(r.duel_winner(), None);
    r.cpu = true;
    r.players[0].finish = Some(89.);
    assert_eq!(r.duel_winner(), None);
}

#[test]
fn the_ground_under_the_wheels_is_what_costs_time() {
    use Surface::{Fleece, Oak, Quilt, Shag};
    use race::road::Surface;
    let mut base = go(0, false);
    base.players[1].finish = Some(0.);
    for toy in 0..6 {
        let k = Kit::new(toy);
        let sample = |d: f32, x: f32, speed: f32, material: Surface| {
            let mut r = base;
            r.kit[0] = k;
            let mut p = Driver {
                d,
                x,
                speed,
                clean: 2.,
                ..Default::default()
            };
            p.repose(r.track(), k);
            assert!(
                p.ground.iter().all(|f| f.material == material),
                "{} {d} {x} expected {material:?} {:?}",
                k.name(),
                p.ground.map(|f| f.material)
            );
            r.players[0] = p;
            for _ in 0..25 {
                r.tick([
                    Input {
                        gas: 1.,
                        ..Default::default()
                    },
                    Input::default(),
                ]);
            }
            let p = r.players[0];
            assert_eq!(p.contact.resets, 0);
            p
        };
        let open = sample(33., -11.8, 24., Oak);
        let taped = sample(33., -1.8, 24., Oak);
        assert!(
            (taped.speed - open.speed).abs() < 0.022,
            "{} {} {}",
            k.name(),
            open.speed,
            taped.speed
        );
        for (d, material) in [(122., Shag), (402., Quilt), (792., Fleece)] {
            let cut = sample(d, 11., 24., material);
            assert!(
                open.speed - cut.speed > 0.6 && cut.speed > 18.,
                "{} {d} {} {}",
                k.name(),
                open.speed,
                cut.speed
            );
            let start = sample(d, 11., 0., material);
            assert!(start.speed > 0.3, "{} {d} {}", k.name(), start.speed);
        }
    }
}

use super::*;
use race::{
    railway::{self, Railway},
    saturday::*,
};
use track::{RAIL, REWIND, SNOOZE};

#[test]
fn the_box_has_six_choices_and_rematches_deal_new_toys() {
    use std::collections::BTreeSet;
    let mut r = Race::two_players();
    let mut pick = BTreeSet::new();
    for y in [0., -1.] {
        if y != 0. {
            once(
                &mut r,
                Input {
                    y,
                    ..Input::default()
                },
            );
        }
        for _ in 0..3 {
            pick.insert(r.kit[0].name());
            once(
                &mut r,
                Input {
                    x: 1.,
                    ..Input::default()
                },
            );
        }
    }
    assert_eq!(pick, TOYS.into_iter().collect());
    r.kit[0] = r.kit[1];
    r.tick(
        [Input {
            a: true,
            ..Input::default()
        }; 2],
    );
    assert_eq!(r.stage, Phase::Map);
    r.tick([Input::default(); 2]);
    assert_eq!(r.pace, Pace::Club);
    let change = Input {
        setup: true,
        ..Input::default()
    };
    for mode in [Pace::Quick, Pace::Easy, Pace::Club] {
        once(&mut r, change);
        assert_eq!(r.pace, mode);
    }
    let grid = Input {
        gear: true,
        ..Input::default()
    };
    once(&mut r, grid);
    assert_eq!(r.active(), 2);
    for expected in [20, 12, 8] {
        once(&mut r, grid);
        assert_eq!(r.active(), expected);
    }
    once(
        &mut r,
        Input {
            a: true,
            ..Input::default()
        },
    );
    assert_eq!(r.stage, Phase::Grid);
    assert_eq!((r.active(), r.humans(), r.laps()), (8, 2, 2));
    assert_eq!(r.kit[1], r.kit[0]);
    let guests: BTreeSet<_> = r.kit[2..r.active()].iter().map(|k| k.name()).collect();
    assert_eq!(guests.len(), 6);
    assert!(guests.iter().all(|n| RIVALS.contains(n)));
    assert!(r.kit[2..r.active()].iter().all(|k| k.guest));
    let order = r.kit;
    let heat = r.heat;
    r.start(false);
    assert_eq!((r.heat, r.kit), (heat, order));
    r.start(true);
    assert_ne!(order[2..], r.kit[2..]);
    assert_eq!(order[..2], r.kit[..2]);
    assert!(
        r.kit[2..r.active()]
            .iter()
            .all(|k| !guests.contains(k.name()))
    );
    let mut shows = [0; 14];
    for _ in 0..7 {
        r.start(true);
        for guest in &r.kit[2..r.active()] {
            shows[guest.toy] += 1;
        }
    }
    assert_eq!(shows, [3; 14]);
    r.field = 20;
    r.kit[1] = Kit::new(4);
    r.start(true);
    assert_eq!(r.active(), 20);
    assert_eq!(
        r.kit
            .iter()
            .map(|k| k.name())
            .collect::<BTreeSet<_>>()
            .len(),
        20
    );
    for (i, p) in r.players.iter().enumerate() {
        for q in &r.players[i + 1..] {
            assert!((p.d - q.d).abs() > 3.5 || (p.x - q.x).abs() > 2.24);
        }
    }
    for course in 1..5 {
        r.course = course;
        r.start(true);
        assert_eq!(r.active(), 4);
        assert!(r.kit[..4].iter().all(|k| !k.guest))
    }
    r.cup = true;
    r.course = 0;
    r.start(true);
    assert_eq!((r.active(), r.laps()), (4, 1));
}

#[test]
fn replaying_the_cpu_as_the_second_pad_produces_an_identical_eight_car_race() {
    // Drop a complete, controlled AI in favour of a human input stream. All
    // other opponents, the train and the two physical forks remain enabled.
    let mut solo = Race {
        cpu: true,
        ..Race::default()
    };
    solo.start(true);
    let mut pads = solo.clone();
    pads.cpu = false;
    assert_eq!(pads.kit[1], solo.kit[1]);
    let mut presses = [0; 2];
    let mut seconds = [0.; SLOTS];
    let mut braking = 0;
    let mut edge = Input::default();
    let mut frames = 0;
    let mut driver = Brain::start(1, 0, solo.kit[0]);
    for _ in 0..(120 * 118) {
        let player = Input {
            a: solo.elapsed > 1.3 && (solo.elapsed % 7.21) < 1.08,
            b: solo.elapsed > 4. && (solo.elapsed % 8.23) < 0.129,
            ..if solo.stage == Phase::Grid {
                Input {
                    gas: if solo.countdown < 0.7 { 1. } else { 0. },
                    ..Default::default()
                }
            } else {
                driver.drive(&solo, 0).0
            }
        };
        // Compare equal physics ticks. In solo the camera starts its
        // four-times run-out as soon as the first seat crosses. In split
        // screen the other person is still playing in real time. Defer
        // only that playback clock until the second seat reaches the line.
        if solo.flagged() {
            assert!(solo.players[0].finish.is_some());
            solo.flag_time = pads.flag_time.max(STEP);
        }
        solo.tick([player, Input::default()]);
        for (total, car) in seconds.iter_mut().zip(&solo.players) {
            if car.burn {
                *total += STEP;
            }
        }
        let pad = solo.brains[1].pad;
        assert!(
            pad.x.abs() <= 1. && (0.0..=1.).contains(&pad.brake) && (0.0..=1.).contains(&pad.gas)
        );
        let taps = pad.edge(edge);
        presses[0] += taps.a as i32;
        presses[1] += taps.b as i32;
        braking += i32::from(pad.brake > 0.05);
        edge = pad;
        pads.tick([player, pad]);
        assert_eq!(
            solo.elapsed, pads.elapsed,
            "both must be on the same physics tick"
        );
        for (a, b) in solo.players.iter().zip(pads.players.iter()) {
            assert_eq!(
                [a.d, a.x, a.speed, a.fuel, a.height, a.stun],
                [b.d, b.x, b.speed, b.fuel, b.height, b.stun]
            );
            assert_eq!(
                (a.place, a.bursts, a.hits, a.finish),
                (b.place, b.bursts, b.hits, b.finish)
            );
            assert_eq!(a.springs.travel, b.springs.travel);
            assert_eq!(
                a.tyres.wheel.map(|q| q.tread),
                b.tyres.wheel.map(|q| q.tread)
            );
        }
        frames += 1;
        if pads.stage == Phase::Results {
            break;
        }
    }
    assert!(
        frames > 120 * 60 && frames < 120 * 98,
        "duration {}s, times {:?}",
        pads.elapsed,
        pads.players.map(|p| p.finish)
    );
    assert!(
        presses[0] >= 5 && presses[1] == 0 && braking > 2,
        "{presses:?} brakes={braking}"
    );
    assert!(
        pads.players[..pads.active()]
            .iter()
            .all(|p| p.finish.is_some())
    );
    assert_eq!(pads.results_order(), solo.results_order());
    for (i, (ai, p)) in solo.brains[1..solo.active()]
        .iter()
        .zip(&solo.players[1..solo.active()])
        .enumerate()
    {
        let spent = seconds[i + 1];
        eprintln!("{} starts in {:.1}s boost", p.bursts, spent);
        assert!(spent > 3. && spent / p.bursts as f32 > 0.39);
        assert!(
            ai.decisions > 160 && p.bursts >= 5 && p.bursts < 16,
            "decisions={} boosts={}",
            ai.decisions,
            p.bursts
        );
    }
}

#[test]
fn no_cued_jump_once_the_player_has_chosen_the_ground_lane() {
    let mut r = go(0, false);
    let w = r.track();
    let at = railway::commit(w);
    r.players[0].d = RAIL - railway::SIGNS + 0.2;
    assert_eq!(r.guide(0), Some(Guide::Train));
    assert!((at - r.players[0].d) / 41.86 > 1.15);
    r.players[0].d = at + 0.22;
    assert_ne!(r.guide(0), Some(Guide::Train));
    let mut t = Railway::default();
    for lap in [0, 1] {
        let home = w.length * (lap as f32);
        t.tick(home + RAIL - railway::WIND - 0.1, w);
        assert!(t.lap < lap);
        t.tick(home + RAIL - railway::WIND + 0.01, w);
        assert_eq!(t.lap, lap);
        assert!(t.warning() && t.visible(0));
        assert_eq!(t.sign(), if lap == 0 { 1. } else { -1. });
        for _ in 0..228 {
            t.tick(home + RAIL, w);
        }
        assert!(t.near(0., 0., 0.));
        let k = Kit::new(0);
        let mut p = Driver {
            d: home + RAIL,
            speed: 30.,
            ..Driver::default()
        };
        let mut high = p;
        high.height = 3.12;
        high.vy = -1.;
        t.interact(&mut p, k, w);
        assert_eq!((p.trip.knocks, p.hits), (1, 1));
        assert_eq!(p.struck, Impact::Rail);
        assert_eq!(p.launches, 0);
        t.interact(&mut p, k, w);
        assert_eq!(p.hits, 1);
        t.interact(&mut high, k, w);
        high.d += 2.21;
        t.interact(&mut high, k, w);
        assert_eq!((high.trip.jumps, high.hits), (1, 0));
        assert!(high.fuel > 0.);
    }
}

#[test]
fn the_foil_switches_are_rollovers_under_all_six_pairs_of_axles() {
    let w = &crate::track::TRACKS[0];
    for toy in 0..6 {
        let k = Kit::new(toy);
        for [d, x] in [SNOOZE, [REWIND, key(0)], [REWIND, key(1)]] {
            let mut saw = [false; 4];
            for j in -22..=22 {
                let mut p = Driver {
                    d: d + j as f32 * 0.25,
                    x,
                    ..Driver::default()
                };
                p.repose(w, k);
                for (i, tread) in p.ground.iter().enumerate() {
                    let foil = tread.material == crate::race::road::Surface::Tape;
                    saw[i] |= foil;
                    assert!(
                        tread.height < 0.043,
                        "{} wheel {i} jumped onto {:?} at {d} + {j}",
                        k.name(),
                        tread
                    );
                }
            }
            assert!(
                saw.into_iter().all(|v| v),
                "{} missed the switch at {d}",
                k.name()
            );
        }
    }
}

#[test]
fn snooze_is_shared_and_rewind_is_per_car_per_lap() {
    let mut r = go(0, false);
    let w = r.track();
    let [station, x] = SNOOZE;
    let mut p = Driver {
        d: station + 0.02,
        x,
        ..Driver::default()
    };
    r.morning.press(w, 1, &mut p, station - 0.21, 1., false);
    assert!(!r.morning.asleep());
    r.players[0].d = w.length + station - 55.;
    r.players[1].d = w.length + station - 4.;
    assert!(r.ringing());
    assert_eq!(r.guide(0), Some(Guide::Snooze));
    p.d += w.length;
    p.height = 3.;
    r.morning
        .press(w, 1, &mut p, w.length + station - 0.15, 3., false);
    assert!(!r.morning.asleep());
    p.height = 0.;
    r.morning
        .press(w, 1, &mut p, w.length + station - 0.15, 4., false);
    r.morning
        .press(w, 0, &mut p, w.length + station - 0.04, 5., false);
    assert_eq!((r.morning.by, r.morning.snoozed), (Some(1), Some(4.)));
    assert!(r.morning.asleep() && !r.ringing() && p.trip.snoozed);
    for driver in 0..2 {
        let mut one = Driver {
            d: w.length + w.paw - 8.,
            x: 4.,
            ..Driver::default()
        };
        assert!(!r.paw_warning(one));
        for lap in [0, 1] {
            let at = w.length * lap as f32 + REWIND;
            let fuel = one.fuel;
            one.d = at + 0.03;
            one.x = -key(lap);
            r.morning.press(w, driver, &mut one, at - 0.12, 6., false);
            assert_eq!(one.fuel, fuel);
            one.x = key(lap);
            r.morning.press(w, driver, &mut one, at - 0.12, 6., false);
            assert_eq!(one.fuel, fuel + 0.13);
            r.morning.press(w, driver, &mut one, at + 0.01, 6., false);
            assert_eq!(one.fuel, fuel + 0.13);
            assert_eq!(one.trip.rewinds, (lap + 1) as u8);
            assert_eq!(r.morning.rewind_age(key(lap), 6.125), Some(0.125));
            assert_eq!(r.morning.rewind_age(key(lap), 6.5), None);
        }
    }
}

#[test]
fn race_time_freezes_for_both_screens_and_restart_returns_the_train_to_the_station() {
    let mut r = go(0, true);
    let w = r.track();
    r.train.tick(RAIL - 3., w);
    r.morning.snoozed = Some(0.35);
    r.pause();
    let state = (r.train.time, r.elapsed, r.brains[6].decisions);
    for _ in 0..126 {
        r.tick([Input::default(); 2]);
    }
    assert_eq!(state, (r.train.time, r.elapsed, r.brains[6].decisions));
    r.start(false);
    assert!(!r.train.warning() && r.train.lap < 0 && !r.morning.asleep());
    assert!(r.players.iter().all(|p| p.trip.rewinds == 0));
    assert!(r.morning.rewind_age(1., 0.).is_none());
}
#[test]
fn a_ruler_edge_returns_the_displacement_to_the_free_side_even_with_a_wide_buggy() {
    for outside in 0..2 {
        let mut r = go(0, false);
        let w = r.track();
        r.kit[outside] = Kit::guest(0);
        r.kit[1 - outside] = Kit::guest(4);
        for i in [0, 1] {
            let p = &mut r.players[i];
            p.d = w.bridge + 49.;
            p.x = if i == outside { 6.51 } else { 4.78 };
            p.route = 1;
            p.shortcut = true;
            p.speed = 23.76;
            p.repose(w, r.kit[i]);
        }
        let clear = r.kit[0].footprint()[0] + r.kit[1].footprint()[0];
        let pressed = Input {
            gas: 1.,
            x: 1.,
            ..Input::default()
        };
        for tick in 0..39 {
            r.tick([pressed; 2]);
            let p = r.players[outside];
            let q = r.players[1 - outside];
            assert!(p.shortcut && q.shortcut);
            assert!(
                p.x <= 7.176 - r.kit[outside].footprint()[0] + 0.004,
                "outside car at {} against the visible edge",
                p.x
            );
            // The first push must leave the entire lane width clear.
            // Further round the bend the two noses have different angles
            // and the inside car is pulling ahead. Measure the actual
            // oriented bodies, including their corners, at every step.
            if tick == 0 {
                assert!(p.x - q.x >= clear - 0.001);
            }
            assert!(p.x > q.x);
            let overlap =
                super::race::bodies::penetration(w, (&p, r.kit[outside]), (&q, r.kit[1 - outside]));
            assert!(overlap < 0.001, "body overlap {overlap} on tick {tick}");
        }
    }
}

#[test]
fn back_and_menu_adjustments_have_no_racing_effect_for_either_seat() {
    for car in 0..6 {
        let mut r = go(0, true);
        r.kit[0] = Kit::new(car);
        r.kit[1] = Kit::new((car + 1) % 6);
        let mut same = r;
        for f in 0..600 {
            let gas = Input {
                gas: 1.,
                ..Default::default()
            };
            let press = Input {
                b: f % 21 == 0,
                setup: f % 37 == 0,
                springs: f % 53 == 0,
                ..gas
            };
            r.tick([press; 2]);
            same.tick([gas; 2]);
            for (p, q) in r.players.iter().zip(same.players.iter()) {
                assert_eq!(
                    [p.d, p.x, p.speed, p.fuel, p.stun, p.yaw],
                    [q.d, q.x, q.speed, q.fuel, q.stun, q.yaw]
                );
                assert_eq!(p.hits, q.hits);
            }
        }
        assert_eq!(r.stage, Phase::Run);
    }
}

#[test]
fn the_heavier_truck_moves_the_van_further_and_neither_driver_loses_the_wheel() {
    fn push(toy: usize, seat: usize) -> f32 {
        let mut r = go(0, false);
        let w = r.track();
        r.kit[seat] = Kit::new(toy);
        r.kit[1 - seat] = Kit::new(1);
        let spacing = r.kit[seat].footprint()[1] + r.kit[1 - seat].footprint()[2] + 0.29;
        for i in [0, 1] {
            let hitter = i == seat;
            let p = &mut r.players[i];
            *p = Driver {
                fuel: 1.,
                clean: 2.,
                ..Default::default()
            };
            p.d = 5. - if hitter { spacing } else { 0. };
            p.x = 0.;
            p.speed = if hitter { 31. } else { 19. };
            p.repose(w, r.kit[i]);
        }
        let mut inputs = [Input {
            gas: 1.,
            ..Default::default()
        }; 2];
        inputs[seat].a = true;
        for _ in 0..19 {
            r.tick(inputs);
            for p in &r.players[..2] {
                assert!(p.speed > 18. && p.stun == 0.);
            }
        }
        assert!(r.players.iter().take(2).all(|p| p.rub.count == 1));
        r.players[1 - seat].speed
    }
    for i in [0, 1] {
        let roadster = push(2, i);
        let truck = push(3, i);
        assert!(
            roadster > 21. && truck > roadster + 1.6,
            "{roadster} {truck}"
        );
        assert!((truck - push(3, 1 - i)).abs() < 0.001);
    }
}

#[test]
fn coming_down_on_another_toy_rolls_over_the_roof_and_lands_without_a_second_jump() {
    for toy in 0..6 {
        let mut r = go(0, false);
        let w = r.track();
        r.kit[0] = Kit::new(toy);
        r.kit[1] = Kit::new((toy + 2) % 6);
        for i in [0, 1] {
            let p = &mut r.players[i];
            p.x = if i == 0 { 0.12 } else { -0.12 };
            p.d = 37.;
            p.speed = if i == 0 { 23. } else { 18. };
            if i == 0 {
                p.air = 0.5;
                p.height = r.kit[1].roof(0) + 0.16;
                p.vy = -12.5;
            }
            p.repose(w, r.kit[i]);
        }
        let gas = Input {
            gas: 1.,
            ..Default::default()
        };
        for t in 0..205 {
            let before = r.players[0].frame(w).at;
            r.tick([gas; 2]);
            let (top, base) = (r.players[0], r.players[1]);
            assert!(
                top.vy <= 0.01 && top.stun == 0. && base.stun == 0. && top.speed > 13.,
                "toy {toy}, tick {t}"
            );
            assert!(top.frame(w).at.distance(before) < top.speed * STEP + 0.12);
            if top.height < r.kit[1].roof(0) - 0.02 {
                let overlap =
                    super::race::bodies::penetration(w, (&top, r.kit[0]), (&base, r.kit[1]));
                assert!(overlap < 0.014, "toy {toy}, tick {t} overlap {overlap}");
            }
        }
        let car = r.players[0];
        assert_eq!(car.rub.roofs, 1);
        assert!(car.grounded() && car.launches == 0);
    }
}

#[test]
fn the_results_include_a_rival_still_moving_under_the_flag() {
    let mut r = go(0, true);
    let distance = r.distance();
    for seat in 0..r.active() - 1 {
        let p = &mut r.players[seat];
        p.finish = Some(78.0 + seat as f32 * 0.83);
        p.d = distance + 18.;
    }
    let seat = r.active() - 1;
    let mut last = Driver {
        d: distance - 19.2,
        speed: 23.,
        fuel: 1.,
        ..Default::default()
    };
    last.repose(r.track(), r.kit[seat]);
    r.players[seat] = last;
    r.first_finish = 78.;
    r.elapsed = 84.483;
    r.flag_time = flag::DURATION - STEP;
    let idle = [Input::default(); 2];
    let mut stationary = r;
    stationary.players[seat].speed = 0.;
    for _ in 0..60 {
        stationary.tick(idle);
        r.tick(idle);
        if r.stage == Phase::Results {
            break;
        }
    }
    assert_eq!(r.stage, Phase::Results);
    assert_eq!(stationary.stage, Phase::Results);
    assert!(r.players[seat].finish.is_some_and(|t| t > 84.5 && t < 86.5));
    assert!(stationary.players[seat].finish.is_none());
}

fn at_the_line(space: [f32; 2]) -> Race {
    let mut r = go(0, false);
    let w = r.track();
    r.elapsed = 74.;
    for (i, gap) in space.into_iter().enumerate() {
        let mut p = Driver {
            d: r.distance() - gap,
            x: if i == 0 { -2. } else { 2. },
            speed: 22.,
            fuel: 1.,
            last_lap: 37.,
            ..Driver::default()
        };
        p.repose(w, r.kit[i]);
        r.players[i] = p;
    }
    r
}

#[test]
fn the_clock_observes_the_crossing_instead_of_the_pad_order() {
    let mut r = at_the_line([0.150, 0.045]);
    r.tick([Input::default(); 2]);
    assert!(r.flagged());
    assert_eq!(r.winner, Some(1));
    assert_eq!(r.duel_winner(), Some(1));
    assert_eq!(r.players[1].finish, Some(r.first_finish));
    assert!(matches!(flag::ms(r.margin().unwrap()), 4..=6));
    let mut tie = at_the_line([0.066, 0.064]);
    for _ in 0..400 {
        tie.tick([Input::default(); 2]);
    }
    assert_eq!(tie.stage, Phase::Results);
    assert_eq!(tie.duel_winner(), None);
    assert_eq!(tie.margin(), Some(0.));
    assert_eq!(tie.wins, [0, 0]);
    assert_eq!([tie.result_rank(0), tie.result_rank(1)], [1, 1]);
}

#[test]
fn the_first_player_can_watch_the_last_player_finish_at_their_own_pace() {
    let mut r = at_the_line([0.045, 760.]);
    r.players[1].speed = 0.;
    let idle = [Input::default(); 2];
    let begin = r.elapsed;
    for _ in 0..120 * 71 {
        r.tick(idle);
    }
    assert!(r.players[0].finish.is_some());
    assert!(r.players[1].finish.is_none());
    assert!(r.spectating(0));
    assert!(!r.spectating(1));
    assert!(!r.flagged());
    assert_eq!(r.stage, Phase::Run);
    assert!((r.elapsed - begin - 71.).abs() < 0.03);
    let mut next = idle;
    next[1].gas = 1.;
    let at = r.players[1].d;
    for _ in 0..120 {
        r.tick(next);
    }
    assert!(r.players[1].d > at + 1.);
    // A long elapsed time cannot sort a parked car ahead of the winner.
    r.players[0].finish = Some(2804.);
    r.players[1].d = r.distance() - 0.2;
    assert_eq!(r.sorted()[0], 0);
}

#[test]
fn a_real_strip_of_the_last_half_second_survives_until_the_rematch() {
    let mut r = at_the_line([17.1, 17.4]);
    let mut film = flag::Film::default();
    let mut beam = None;
    let idle = [Input::default(); 2];
    for _ in 0..240 {
        r.tick(idle);
        film.record(&r);
        if r.players[0].finish.is_some() && beam.is_none() {
            beam = Some(r.players[0].d);
        }
        if r.flagged() {
            break;
        }
    }
    let beam = beam.unwrap();
    let frame = film.showing(&r);
    let mut d = frame.players[0].d;
    assert!(d + 8. < beam);
    assert_eq!(frame.stage, Phase::Results);
    assert_ne!(frame.elapsed, r.elapsed);
    assert!(film.angle(&r).is_some());
    while r.stage == Phase::Run {
        r.tick(idle);
        film.record(&r);
        let x = film.showing(&r).players[0].d;
        assert!(x >= d && x <= beam);
        d = x;
        if r.flag_time >= flag::FREEZE {
            assert_eq!(x, beam);
        }
    }
    assert_eq!(r.stage, Phase::Results);
    for _ in 0..70 {
        r.tick(idle);
    }
    r.tick([Input { a: true, ..idle[0] }, idle[1]]);
    film.record(&r);
    assert_eq!(r.stage, Phase::Grid);
    assert_eq!(film.showing(&r).stage, Phase::Grid);
    assert!(film.angle(&r).is_none());
    assert_eq!(r.flag_time, 0.);
}

#[path = "../src/sunlight.rs"]
mod sunlight;

#[test]
fn the_dust_and_both_cars_sample_the_windows_baked_into_the_room() {
    use glam::Vec3;
    use sunlight::{CELLS, FIELD, HIGH, LOW, visibility};
    let [nx, ny, nz] = CELLS.map(|n| n as usize);
    let low = Vec3::from_array(LOW);
    let step = (Vec3::from_array(HIGH) - low) / Vec3::from_array(CELLS.map(|n| n as f32));
    let mut darkest = 1.0_f32;
    let mut brightest = 0.0_f32;
    // Each group of four planes in the packed texture belongs to one Z.
    // The alpha of moment zero is the fraction of unblocked rays.
    for z in 0..nz {
        for y in [0, 1, ny / 3, ny - 1] {
            for x in 0..nx {
                let index = 4 * (nx * (4 * ny * z + y) + x) + 3;
                let centre = Vec3::new(x as f32, y as f32, z as f32) + 0.5;
                let actual = visibility(low + centre * step);
                assert!((actual - FIELD[index] as f32 / 255.).abs() < 0.0001);
                darkest = darkest.min(actual);
                brightest = brightest.max(actual);
            }
        }
    }
    assert!(darkest < 0.05 && brightest > 0.95);
    for outer in [low - 12., Vec3::from_array(HIGH) + 12.] {
        assert_eq!(
            visibility(outer),
            visibility(outer.clamp(low, Vec3::from_array(HIGH)))
        );
    }
}
#[test]
fn the_first_jump_reads_in_both_panes_and_the_wheels_own_the_landing() {
    use glam::Vec3;
    for (toy, seat) in (0..6).flat_map(|toy| [(toy, 0), (toy, 1)]) {
        let k = Kit::new(toy);
        let mut r = go(0, false);
        let w = r.track();
        r.kit[seat] = k;
        r.players[seat] = Driver {
            d: 12.,
            speed: 24.,
            ..Default::default()
        };
        r.players[seat].repose(w, k);
        let mut commands = [Input::default(); 2];
        commands[seat].gas = 1.;
        let mut airborne = 0;
        let mut free = 0;
        let mut landed = false;
        let mut prev = None;
        let mut max_turn = 0_f32;
        let mut max_depth = 0_f32;
        let mut lift = 0_f32;
        let mut pitch = 0_f32;
        for _ in 0..270 {
            r.tick(commands);
            let p = r.players[seat];
            let (at, q) = p.visible_chassis(w, r.clock);
            let (origin, solver) = p.chassis(w, r.clock);
            assert_eq!(at, origin);
            let lens = r.bedroom_view(seat, 0.795, 0.);
            let forward = (lens.target - lens.eye).normalize();
            let up = forward.cross(Vec3::Y).normalize().cross(forward);
            let project = |point: Vec3| {
                let ray = point - lens.eye;
                let half = (0.5 * lens.field.to_radians()).tan();
                0.5 - 0.5 * ray.dot(up) / (ray.dot(forward) * half)
            };
            if let Some(last) = prev {
                max_turn = max_turn.max(forward.angle_between(last).to_degrees() / STEP);
            }
            prev = Some(forward);
            if p.grounded() || p.springs.contacts != 0 {
                assert_eq!(q, solver, "{} had a visual offset on the road", k.name());
                landed |= free > 5;
                continue;
            }
            if landed {
                break;
            }
            airborne += 1;
            pitch = pitch.max(q.angle_between(solver).abs());
            let hit = road::mesh(w)
                .unwrap()
                .contact(
                    (origin + Vec3::Y * 0.067).to_array(),
                    Vec3::Y.to_array(),
                    Vec3::NEG_Z.to_array(),
                    0.044,
                    0.019,
                    -14.0..=0.11,
                    |_| true,
                )
                .unwrap();
            let ground = Vec3::from_array(hit.point);
            let clear = origin.y - ground.y;
            lift = lift.max(clear);
            if clear > 0.42 {
                free += 1;
                let y = project(ground);
                max_depth = max_depth.max(y);
                assert!(project(at) < y && project(at + q * Vec3::Y * k.roof(0)) > 0.15);
            }
        }
        let name = k.name();
        assert!(
            landed && airborne >= 48 && free >= 40,
            "{name} launch failed in seat {seat}"
        );
        assert!(
            lift > 1.5 && pitch > 0.08 && pitch < 0.205,
            "{name} never left the boards convincingly"
        );
        assert!(
            max_depth < 0.925,
            "{name} lost its shadow below the frame at {max_depth}"
        );
        assert!(
            max_turn < 45.,
            "{name} whipped the lens at {max_turn} degrees per second"
        );
    }
}
