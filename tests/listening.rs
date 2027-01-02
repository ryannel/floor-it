use super::*;
use powertrain::Voice;

fn drive(toy: usize) -> Race {
    let mut r = Race {
        stage: Phase::Run,
        ..Race::two_players()
    };
    r.kit[0] = Kit::new(toy);
    r.prev[0].gas = 1.;
    r
}
fn listen(r: &Race, v: &mut Voice, n: u32) {
    for _ in 0..n {
        v.tick(r, 0);
    }
}

#[test]
fn six_rpm_banks_cover_idle_to_the_limiter_without_gaps_in_tuning() {
    // The SDK handles equal power. Give it strictly ordered ratios within
    // the mixer's 0.5x to 2x range, even with both players' slight detune.
    use powertrain::ANCHORS;
    for ab in ANCHORS.windows(2) {
        assert!((ab[1] / ab[0] - 1.8).abs() < 0.0001);
    }
    for toy in 0..6 {
        let mut r = drive(toy);
        let mut v = Voice::default();
        for frame in 0..500 {
            r.players[0].speed = (frame as f32 * 0.122).min(41.8);
            v.tick(&r, 0);
            let rpm = v.turns();
            assert!(rpm.is_finite() && rpm >= 1.);
            let index = ANCHORS.partition_point(|&a| a < rpm).min(3);
            for &a in &ANCHORS[index.saturating_sub(1)..=index] {
                for seat in 0..2 {
                    assert!((0.5..2.).contains(&(v.breath(seat) * rpm / a)));
                }
            }
        }
        assert!(v.shifts >= 3 && v.rpm > 2.5, "{toy}: {v:?}");
        let gear = v.gear;
        listen(&r, &mut v, 780);
        assert_eq!(v.gear, gear);
        r.prev[0].brake = 1.;
        for f in (0..221).rev() {
            r.players[0].speed = f as f32 * 0.19;
            v.tick(&r, 0);
        }
        assert_eq!(v.gear, 0);
        assert_eq!(v.releases, 1);
        assert!(v.blips >= 1);
    }
}

#[test]
fn the_same_engine_at_the_same_rpm_breathes_harder_under_load() {
    for toy in 0..6 {
        let mut r = drive(toy);
        let mut v = Voice::default();
        r.players[0].speed = 22.;
        r.players[0].power.shaft.rpm = r.kit[0].motor().engine.idle * 4.8;
        r.players[0].power.shaft.throttle = 1.;
        r.players[0].power.pull = 0.;
        listen(&r, &mut v, 90);
        let light = v.inlet;
        let rpm = v.turns();
        r.players[0].power.pull = 14.;
        listen(&r, &mut v, 60);
        let full = v.inlet;
        assert!(light > 0. && light * 2. < full && (rpm - v.turns()).abs() < 0.001);
        r.players[0].burn = true;
        listen(&r, &mut v, 48);
        assert!(v.inlet > full + 0.15);
        r.players[0].burn = false;
        r.players[0].power.shaft.shift = 1.;
        listen(&r, &mut v, 14);
        assert!(v.inlet < full * 0.31);
        r.players[0].power.shaft.shift = 0.;
        r.players[0].height = 2.;
        listen(&r, &mut v, 68);
        assert!(v.flight > 0.99 && v.inlet < full * 0.39);
        r.players[0].height = 0.;
        r.players[0].power.shaft.throttle = 0.;
        r.prev[0].gas = 0.;
        listen(&r, &mut v, 60);
        assert!(v.inlet < 0.003);
        r.stage = Phase::Results;
        listen(&r, &mut v, 1);
        assert_eq!(v.inlet, 0.);
    }
}

#[test]
fn rubbing_doors_follows_the_difference_in_speed_without_starting_a_rail_grind() {
    let mut r = drive(0);
    let mut v = Voice::default();
    r.players[0].speed = 29.;
    r.players[0].rub.sliding = 0.17;
    listen(&r, &mut v, 367);
    assert!(v.scrape == 0. && v.strikes == 0 && v.panel > 0.02 && v.panel < 0.1);
    r.players[0].rub.sliding = 0.96;
    listen(&r, &mut v, 10);
    assert!(v.panel > 0.8 && v.scrape == 0.);
    r.players[0].rub.sliding = 0.;
    r.players[0].rubbing = true;
    listen(&r, &mut v, 38);
    assert!(v.panel < 0.002 && v.scrape > 0.99);
}

#[test]
fn scraping_continues_after_one_bump_and_stops_after_separating() {
    let mut r = drive(1);
    let mut v = Voice::default();
    r.players[0].speed = 24.;
    r.players[0].rubbing = true;
    for n in 0..255 {
        r.players[0].wall = if n % 48 == 0 { 0.38 } else { 0. };
        v.tick(&r, 0);
    }
    assert_eq!(v.strikes, 1);
    assert!(v.scrape > 0.99);
    r.players[0].rubbing = false;
    listen(&r, &mut v, 97);
    assert!(v.scrape < 0.001);
    r.players[0].rubbing = true;
    r.players[0].wall = 0.38;
    v.tick(&r, 0);
    assert_eq!(v.strikes, 2);
}

#[test]
fn wheelspin_slip_lockup_and_free_rev_are_different() {
    let mut r = drive(0);
    let mut v = Voice::default();
    r.players[0].tyres.spin = 0.91;
    for f in 0..41 {
        r.players[0].speed = f as f32 * 0.178;
        v.tick(&r, 0);
    }
    assert!(v.spin > 0.44 && v.corner == 0. && v.braking == 0.);
    r.players[0].speed = 22.;
    r.players[0].dx = 10.;
    r.players[0].tyres.spin = 0.;
    r.players[0].tyres.scrub = 0.86;
    listen(&r, &mut v, 72);
    assert!(v.spin < 0.001 && v.corner > 0.697 && v.braking == 0.);
    r.prev[0].brake = 1.;
    r.players[0].tyres.locking = 1.;
    listen(&r, &mut v, 72);
    assert!(v.braking > 0.99 && v.corner < 0.001);
    assert_eq!(v.releases, 1);
    r.prev[0].brake = 0.;
    r.players[0].height = 3.;
    listen(&r, &mut v, 36);
    assert!(v.rpm > 2.8 && v.flight > 0.94 && v.roll == 0. && v.braking == 0. && v.corner == 0.);
    r.players[0].height = 0.;
    r.players[0].tyres.scrub = 0.;
    r.players[0].tyres.locking = 0.;
    listen(&r, &mut v, 13);
    assert!(v.roll > 0.721);
}

#[test]
fn free_revs_on_the_line_never_turn_the_wheels_and_similar_cars_do_not_phase_lock() {
    let mut r = drive(4);
    r.stage = Phase::Grid;
    r.kit[1] = r.kit[0];
    let mut v = [Voice::default(); 2];
    for a in &mut r.prev {
        a.gas = 0.787;
    }
    for _ in 0..150 {
        for i in 0..2 {
            v[i].tick(&r, i);
        }
    }
    assert_eq!(v[0], v[1]);
    assert_ne!(v[0].breath(0), v[1].breath(1));
    assert!(v[0].roll == 0. && v[0].rpm > 2. && v[0].starter == 1);
    let before = v;
    r.stage = Phase::Pause;
    listen(&r, &mut v[0], 83);
    assert_eq!(v, before);
    r.cpu = true;
    r.stage = Phase::Run;
    v[1].tick(&r, 1);
    assert!(!v[1].active);
}

#[test]
fn the_rollers_and_the_driver_share_a_motor_and_only_the_owner_is_audible() {
    let mut r = drive(3);
    r.stage = Phase::Bench;
    r.bench = Bench::open(1);
    r.bench.inside = true;
    r.kit[1] = Kit::new(0);
    let mut v = [Voice::default(); 2];
    for _ in 0..120 {
        r.bench.tick(
            0,
            Input {
                a: true,
                ..Input::default()
            },
            Input::default(),
        );
        for i in 0..2 {
            v[i].tick(&r, i);
        }
    }
    assert!(!v[0].active);
    assert!(v[1].mesh > 0.99 && v[1].rpm > 2.97 && v[1].drive > 0.85 && v[1].cabin > 0.99);
    assert_eq!(v[1].starter, 1);
    for _ in 0..520 {
        r.bench.tick(0, Input::default(), Input::default());
        v[1].tick(&r, 1);
    }
    assert_eq!(v[1].releases, 1);
    assert_eq!(v[1].drive, 0.);
    assert_eq!(v[1].mesh, 0.);
}
#[test]
fn the_shared_deck_changes_music_without_moving_either_selector() {
    let mut r = Race::default();
    let z = Input::default();
    let before = r.kit;
    once(&mut r, Input { pause: true, ..z });
    assert!(r.radio.open);
    assert_eq!(r.song(), 0);
    // The two pads press right together and advance one tape.
    r.tick([Input { x: 1., ..z }; 2]);
    for _ in 0..15 {
        r.tick([Input { x: 1., ..z }; 2]);
    }
    assert_eq!(r.radio.record, 1);
    r.tick([z; 2]);
    for song in 1..radio::SONGS.len() {
        once(&mut r, Input { x: 1., ..z });
        assert_eq!(r.score().unwrap().index, song);
    }
    once(&mut r, Input { y: -1., ..z });
    once(&mut r, Input { x: -1., ..z });
    assert_eq!(r.radio.level, [7, 10, 10]);
    for level in [0, 7] {
        once(&mut r, Input { a: true, ..z });
        assert_eq!(r.radio.level, [level, 10, 10]);
    }
    once(&mut r, Input { b: true, ..z });
    assert!(!r.radio.open);
    assert_eq!(r.kit, before);
    assert_eq!(r.stage, Phase::Box);
    once(&mut r, Input { inspect: true, ..z });
    assert!(r.score().is_none());
}
#[test]
fn the_tape_keeps_its_place_when_players_pause_and_ducks_for_the_cat() {
    for k in 0..5 {
        let mut r = go(k, false);
        let z = Input::default();
        r.elapsed = 6.;
        let playing = r.score().unwrap();
        assert_eq!(playing.index, k + 1);
        let state = r.players.map(|p| p.d);
        r.pause();
        let held = r.score().unwrap();
        assert_eq!(held.index, playing.index);
        assert!(held.tune < playing.tune && held.rhythm < playing.rhythm);
        for _ in 0..2 {
            once(&mut r, Input { y: 1., ..z });
        }
        assert_eq!(r.pause_choice, 3);
        once(&mut r, Input { a: true, ..z });
        assert!(r.radio.open);
        assert!(r.score().unwrap().tune > playing.tune);
        once(&mut r, Input { b: true, ..z });
        assert!(!r.radio.open);
        assert_eq!(r.players.map(|p| p.d), state);
        assert_eq!(r.stage, Phase::Pause);
        once(&mut r, Input { pause: true, ..z });
        assert_eq!(r.stage, Phase::Run);
        if k == 0 {
            r.players[0].d = r.track().paw - 26.;
            r.players[0].x = 2.4;
            assert!(r.paw_warning(r.players[0]));
            assert!(r.score().unwrap().tune < playing.tune * 0.61);
        }
    }
}
#[test]
fn tread_speed_drives_the_motor_and_only_loaded_tyres_excite_the_road() {
    use race::road::Surface;
    let mut r = drive(0);
    let p = &mut r.players[0];
    p.speed = 6.01;
    p.tyres.ready = true;
    p.springs.contacts = 15;
    p.springs.load = [1.; 4];
    for t in &mut p.tyres.wheel {
        t.tread = 6.01;
    }
    p.ground[0].material = Surface::Cloth;
    p.ground[1].material = Surface::Cloth;
    let mut v = Voice::default();
    listen(&r, &mut v, 96);
    assert!((v.road.cloth - 0.5).abs() < 0.001);
    let planted = v.rpm;
    r.players[0].tyres.wheel[3].tread = 11.4;
    listen(&r, &mut v, 48);
    assert!((planted - v.rpm).abs() < 0.001);
    r.players[0].tyres.wheel[0].tread = 11.4;
    r.players[0].tyres.spin = 0.78;
    listen(&r, &mut v, 48);
    assert!(v.rpm > planted + 0.29 && v.spin > 0.72);
    r.players[0].springs.contacts = 0;
    listen(&r, &mut v, 52);
    assert!(v.roll == 0. && v.corner == 0. && v.spin == 0. && v.flight > 0.99);
    r.players[0].springs.contacts = 12;
    listen(&r, &mut v, 47);
    assert!(v.road.cloth == 0. && v.roll > 0.3);
}

#[test]
fn a_single_wheel_strike_is_directional_and_the_rebound_is_quiet() {
    let mut r = drive(3);
    r.players[0].speed = 20.;
    r.players[0].springs.contacts = 15;
    r.players[0].springs.load = [1., 1., 1., 1.];
    let mut v = Voice::default();
    listen(&r, &mut v, 51);
    assert_eq!(v.road.bumps, 0);
    r.players[0].springs.piston[0] = 6.81;
    r.players[0].springs.load[0] = 3.79;
    listen(&r, &mut v, 4);
    assert_eq!(v.road.bumps, 1);
    assert!(v.road.kick > 0.95 && v.road.bias < 0.);
    r.players[0].springs.piston[0] = -6.81;
    listen(&r, &mut v, 107);
    assert_eq!(v.road.bumps, 1);
    r.players[0].springs.piston[3] = 4.6;
    r.players[0].springs.load[3] = 3.79;
    v.tick(&r, 0);
    assert_eq!(v.road.bumps, 2);
    assert!(v.road.bias > 0.);
}

#[test]
fn overtake_signatures_have_a_cooldown_and_ignore_the_parallel_tunnel() {
    let mut r = drive(0);
    r.extras = true;
    let mut v = Voice::default();
    r.players[0].speed = 19.;
    r.players[0].d = 550.;
    r.players[0].route = -1;
    for i in [2, 3, 4] {
        r.kit[i] = Kit::guest(i);
        r.players[i].speed = 30.;
        r.players[i].d = 545.;
        r.players[i].x = 2.24;
        r.players[i].route = if i == 2 { 1 } else { -1 };
    }
    v.tick(&r, 0);
    r.players[2].d = 549.;
    v.tick(&r, 0);
    assert_eq!(v.traffic.passes, 0);
    r.players[3].d = 549.;
    v.tick(&r, 0);
    assert_eq!(v.traffic.passes, 1);
    assert_eq!(v.traffic.other, 3);
    r.players[4].d = 549.;
    listen(&r, &mut v, 70);
    assert_eq!(v.traffic.passes, 1);
    assert!(v.traffic.level > 0.39 && v.traffic.pan > 0.);
}

#[test]
fn the_count_has_headroom_even_with_a_key_held_from_the_start() {
    for n in 0..6 {
        let mut r = Race {
            extras: false,
            ..Race::two_players()
        };
        let car = Kit::new(n);
        r.kit = [car; SLOTS];
        r.start(true);
        let mut v = Voice::default();
        let mut early = 0f32;
        let mut top = 0f32;
        let pedal = Input {
            gas: 1.,
            ..Default::default()
        };
        let mut t = 0;
        while r.stage == Phase::Grid {
            r.tick([pedal, Input::default()]);
            v.tick(&r, 0);
            let p = r.players[0];
            top = top.max(p.power.rev);
            assert_eq!(p.speed, 0.);
            assert!(r.players[1].power.rev < 0.24);
            if t == 90 {
                early = p.power.rev;
            }
            t += 1;
        }
        let staged = r.players[0].power.rev;
        assert!(
            early > 0.30 && staged > early + 0.07 && staged < 0.81 && top < 0.84,
            "{} {early} {staged} {top}",
            car.name()
        );
        // Acceleration, rather than a count-in beep, must carry the
        // audible climb into the first actual upshift.
        let mut first = 0f32;
        for _ in 0..184 {
            r.tick([pedal, Input::default()]);
            v.tick(&r, 0);
            first = first.max(r.players[0].power.rev);
            if v.shifts > 0 {
                break;
            }
        }
        assert!(
            v.shifts == 1 && first > top + 0.08 && v.road.bumps == 0,
            "{} {first} {top} {} {}",
            car.name(),
            v.shifts,
            v.road.bumps
        );
    }
}

#[test]
fn ignition_recovers_between_pushes_even_when_the_player_feathers_the_button() {
    let mut r = drive(1);
    let mut v = Voice::default();
    r.players[0].burn = true;
    listen(&r, &mut v, 31);
    assert!(v.boost > 0.94 && v.pressure == 1.);
    r.players[0].burn = false;
    listen(&r, &mut v, 21);
    assert!(v.boost < 0.16 && v.pressure > 0.7);
    r.players[0].burn = true;
    listen(&r, &mut v, 1);
    assert!(v.pressure == 1.);
    r.players[0].burn = false;
    listen(&r, &mut v, 124);
    assert_eq!(v.pressure, 0.);
}
