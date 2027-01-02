//! Same actual corner, road mesh, tyres and driver inputs as tools/arc.rs.
use super::race::drivers::aim_stick;
use super::{Driver, Input, Kit, Race, STEP, go};
fn solo(k: Kit, d: f32, x: f32, speed: f32) -> Race {
    let mut r = go(0, false);
    r.kit[0] = k;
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
                let jet = burn && (60..258).contains(&frame);
                let corner = |r: &Race| aim_stick(&r.players[0], k, r.track(), 0., 1.);
                let x = corner(&rolling);
                let clean = tick(&mut rolling, x, 0., jet);
                // Both drivers turn through the same bend. A deliberate
                // release ends the slide, then steer through the exit.
                let press = match frame {
                    12..264 => corner(&drift).clamp(0.39, 0.84),
                    264..284 => 0.,
                    _ => corner(&drift),
                };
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
                    !p.rubbing && p.contact.resets == 0,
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
    let mut r = solo(Kit::new(0), -6.92, -2.34, 0.);
    let mut last = 0.;
    for i in 0..240 {
        let x = aim_stick(&r.players[0], r.kit[0], r.track(), -2.34, 1.);
        let p = tick(&mut r, x, 0., false);
        if i % 60 == 59 {
            assert!(p.speed > last + 1.6, "{i} grew from {last} to {}", p.speed);
            last = p.speed;
        }
    }
    assert!((15.0..19.5).contains(&last), "{last}");
    let mut reference = solo(Kit::new(0), 0., 0., 21.);
    for _ in 0..48 {
        tick(&mut reference, 0., 0., false);
    }
    let mut distance = 0.;
    for steering in [0.35, 0.65, 1.] {
        let mut r = solo(Kit::new(0), 0., 0., 21.);
        for _ in 0..48 {
            tick(&mut r, steering, 0., false);
        }
        let x = r.players[0].x - reference.players[0].x;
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
fn the_bumper_yields_when_a_standing_start_leans_on_either_ramp_rail() {
    // Red Racer in the Quick grid, after rewinding from a crash beyond
    // the first ramp. Same corrective inputs every 150 ms on either side.
    for toy in [2, 5] {
        for side in [-1., 1.] {
            let jump = super::track::TRACKS[0].jumps[0];
            let k = Kit::new(toy);
            let x = jump.x + side * (jump.half - 1.44);
            let mut r = solo(k, jump.lip - jump.ramp - 0.1, x, 0.);
            let mut stick = 0.;
            let mut touched = false;
            for f in 0..360 {
                if f % 18 == 0 {
                    let lane = jump.x + side * (jump.half - 0.57);
                    let steer = aim_stick(&r.players[0], k, r.track(), lane, 1.);
                    stick = (steer * 6.).round() / 6.;
                }
                let p = tick(&mut r, stick, 0., false);
                touched |= p.rubbing && p.climbing;
                assert_eq!(p.contact.resets + p.contact.reversals, 0);
                if p.d > jump.lip + 1. {
                    break;
                }
            }
            let p = r.players[0];
            assert!(
                touched && p.d > jump.lip + 1.,
                "toy {toy} rail {side} touched {touched} distance {} speed {}",
                p.d,
                p.speed
            );
        }
    }
}
#[test]
fn both_slots_can_launch_straight_and_land_before_the_first_corner() {
    // Keep the stick centred to catch any asymmetry in the grid, rail
    // alignment or launch surface. The driver steers from the landing.
    for toy in 0..6 {
        for seat in 0..2 {
            let mut plain = 0.;
            for burst in [false, true] {
                let mut r = Race {
                    extras: false,
                    ..Race::two_players()
                };
                r.kit[seat] = Kit::new(toy);
                r.start(true);
                while r.stage == super::race::Phase::Grid {
                    r.tick([Input::default(); 2]);
                }
                let mut pad = [Input::default(); 2];
                pad[seat] = Input {
                    gas: 1.,
                    a: burst,
                    ..Default::default()
                };
                let mut land = false;
                for t in 0..540 {
                    r.tick(pad);
                    let p = r.players[seat];
                    assert_eq!(p.contact.count, 0, "car {toy} slot {seat} at {}", p.d);
                    assert_eq!(p.steer, 0.);
                    if p.launches > 0 && p.grounded() {
                        land = true;
                    }
                    if t == 239 {
                        if burst {
                            assert!(p.speed > plain + 5., "{toy} {plain} {}", p.speed);
                        } else {
                            plain = p.speed;
                        }
                    }
                    if p.d > 46. {
                        break;
                    }
                }
                let p = r.players[seat];
                assert!(
                    p.d > 46. && p.launches == 1 && land,
                    "{toy} {seat} {burst} {} {} {}",
                    p.d,
                    p.launches,
                    p.height
                );
                assert_eq!(p.bursts, u32::from(burst));
            }
        }
    }
}
#[test]
fn a_long_stop_does_not_trigger_a_rescue() {
    let mut r = solo(Kit::new(0), 8., 7.14, 0.);
    for _ in 0..480 {
        tick(&mut r, 1., 1., false);
    }
    let p = r.players[0];
    assert_eq!(p.contact.resets + p.contact.reversals, 0);
    assert!((p.d - 8.).abs() < 0.1);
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

#[test]
fn no_road_heading_is_written_into_the_stick_or_the_rack() {
    // The oak turns right. The driver who doesn't turn continues along
    // the tangent while the one holding the stick right takes the bend.
    let mut straight = solo(Kit::new(0), 754., 0., 22.);
    let mut turning = straight;
    let mut lifted = straight;
    for _ in 0..53 {
        tick(&mut straight, 0., 0., false);
        tick(&mut turning, 0.65, 0., false);
        lifted.tick([Input::default(); 2]);
    }
    let p = straight.players[0];
    assert!(p.x < -0.85 && p.yaw.abs() > 0.19, "x {} yaw {}", p.x, p.yaw);
    assert!(
        p.steer.abs() < 0.001 && p.springs.rack.abs() < 0.018,
        "rack {}",
        p.springs.rack
    );
    assert!(turning.players[0].x > p.x + 0.74);
    assert!(lifted.players[0].power.pedal == 0. && lifted.players[0].speed + 0.81 < p.speed);
}
#[test]
fn reset_uses_current_station_without_rewinding_or_changing_the_other_car() {
    let mut r = solo(Kit::new(0), 754., 0., 21.);
    for _ in 0..120 {
        tick(&mut r, 0., 0., false);
        if r.players[0].x < -6.5 {
            break;
        }
    }
    let before = r.players[0];
    assert!(before.x < -6.);
    let other = r.players[1].d;
    let buttons = [
        Input {
            previous: true,
            ..Default::default()
        },
        Input::default(),
    ];
    for _ in 0..216 {
        r.tick(buttons);
    }
    let p = r.players[0];
    assert_eq!(p.contact.resets, 1);
    assert!(p.d <= before.d && p.x.abs() < 5.4);
    assert_eq!(p.speed, 0.);
    assert_eq!(r.players[1].contact.resets, 0);
    assert!(
        (r.players[1].d - other).abs() < 0.025,
        "before {other} after {} speed {} hits {}",
        r.players[1].d,
        r.players[1].speed,
        r.players[1].hits
    );
}
#[test]
fn braking_to_rest_then_releasing_and_pressing_engages_reverse_on_purpose() {
    for car in 0..6 {
        let mut r = solo(Kit::new(car), 48., 0., 8.);
        let w = r.track();
        let pedal = |gas, brake| {
            [
                Input {
                    gas,
                    brake,
                    ..Default::default()
                },
                Input::default(),
            ]
        };
        for _ in 0..150 {
            r.tick(pedal(0., 1.));
        }
        let stopped = r.players[0];
        assert!(
            stopped.speed < 0.20 && stopped.contact.reversals == 0,
            "{car} {}",
            stopped.speed
        );
        r.tick(pedal(0., 0.));
        for _ in 0..27 {
            r.tick(pedal(0., 1.));
        }
        assert_eq!(r.players[0].contact.reversals, 0);
        for _ in 0..100 {
            r.tick(pedal(0., 1.));
        }
        let back = r.players[0];
        assert_eq!(back.contact.reversals, 1);
        assert!(
            back.d < stopped.d - 0.8 && back.velocity().components()[0] < -1.,
            "{car} at {}, {}",
            back.d,
            back.speed
        );
        for _ in 0..150 {
            r.tick(pedal(1., 0.));
        }
        let out = r.players[0];
        assert_eq!(out.contact.back, 0.);
        assert!(
            out.velocity().components()[0] > 4. && out.d > back.d && out.frame(w).at.is_finite(),
            "{car} {} {} {}",
            out.d,
            out.speed,
            out.yaw
        );
    }
}
#[test]
fn brush_a_rail_and_leave_the_sparks_behind() {
    let mut r = solo(Kit::new(1), 9., 6.38, 22.);
    let mut records = super::marks::Marks::default();
    let mut count = 0;
    for _ in 0..106 {
        let p = tick(&mut r, 0., 0., false);
        records.tick(&r);
        count = count.max(records.spray.live.len());
        assert!(p.speed > 16. && p.contact.reversals == 0 && p.contact.resets == 0);
    }
    assert!(
        r.players[0].launches > 0 && count > 2,
        "{count} sparks, {} strikes, {} launches",
        r.players[0].contact.strikes,
        r.players[0].launches
    );
    for _ in 0..37 {
        tick(&mut r, 0., 0., false);
        records.tick(&r);
    }
    assert!(records.spray.live.is_empty());
}
#[test]
fn a_taped_sign_folds_instead_of_stopping_the_car() {
    let [_, _, _, dir, d] = super::race::cards::FOLDS[0];
    let mut r = solo(Kit::new(0), d - 3.0, -dir * 9.72, 21.);
    let mut flat = false;
    for _ in 0..57 {
        let p = tick(&mut r, 0., 0., false);
        flat |= r.cards[0].angle.abs() > 1.48;
        assert!(p.speed > 16., "{}", p.speed);
    }
    assert!(flat && r.players[0].cards > 0);
    assert_eq!(r.players[0].contact.count, 0);
    // The following car can pin it. With both clear it should spring back.
    r.players[0].x = 0.;
    r.players[0].floor = None;
    for _ in 0..259 {
        r.tick([Input::default(); 2]);
    }
    assert!(r.cards[0].angle.abs() < 0.01);
}

#[test]
fn the_win_blocks_tumble_but_never_stop_a_finishing_toy() {
    let line = go(0, false).track().length;
    for toy in 0..6 {
        for (stack, side) in [(0, -1.), (3, 1.)] {
            let k = Kit::new(toy);
            let mut r = solo(k, line - 10., side * 10., 31.);
            let w = r.track();
            for _ in 0..58 {
                tick(&mut r, 0., 0., false);
            }
            let p = r.players[0];
            assert!(
                p.d > line && p.speed > 22. && p.contact.count == 0,
                "{toy} d={}, x={}, v={}",
                p.d,
                p.x,
                p.speed
            );
            let group = &r.letters.0[stack..stack + 3];
            assert_eq!(group[0].knocks, 1);
            assert!(group[0].at.z < -1.5 && group[2].at.y < 7.45);
            assert_eq!(r.letters.0[3 - stack].knocks, 0);
            r.players[0].speed = 0.;
            r.players[0].x = 0.;
            r.players[0].floor = None;
            r.players[0].d = 80.;
            r.players[0].repose(w, k);
            for _ in 0..840 {
                r.tick([Input::default(); 2]);
            }
            for e in &r.letters.0[stack..stack + 3] {
                assert!(
                    (e.at.y - 1.531).abs() < 0.02 && e.q.is_normalized(),
                    "{e:?}"
                );
            }
            r.start(true);
            assert_eq!(r.letters.0[stack].knocks, 0);
            assert_eq!(r.letters.0[stack].at.z, 0.);
        }
    }
}

#[test]
fn a_tap_turns_while_your_finger_is_down_and_holding_the_key_allows_a_broad_slide() {
    for toy in 0..6 {
        let k = Kit::new(toy);
        for side in [-1_f32, 1.] {
            let mut r = solo(k, 31., 0., 21.7);
            for _ in 0..21 {
                tick(&mut r, 0., 0., false);
            }
            let mut early = 0_f32;
            let mut total = 0_f32;
            for step in 0..59 {
                r.tick([
                    Input {
                        x: if step < 16 { side } else { 0. },
                        digital: true,
                        gas: 1.,
                        ..Default::default()
                    },
                    Input::default(),
                ]);
                total -= side * r.players[0].tyres.yaw_rate.to_degrees() * STEP;
                if step == 15 {
                    early = total;
                }
            }
            assert!(
                (1.5..6.3).contains(&total) && early > total * 0.32,
                "{} {side} {early}/{total}",
                k.name()
            );
        }
        let mut r = solo(k, 748.6, 0., 22.);
        for _ in 0..31 {
            tick(&mut r, 0.64, 0., false);
        }
        for offset in [0, 18] {
            let mut hold = r;
            let mut wide = 0_f32;
            let mut angle = 0_f32;
            let mut sideways = 0.;
            for n in 0..352 {
                let key = n < 292;
                hold.tick([
                    Input {
                        x: if key { 1. } else { 0. },
                        digital: true,
                        gas: 1.,
                        brake: if (offset..offset + 12).contains(&n) {
                            1.
                        } else {
                            0.
                        },
                        ..Default::default()
                    },
                    Input::default(),
                ]);
                let p = hold.players[0];
                if key {
                    let beta = p.slip_angle().abs().to_degrees();
                    wide = wide.max(p.x.abs());
                    angle = angle.max(beta);
                    if beta > 17. {
                        sideways += STEP;
                    }
                    assert!(
                        p.speed > 12. && !p.rubbing && p.stun == 0.,
                        "{} {offset} at {n}",
                        k.name()
                    );
                }
            }
            let p = hold.players[0];
            assert!(
                wide < 8.5 && (20. ..30.).contains(&angle) && sideways > 1.82,
                "{} wide {wide} angle {angle} duration {sideways}",
                k.name()
            );
            assert!(
                p.drift.caught == 1 && p.slip_angle().abs().to_degrees() < 5.,
                "{} {offset} {}",
                k.name(),
                p.slip_angle().to_degrees()
            );
        }
    }
}

#[test]
fn full_lock_releases_a_nose_braced_against_a_parked_truck() {
    for side in [-1_f32, 1.] {
        for toy in 0..6 {
            let k = Kit::new(toy);
            let mut r = solo(k, 42., 0., 3.2);
            let w = r.track();
            let truck = Kit::new(3);
            r.kit[1] = truck;
            let d = 42. + truck.footprint()[2] + k.footprint()[1] + 0.608;
            r.players[1] = Driver {
                d,
                ..Default::default()
            };
            r.players[1].repose(w, truck);
            let mut turned = 0.;
            for n in 0..240 {
                r.tick([
                    Input {
                        gas: 1.,
                        x: if n < 49 || turned > 0.85 { 0. } else { side },
                        digital: true,
                        ..Default::default()
                    },
                    Input {
                        brake: 1.,
                        ..Default::default()
                    },
                ]);
                let p = r.players[0];
                turned = f32::max(turned, -p.yaw * side);
                assert!(p.stun == 0. && p.contact.resets == 0);
            }
            let p = r.players[0];
            assert!(
                turned > 0.4 && p.speed > 2.65,
                "{} {side} {turned} {}",
                k.name(),
                p.speed
            );
        }
    }
}

#[test]
fn the_look_direction_stays_in_the_room_when_the_car_carries_on_straight() {
    // The oak curves left just after the first ramp. Release the stick
    // and watch the room go by. A course-relative camera would turn
    // several degrees even before the front tyres reach the tape.
    let mut r = solo(Kit::new(0), 34., 0., 21.9);
    let w = r.track();
    let mut old = None;
    let mut first = None;
    let initial = w.frame(34., 0.).forward;
    for _ in 0..55 {
        let p = tick(&mut r, 0., 0., false);
        let view = r.bedroom_view(0, 0.795, 0.);
        let facing = (view.target - view.eye).with_y(0.).normalize();
        first.get_or_insert(facing);
        if let Some(last) = old {
            let change = facing.angle_between(last);
            assert!(change < 2.11 * STEP);
        }
        old = Some(facing);
        assert!(p.speed > 20. && !p.rubbing);
    }
    let track_change = r.players[0]
        .frame(w)
        .forward
        .angle_between(initial)
        .to_degrees();
    let lens_change = first.unwrap().angle_between(old.unwrap()).to_degrees();
    assert!(
        track_change > 8. && lens_change < 1.6,
        "course {track_change} camera {lens_change}"
    );
}
#[test]
fn each_look_stays_with_its_own_toy_in_a_slide_boost_and_recovery() {
    for pair in 0..3 {
        let mut r = go(0, false);
        let w = r.track();
        for i in [0, 1] {
            r.kit[i] = Kit::new(2 * pair + i);
            r.players[i] = Driver {
                d: if i == 0 { 754. } else { 676. },
                x: if i == 0 { 0. } else { -3. },
                speed: 22.,
                fuel: 1.,
                clean: 1.,
                ..Default::default()
            };
            r.players[i].repose(w, r.kit[i]);
        }
        let mut old = [None; 2];
        for n in 0..284 {
            let pilot = Input {
                gas: 1.,
                brake: if (12..26).contains(&n) { 1. } else { 0. },
                x: if n < 216 { 0.74 } else { -0.05 },
                ..Default::default()
            };
            let jump = Input {
                gas: 1.,
                a: n < 129,
                ..Default::default()
            };
            r.tick([pilot, jump]);
            for i in [0, 1] {
                let p = r.players[i];
                let axis = r.bedroom_view(i, 0.79, 0.);
                let f = (axis.target - axis.eye).normalize();
                let flat = f.with_y(0.).normalize();
                if let Some(last) = old[i] {
                    let rate = flat.angle_between(last) / STEP;
                    assert!(rate < 2.12, "{i} {n} {rate}");
                }
                old[i] = Some(flat);
                let centre = p.frame(w).at + glam::Vec3::Y * (p.height + 0.65);
                let metric = centre - axis.eye;
                let side = f.cross(glam::Vec3::Y).normalize();
                assert!(axis.roll.abs() < 0.034);
                assert!((49. ..76.).contains(&axis.field));
                let depth = metric.dot(f);
                let width = 0.79 * depth * (axis.field.to_radians() * 0.5).tan();
                assert!(
                    depth > 3.1 && metric.dot(side).abs() < 0.62 * width,
                    "{i} {n} {metric} {width}"
                );
            }
        }
        assert!(r.players[0].drift.caught >= 1 && r.players[1].launches >= 1);
    }
}
#[test]
fn toy_can_shove_the_point_eraser_and_side_without_a_stop_or_reset() {
    use glam::Vec2;
    use std::f32::consts::FRAC_PI_2;
    let base = solo(Kit::new(0), 47., 0., 24.);
    for toy in 0..6 {
        let k = Kit::new(toy);
        for (pose, extra) in [(0., 7.), (2. * FRAC_PI_2, 7.), (FRAC_PI_2, 0.)] {
            let mut r = base;
            let w = r.track();
            r.kit[0] = k;
            r.players[0].repose(w, k);
            let f = r.players[0].frame(w);
            let at = f.at + f.forward * (extra + 4.) + f.right * 0.18;
            let origin = Vec2::new(at.x, at.z);
            let stick = &mut r.pencils.0[8];
            stick.centre = origin;
            stick.angle = f.yaw() + pose;
            let mut min = 24.0_f32;
            for _ in 0..48 {
                let p = tick(&mut r, 0., 0., false);
                min = min.min(p.speed);
                // The axle cannot pass through the cabin. This catches
                // correcting the pencil along the impulse on the car.
                let e = r.pencils.0[8];
                let axis = Vec2::new(e.angle.sin(), e.angle.cos());
                let car = p.frame(w).at;
                let local = Vec2::new(car.x, car.z) - e.centre;
                let at = axis * local.dot(axis).clamp(-6.07, 6.07);
                assert!(local.distance(at) > 1.1, "toy {toy}, angle {pose}: {e:?}");
            }
            let e = r.pencils.0[8];
            assert!(e.hits >= 1, "missed toy {toy}, angle {pose}");
            assert!(origin.distance(e.centre) > 1.45, "moved {:?}", e);
            assert!(min > 18.8, "toy {toy}, angle {pose}, speed {min}");
            assert_eq!(r.players[0].contact.resets, 0);
            assert_eq!(r.players[0].contact.reversals, 0);
            if pose == FRAC_PI_2 {
                assert!(e.rolls >= 2, "{toy} {e:?}");
            }
            assert_eq!(r.pencils.0[2].hits, 0);
            r.start(true);
            assert_eq!(r.pencils.0[8].hits, 0);
            assert_ne!(r.pencils.0[8].centre, origin);
        }
    }
}

#[test]
fn releasing_a_turn_keeps_the_room_quiet_and_the_toy_centred() {
    // At 120 Hz, try a nudge, a held bend, a sharp tap and a keyboard
    // press on the clear floor before the TV. Measure world heading so
    // the bend under the car can't disguise a second swing of the lens.
    for toy in 0..6 {
        let k = Kit::new(toy);
        for side in [-1_f32, 1.] {
            for (lock, hold, digital) in [
                (0.35, 27, false),
                (0.60, 35, false),
                (1., 12, false),
                (1., 18, true),
            ] {
                let mut r = solo(k, 360., 0., 22.);
                let w = r.track();
                let mut last = None;
                let mut back = 0.;
                let mut settled = 0.;
                let mut end = 0.;
                for n in -18..hold + 108 {
                    let x = if (0..hold).contains(&n) {
                        side * lock
                    } else {
                        0.
                    };
                    r.tick([
                        Input {
                            x,
                            digital,
                            gas: 1.,
                            ..Default::default()
                        },
                        Input {
                            brake: 1.,
                            ..Default::default()
                        },
                    ]);
                    let p = r.players[0];
                    let v = r.bedroom_view(0, 0.795, 0.);
                    let axis = (v.target - v.eye).normalize();
                    let yaw = (-axis.x).atan2(-axis.z);
                    let centre = p.frame(w).at - v.eye;
                    assert!(!p.rubbing && p.stun == 0.);
                    assert!(axis.cross(glam::Vec3::Y).dot(centre).abs() < 0.001);
                    assert!(v.roll.abs() < 0.001);
                    if let Some(previous) = last {
                        let shift: f32 = side * (yaw - previous);
                        let shift = shift.sin().atan2(shift.cos()).to_degrees();
                        if n >= hold {
                            back += shift.max(0.);
                        }
                    }
                    if n == hold + 18 {
                        settled = yaw;
                    }
                    last = Some(yaw);
                    end = yaw;
                }
                let drift = (end - settled).sin().abs().to_degrees();
                assert!(
                    back < 0.35 && drift < 0.5,
                    "{} {side} {lock} {hold} return {back}º residual {drift}º",
                    k.name()
                );
            }
        }
    }
}

#[test]
fn the_pad_rolls_into_the_rack_without_a_second_dead_zone() {
    use crate::race::driving::stick;
    let r = go(0, false);
    let mut last = 0.;
    assert_eq!(r.pad_x(0.), 0.);
    for n in 1..=1000 {
        let travel = n as f32 * 0.001;
        let rack = stick(r.pad_x(travel));
        assert!(rack > last && rack <= 1.);
        assert_eq!(stick(r.pad_x(-travel)), -rack);
        if travel >= 0.22 {
            assert_eq!(r.pad_x(travel), travel);
        }
        last = rack;
    }
    assert!(stick(r.pad_x(0.06)) < 0.005);
    assert_eq!(r.pad_x(1.), 1.);
    assert_eq!(Race::default().pad_x(0.03), 0.);
}
