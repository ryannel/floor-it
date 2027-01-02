//! Match the triangle contacts used by the game to small controlled experiments.
use super::*;
use race::road::Surface::{self, *};
use suspension::{Road, TOYS};
use track::TRACKS;
#[path = "../tools/dynamometer.rs"]
mod dynamometer;
use dynamometer::*;

fn manual(i: usize) -> Kit {
    Kit { ..Kit::new(i) }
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
fn the_bench_can_test_firm_springs_without_changing_race_setup() {
    let mut r = Race::default();
    let z = Input::default();
    let base = r.kit;
    once(&mut r, Input { inspect: true, ..z });
    once(&mut r, Input { springs: true, ..z });
    assert!(r.bench.firm);
    once(&mut r, Input { b: true, ..z });
    assert_eq!(r.stage, Phase::Box);
    assert_eq!(r.kit, base);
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
        for i in 1..=((b - a) * 20.).round() as usize {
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

#[test]
fn weight_transfer_pitches_nose_down_under_braking_and_squats_on_launch() {
    let mut squat_grape = 0_f32;
    let mut squat_tangerine = 0_f32;
    for car in [0, 2, 3, 4] {
        let k = manual(car);
        let mut launch = cell(k, [Oak; 4], 0.);
        roll(&mut launch, k, 0., 0.);
        let mut max_squat = 0_f32;
        let mut rear_biased = false;
        for _ in 0..45 {
            let ask = race::tyres::Demand {
                gas: 1.,
                brake: 0.,
                rough: 0.,
                tempo: 0.,
                bend: 0.,
                rack: 0.,
            };
            launch.d += launch.traction(&TRACKS[0], k, ask);
            launch.springs.advance(
                TOYS[car],
                Road {
                    speed: launch.speed,
                    firm: k.firm,
                    longitudinal: Some(launch.tyres.forward_force),
                    lateral_accel: launch.tyres.side_force,
                    tread: Some(launch.tyres.wheel.map(|t| t.tread)),
                    ..Default::default()
                },
                STEP,
            );
            max_squat = max_squat.max(launch.springs.pitch);
            rear_biased |= launch.springs.load[2] > launch.springs.load[0];
        }
        let min_squat = if car == 4 { 0.0045 } else { 0.009 };
        assert!(
            max_squat > min_squat && rear_biased,
            "{car} squat={max_squat} rear_biased={rear_biased}"
        );
        if car == 3 {
            squat_grape = max_squat;
        } else if car == 4 {
            squat_tangerine = max_squat;
        }

        let mut braking = cell(k, [Oak; 4], 23.);
        roll(&mut braking, k, 23., 0.);
        let mut max_dive = 0_f32;
        let mut front_biased = false;
        for _ in 0..45 {
            let ask = race::tyres::Demand {
                gas: 0.,
                brake: 1.,
                rough: 0.,
                tempo: 0.,
                bend: 0.,
                rack: 0.,
            };
            braking.d += braking.traction(&TRACKS[0], k, ask);
            braking.springs.advance(
                TOYS[car],
                Road {
                    speed: braking.speed,
                    firm: k.firm,
                    longitudinal: Some(braking.tyres.forward_force),
                    lateral_accel: braking.tyres.side_force,
                    braking: 1.,
                    tread: Some(braking.tyres.wheel.map(|t| t.tread)),
                    ..Default::default()
                },
                STEP,
            );
            max_dive = max_dive.min(braking.springs.pitch);
            front_biased |= braking.springs.load[0] > braking.springs.load[2];
        }
        assert!(
            max_dive < -0.018 && front_biased,
            "{car} dive={max_dive} front_biased={front_biased}"
        );
    }
    assert!(
        squat_grape > squat_tangerine * 2.,
        "grape={squat_grape} tangerine={squat_tangerine}"
    );
}

#[test]
fn lift_off_and_trail_brake_tighten_corner_turn_in() {
    let k = manual(2); // Red Racer (RWD)
    let mut steady = go(0, false);
    steady.kit[0] = k;
    steady.players[0] = Driver {
        d: 754.,
        x: 0.,
        speed: 22.,
        clean: 2.,
        fuel: 1.,
        ..Default::default()
    };
    steady.players[0].repose(steady.track(), k);
    let mut trail = steady;
    let mut peak_yaw = [0_f32; 2];
    for n in 0..85 {
        let steer = if n < 12 { 0. } else { 0.62 };
        let (tg, tb) = if (20..62).contains(&n) {
            (0., 0.18)
        } else {
            (1., 0.)
        };
        steady.tick([
            Input {
                x: steer,
                gas: 1.,
                ..Default::default()
            },
            Input {
                brake: 1.,
                ..Default::default()
            },
        ]);
        trail.tick([
            Input {
                x: steer,
                gas: tg,
                brake: tb,
                ..Default::default()
            },
            Input {
                brake: 1.,
                ..Default::default()
            },
        ]);
        peak_yaw[0] = peak_yaw[0].max((-steady.players[0].tyres.yaw_rate).abs());
        peak_yaw[1] = peak_yaw[1].max((-trail.players[0].tyres.yaw_rate).abs());
        assert!(trail.players[0].slip_angle().abs() < 40f32.to_radians());
    }
    assert!(
        peak_yaw[1] > peak_yaw[0] * 1.04,
        "steady={:.3} trail={:.3}",
        peak_yaw[0],
        peak_yaw[1]
    );
}

#[test]
fn lsd_accelerates_on_split_surface_and_keeps_rwd_throttle_alive() {
    let k = manual(2); // Red Racer (RWD, 1.5-way LSD)
    let mut split = cell(k, [Oak, Milk, Oak, Milk], 0.);
    roll(&mut split, k, 0., 0.);
    let mut min_pedal = 1_f32;
    for _ in 0..144 {
        roll(&mut split, k, 25., 0.);
        min_pedal = min_pedal.min(split.power.pedal);
    }
    assert!(
        split.speed > 9. && split.yaw.abs() < 0.75,
        "split speed={} yaw={}",
        split.speed,
        split.yaw
    );
    assert!(
        min_pedal > 0.50,
        "TC cut throttle too hard: min_pedal={min_pedal}"
    );
}

#[test]
fn spatial_micro_texture_excites_suspension_only_while_moving() {
    let w = &TRACKS[0]; // Flat bedroom oak boards
    let k = manual(0);
    let mut parked = Driver {
        d: 45.,
        x: 0.,
        speed: 0.,
        ..Default::default()
    };
    parked.repose(w, k);
    let settled = (parked.springs.heave, parked.springs.pitch, parked.springs.roll);
    for _ in 0..90 {
        parked.set_down(
            w,
            k,
            Road {
                speed: 0.,
                tread: Some([0.; 4]),
                ..Default::default()
            },
        );
    }
    let drift = (parked.springs.heave - settled.0).abs()
        + (parked.springs.pitch - settled.1).abs()
        + (parked.springs.roll - settled.2).abs();
    assert!(drift < 1e-4, "parked drifted on level oak: {drift}");

    let mut rolling = Driver {
        d: 45.,
        x: 0.,
        speed: 18.,
        ..Default::default()
    };
    rolling.repose(w, k);
    let mut max_piston = 0_f32;
    for n in 0..120 {
        rolling.d += 18. * STEP;
        rolling.set_down(
            w,
            k,
            Road {
                speed: 18.,
                tread: Some([18.; 4]),
                ..Default::default()
            },
        );
        if n > 10 {
            for p in rolling.springs.piston {
                max_piston = max_piston.max(p.abs());
            }
            assert_eq!(rolling.springs.contacts, 15);
        }
    }
    assert!(max_piston > 0.003 && max_piston < 0.70, "max_piston={max_piston}");
}

#[test]
fn full_size_cadence_and_carcass_take_a_progressive_cornering_set() {
    let mut grape = (0_usize, 0_f32);
    let mut tangerine = (0_usize, 0_f32);
    for car in [0, 1, 3, 4] {
        let k = manual(car);
        let spec = TOYS[car];
        let mut p = cell(k, [Oak; 4], 23.);
        roll(&mut p, k, 23., 0.);
        let mut roll_5 = 0_f32;
        let mut roll_22 = 0_f32;
        let mut peak = (0_usize, 0_f32);
        for tick in 1..=90 {
            roll(&mut p, k, 23., 11.);
            let lean = p.springs.roll.abs();
            if tick == 5 {
                roll_5 = lean;
            } else if tick == 22 {
                roll_22 = lean;
            }
            if lean > peak.1 {
                peak = (tick, lean);
            }
            for t in p.springs.travel {
                assert!(t >= -spec.drop && t <= spec.up, "{car} travel={t}");
            }
        }
        assert!(
            roll_22 > roll_5 * 2.2,
            "{car} roll_5={roll_5} roll_22={roll_22}"
        );
        assert!(
            p.tyres.lateral_slip.iter().all(|v| v.abs() > 0.01),
            "{car} lateral_slip={:?}",
            p.tyres.lateral_slip
        );
        if car == 3 {
            grape = peak;
        } else if car == 4 {
            tangerine = peak;
        }
    }
    assert!(
        grape.0 > tangerine.0 && grape.1 > tangerine.1 * 2.,
        "grape={grape:?} tangerine={tangerine:?}"
    );
    let sim = race::handling::FULL_SIZE_SIMCADE;
    let raw = race::handling::FULL_SIZE_RAW;
    assert_eq!(raw.scale, sim.scale);
    assert_eq!(raw.tyre, sim.tyre);
    assert_eq!(raw.suspension, sim.suspension);
    assert_eq!(raw.powertrain, sim.powertrain);
    assert_eq!(raw.brake, sim.brake);
    assert_eq!(raw.steer, sim.steer);
    assert_eq!(raw.assist.tc_max_cut, 0.0);
    assert_eq!(raw.assist.abs_min_torque, 1.0);
    assert_eq!(raw.assist.esc_strength, 0.0);
}

#[test]
fn floor_it_tune_cfg_parses_three_layers_and_presets() {
    let text = "\
# Full-size hero-car override
preset = raw
[scale]
cadence = 0.54, // slower heavy coils
camera_mass_lag = 1.40;
[tyre]
shoulder = 0.25
relaxation_m = 0.20
powertrain.rwd_power_lock = 0.54
assist.tc_max_cut = 0.25
";
    let (parsed, count) = race::handling::Dynamics::from_cfg(text).expect("valid cfg");
    assert_eq!(count, 7);
    assert_eq!(parsed.scale.cadence, 0.54);
    assert_eq!(parsed.scale.camera_mass_lag, 1.40);
    assert_eq!(parsed.tyre.shoulder, 0.25);
    assert_eq!(parsed.tyre.relaxation_m, 0.20);
    assert_eq!(parsed.powertrain.rwd_power_lock, 0.54);
    assert_eq!(parsed.assist.tc_max_cut, 0.25);
    assert_eq!(parsed.assist.abs_min_torque, 1.0);
    assert_eq!(parsed.assist.esc_strength, 0.0);

    let bad_float = race::handling::Dynamics::from_cfg("[scale]\ncadence = nope\n");
    assert!(bad_float.unwrap_err().contains("line 2"));
    let bad_key = race::handling::Dynamics::from_cfg("tyre.missing_knob = 1.0\n");
    assert!(bad_key.unwrap_err().contains("line 1"));
    if std::env::var_os("FLOOR_IT_TUNE").is_none() {
        assert!(std::ptr::eq(race::handling::dynamics(), &race::handling::DYNAMICS));
    }
}
