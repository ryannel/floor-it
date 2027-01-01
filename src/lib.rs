use race::{Input, Phase, Race};
mod display;
mod effects;
mod marks;
mod paint;
mod powertrain;
mod race;
mod scene;
mod sound;
mod track;
use thrum::prelude::*;
mod art;
mod car;
mod rules;
mod suspension;
use car::Car;
pub fn game() -> Game {
    Game::new("Floor It!")
        .max_entities(1024)
        .scene_panes(2)
        .view_stream(270000, 256, include_bytes!("surface.rgba"))
        .look(
            thrum::Look::plain()
                .edges(thrum::Edges::Rough)
                .exposure(0.21)
                .lamps(16)
                .drawn_lamps(scene::EFFECT_LIGHTS)
                .bloom(0.28),
        )
        .add(rules_module!(crate::rules))
        .scene((rules::world, screen))
}
fn screen(s: &mut Scene) {
    s.sky(scene::AFTERNOON);
    s.camera(Camera3d::looking_at([0., 320., 0.], [0., 440., -2.]));
    s.each_frame(show);
    s.each_frame(scene::bench_sky);
    s.each_frame(sound::motors);
    s.each_frame(sound::score);
    s.each_frame(scene::dress);
    s.each_frame(scene::fort_lamps);
}
#[derive(LocalActions)]
struct KeysHere {
    #[bind(Key::Z)]
    first_horn: Button,
    #[bind(Key::X)]
    second_horn: Button,
    #[bind(Key::W)]
    w: Button,
    #[bind(Key::A)]
    a: Button,
    #[bind(Key::S)]
    s: Button,
    #[bind(Key::D)]
    d: Button,
    #[bind(Key::F)]
    go: Button,
    #[bind(Key::Q)]
    first_springs: Button,
    #[bind(Key::B)]
    second_springs: Button,
    #[bind(Key::G)]
    first_mode: Button,
    #[bind(Key::R)]
    cancel: Button,
    #[bind(Key::Up)]
    up: Button,
    #[bind(Key::Down)]
    down: Button,
    #[bind(Key::Left)]
    left: Button,
    #[bind(Key::Right)]
    right: Button,
    #[bind(Key::Enter)]
    enter: Button,
    #[bind(Key::M)]
    second: Button,
    #[bind(Key::N)]
    back: Button,
    #[bind(Key::P)]
    pause: Button,
    #[bind(Key::Shift)]
    brake: Button,
    #[bind(Key::T)]
    left_previous: Button,
    #[bind(Key::K)]
    right_previous: Button,
    #[bind(Key::Space)]
    first_look: Button,
    #[bind(Key::U)]
    second_look: Button,
    #[bind(Key::Y)]
    practice: Button,
    #[bind(Key::E)]
    left_gear: Button,
    #[bind(Key::L)]
    right_gear: Button,
    #[bind(Key::C)]
    first_view: Button,
    #[bind(Key::I)]
    second_view: Button,
    #[bind(Key::V)]
    first_rear: Button,
    #[bind(Key::O)]
    second_rear: Button,
    #[bind(Key::H)]
    left_lamps: Button,
    #[bind(Key::J)]
    right_lamps: Button,
}
#[derive(Default)]
struct Session {
    race: Race,
    // Preserve the actual instant a player takes the tape. Finish
    // order, scores and rematches keep running on the live state.
    snap: Option<Box<Race>>,
    voices: [powertrain::Voice; 2],
    horns: powertrain::horns::Horns,
    ids: [Option<PadId>; 2],
    // A connected controller may be lying on the table.
    keyboard: [bool; 2],
    canvas: paint::Canvas,
    remainder: f32,
    marks: marks::Marks,
    init: bool,
    missing: bool,
    preview: bool,
    pending: Option<[Input; 2]>,
    cars: [Car; crate::race::SLOTS],
    coverage: [[f32; crate::race::SLOTS]; 2],
    sight: [scene::Sight; 2],
    clearance: [Spring; 2],
    clean: bool,
}
fn sample(
    session: &mut Session,
    seats: LocalSeats,
    k: MyInput<KeysHere>,
) -> ([Input; 2], [bool; 2]) {
    let held = |b: Button| b.held || b.pressed;
    let axis = |b: Button| if held(b) { 1. } else { 0. };
    // Stick and arrows control altitude. A dive must not also brake.
    let flying = session.race.course == 3
        && matches!(session.race.stage, Phase::Grid | Phase::Run | Phase::Pause);
    let racing = matches!(session.race.stage, Phase::Grid | Phase::Run);
    // Honking has no effect on a car's handling.
    let mut horns = [held(k.first_horn), held(k.second_horn)];
    let mut input = [
        Input {
            panel: [
                (axis(k.right) - axis(k.left)) as i8,
                (axis(k.up) - axis(k.down)) as i8,
            ],
            view: held(k.first_view),
            rear: held(k.first_rear),
            inspect: !racing && held(k.first_look),
            gear: !flying && held(k.left_gear),
            lights: held(k.left_lamps),
            x: axis(k.d) - axis(k.a),
            digital: held(k.d) || held(k.a),
            y: axis(k.w) - axis(k.s),
            a: held(k.go) || racing && held(k.first_look),
            b: held(k.cancel),
            setup: held(k.first_mode),
            springs: held(k.first_springs),
            pause: held(k.pause),
            solo: held(k.practice),
            previous: held(k.left_previous),
            gas: if flying { axis(k.left_gear) } else { axis(k.w) },
            brake: if flying {
                axis(k.first_mode)
            } else {
                axis(k.s).max(if racing { axis(k.brake) } else { 0. })
            },
        },
        Input {
            panel: [(axis(k.d) - axis(k.a)) as i8, (axis(k.w) - axis(k.s)) as i8],
            view: held(k.second_view),
            rear: held(k.second_rear),
            inspect: held(k.second_look),
            gear: !flying && held(k.right_gear),
            lights: held(k.right_lamps),
            x: axis(k.right) - axis(k.left),
            digital: held(k.right) || held(k.left),
            y: axis(k.up) - axis(k.down),
            a: held(k.enter),
            b: held(k.back),
            setup: held(k.second),
            springs: held(k.second_springs),
            previous: held(k.right_previous),
            gas: if flying {
                axis(k.right_gear)
            } else {
                axis(k.up)
            },
            brake: if flying {
                axis(k.second)
            } else {
                axis(k.down).max(if racing { axis(k.second) } else { 0. })
            },
            ..Default::default()
        },
    ];
    let typed = std::array::from_fn::<_, 2, _>(|i| {
        let a = input[i];
        a.x != 0.
            || a.y != 0.
            || a.gas > 0.
            || a.brake > 0.
            || a.a
            || a.b
            || a.lights
            || a.inspect
            || a.setup
            || a.pause
            || a.solo
            || a.view
            || a.gear
            || a.previous
            || a.springs
            || a.rear
            || horns[i]
    });
    for i in 0..2 {
        if typed[i] {
            session.keyboard[i] = true;
        }
        if let Some(old) = session.ids[i] {
            if !seats.pads().any(|(id, _)| id == old) {
                session.ids[i] = None;
                if !session.keyboard[i] && (i == 0 || !session.race.cpu) {
                    session.race.pause();
                    session.missing = true;
                    session.race.kit[i].ready = false;
                }
            }
        }
    }
    // Lock seats at the grid. In the box a single pad takes P1 by default.
    // Choosing P1 on WASD first leaves the other toy for the pad.
    if session.race.stage == Phase::Box
        && seats.pads().count() == 1
        && !session.race.kit[1].ready
        && !session.race.kit[0].ready
        && let Some((id, _)) = seats.pads().next()
    {
        if typed[0] && !typed[1] && !input[0].solo {
            session.ids = [None, Some(id)];
            session.keyboard[1] = false;
        } else if typed[1] || input[0].solo {
            session.ids = [Some(id), None];
            session.keyboard[0] = typed[0];
        }
    }
    for (id, p) in seats.pads() {
        let Some(i) = session
            .ids
            .iter()
            .position(|v| *v == Some(id))
            .or_else(|| session.ids.iter().position(Option::is_none))
        else {
            continue;
        };
        session.ids[i] = Some(id);
        let a = &mut input[i];
        let button = |key| p.down(key) || seats.pad_pressed(id, key);
        let sign = |n| if button(n) { 1. } else { 0. };
        let bench = session.race.stage == Phase::Bench;
        let dx = sign(Pad::DPAD_RIGHT) - sign(Pad::DPAD_LEFT);
        let dy = sign(Pad::DPAD_UP) - sign(Pad::DPAD_DOWN);
        if bench && (dx != 0. || dy != 0.) {
            a.panel = [dx as i8, dy as i8];
        }
        let x = p.travel(Pad::LEFT_STICK_X) + if bench { 0. } else { dx };
        let y = p.travel(Pad::LEFT_STICK_Y) + if bench { 0. } else { dy };
        let used = x.abs() > 0.16
            || y.abs() > 0.24
            || p.travel(Pad::RIGHT_TRIGGER) > 0.08
            || p.travel(Pad::LEFT_TRIGGER) > 0.08
            || [
                Pad::SOUTH,
                Pad::EAST,
                Pad::WEST,
                Pad::NORTH,
                Pad::START,
                Pad::LEFT_SHOULDER,
                Pad::RIGHT_SHOULDER,
                Pad::SELECT,
            ]
            .into_iter()
            .any(button);
        if used && !typed[i] {
            session.keyboard[i] = false;
        }
        if x.abs() > 0.05 && !a.digital {
            a.x = x.clamp(-1., 1.);
            a.digital = !bench && dx != 0.;
        }
        if y.abs() > 0.05 && a.y == 0. {
            a.y = y.clamp(-1., 1.);
        }
        a.rear |= button(Pad::RIGHT_STICK_CLICK) || p.travel(Pad::RIGHT_STICK_Y) < -0.68;
        a.view |= button(Pad::SELECT)
            || session.race.stage == Phase::Bench && p.travel(Pad::LEFT_TRIGGER) > 0.53;
        a.inspect |= p.travel(Pad::RIGHT_TRIGGER) > 0.42;
        a.a |= button(Pad::SOUTH);
        a.b |= button(Pad::EAST);
        a.setup |= button(Pad::WEST);
        horns[i] |= p.travel(Pad::RIGHT_STICK_Y) > 0.73
            || match session.race.stage {
                Phase::Box => p.travel(Pad::LEFT_TRIGGER) > 0.51,
                Phase::Grid | Phase::Run => button(Pad::WEST),
                _ => false,
            };
        a.springs |= button(Pad::LEFT_STICK_CLICK);
        a.solo |= button(Pad::NORTH);
        a.previous |= button(Pad::LEFT_SHOULDER);
        a.gear |= button(Pad::RIGHT_SHOULDER);
        a.lights |= !bench && session.race.course < 3 && button(Pad::DPAD_UP);
        a.pause |= button(Pad::START);
        // A diagonal steering input must never touch either pedal.
        a.gas = a.gas.max(p.travel(Pad::RIGHT_TRIGGER));
        a.brake = a.brake.max(p.travel(Pad::LEFT_TRIGGER));
    }
    (input, horns)
}
fn show(
    mut d: Draw3d,
    seats: LocalSeats,
    k: MyInput<KeysHere>,
    frame: Frame,
    mut state: Screen<Session>,
    mut audio: Audio,
    mut mix: Screen<Mix>,
) {
    let s = &mut *state;
    let (mut input, horn_keys) = sample(s, seats, k);
    if let Some(prior) = s.pending.take() {
        for (now, was) in input.iter_mut().zip(prior) {
            now.retain_presses(was);
        }
    }
    if !s.init {
        s.init = true;
        if cfg!(debug_assertions)
            && let Ok(value) = std::env::var("FLOOR_PREVIEW")
        {
            s.preview = !value.is_empty() && !value.starts_with("drive,");
            s.clean = scene::preview(&mut s.race, &value);
        }
    }
    // Seat-relative sound stage. The two chase cameras can be a kilometre apart.
    audio.listen_from([0.; 3], [1., 0., 0.]);
    let levels =
        [mix.music, mix.effects, mix.master].map(|v| (v * 10.).round().clamp(0., 10.) as u8);
    s.race.radio.level = levels;
    let before = s.race.clone();
    let audible = s.voices;
    s.remainder += frame.dt().clamp(0., 0.1);
    if !s.preview {
        // A short tap can occupy a single display frame on a 144 Hz panel.
        if s.remainder < race::STEP {
            s.pending = Some(input);
        }
        while s.remainder >= race::STEP {
            s.race.tick(input);
            if s.race.stage == Phase::Grid {
                s.snap = None;
            } else if matches!(s.race.stage, Phase::Run | Phase::Results)
                && s.snap.is_none()
                && s.race.humans() == 2
                && !s.race.cup
                && s.race.players[..2].iter().any(|p| p.finish.is_some())
            {
                let mut photo = Box::new(s.race);
                photo.stage = Phase::Results;
                s.snap = Some(photo);
            }
            s.marks.tick(&s.race);
            for (i, voice) in s.voices.iter_mut().enumerate() {
                voice.tick(&s.race, i);
            }
            s.remainder -= race::STEP;
        }
    } else {
        s.race.clock += frame.dt();
        s.remainder = 0.;
    }
    let r = &s.race;
    let [music, effects, master] = r.radio.level;
    if music != levels[0] {
        mix.music = music as f32 * 0.1;
    }
    if effects != levels[1] {
        mix.effects = effects as f32 * 0.1;
    }
    if master != levels[2] {
        mix.master = master as f32 * 0.1;
    }
    if !s.preview {
        let horns = s.horns.listen(r, &before, horn_keys);
        sound::signals(&mut audio, r, &before, horns);
        sound::cues(&mut audio, r, &before, &s.voices, &audible);
    }
    if r.stage != Phase::Pause || s.ids.iter().all(Option::is_some) {
        s.missing = false;
    }
    for i in 0..r.humans() {
        let p = r.players[i];
        let b = before.players[i];
        if let Some(id) = s.ids[i].filter(|_| !s.keyboard[i]) {
            if p.rub.count > b.rub.count {
                seats.pulse(
                    id,
                    0.154 + 0.407 * p.rub.intensity,
                    0.06 + 0.049 * p.rub.intensity,
                );
            } else if p.hits > b.hits {
                seats.pulse(id, 0.766, 0.215);
            } else if p.land > b.land {
                seats.pulse(id, 0.526, 0.102);
            } else if p.bursts > b.bursts {
                seats.pulse(id, 0.63, 0.212);
            } else if r.course < 3
                && r.stage == Phase::Run
                && r.elapsed < 2.1
                && b.speed < 0.78
                && p.speed >= 0.78
            {
                seats.pulse(id, 0.44, 0.128);
            } else if p.contact.count > b.contact.count {
                seats.pulse(id, 0.114 + 0.449 * (p.contact.speed / 17.).min(1.), 0.084);
            } else if p.contact.strikes > b.contact.strikes
                || (p.contact.grind > 0.085
                    && p.speed > 5.
                    && (r.elapsed * 13.).floor() > (before.elapsed * 13.).floor())
            {
                seats.pulse(id, 0.073 + 0.213 * p.contact.flare, 0.05);
            } else if p.cards > b.cards {
                seats.pulse(id, 0.156, 0.05);
            } else if p.drift.caught > b.drift.caught {
                seats.pulse(id, 0.226, 0.069);
            } else if r.course < 3 && p.power.shaft.up > b.power.shaft.up && p.grounded() {
                seats.pulse(id, 0.129, 0.046);
            } else if r.stage == Phase::Grid
                && r.course < 3
                && p.power.rev > 0.31
                && (r.countdown * 8.).floor() < (before.countdown * 8.).floor()
            {
                seats.pulse(id, 0.083 * p.power.rev, 0.046);
            } else if p.launches > b.launches {
                seats.pulse(id, 0.229, 0.098);
            } else if p.charged() && !b.charged() && before.stage == Phase::Run {
                seats.pulse(id, 0.166, 0.061);
            } else if r.kit[i].ready && !before.kit[i].ready {
                seats.pulse(id, 0.237, 0.086);
            } else if p.trip.rewinds > b.trip.rewinds || (p.trip.snoozed && !b.trip.snoozed) {
                seats.pulse(id, 0.277, 0.091);
            } else if s.voices[i].road.bumps > audible[i].road.bumps
                && s.voices[i].road.kick > 0.778
            {
                seats.pulse(id, 0.072 + 0.109 * s.voices[i].road.kick, 0.047);
            } else if p.drift.loose > 0.29
                && p.grounded()
                && p.tyres.scrub > 0.24
                && (r.elapsed * 8.).floor() > (before.elapsed * 8.).floor()
            {
                seats.pulse(id, 0.038 + 0.119 * p.tyres.scrub, 0.048);
            } else if s.voices[i].catches > audible[i].catches {
                seats.pulse(id, 0.121, 0.043);
            }
        }
    }
    let frame_race = if r.shared_finish() {
        s.snap.as_deref().unwrap_or(r)
    } else {
        r
    };
    s.cars = scene::cars(frame_race, s.clean);
    scene::illuminate(&mut d, frame_race, &s.cars);
    let [width, height] = d.picture_size().unwrap_or([1600., 900.]);
    let views = if r.shared_finish() || matches!(r.stage, Phase::Map | Phase::Box | Phase::Bench) {
        1
    } else {
        r.humans()
    };
    s.coverage = [[1.; crate::race::SLOTS]; 2];
    s.sight = Default::default();
    for i in 0..views {
        let g = &mut s.canvas;
        let size = 1. / views as f32;
        let area = [i as f32 * size, 0., size, 1.];
        g.span = 1000. * width * size / height;
        g.data.clear();
        g.depth = 1.;
        g.alpha = 1.;
        // Track the drafting offset with Thrum's critically damped Spring.
        // Leave the actual road, ramp arc, driver and cockpit perfectly live.
        let lift = &mut s.clearance[i];
        match r.stage {
            Phase::Grid | Phase::Run => {
                lift.toward(r.chase_room(i), seconds(0.51), frame);
            }
            Phase::Pause => {}
            _ => *lift = Spring::default(),
        }
        s.coverage[i] = scene::camera(
            &mut d,
            g,
            frame_race,
            &s.cars,
            i,
            area,
            s.clean,
            lift.value(),
        );
        s.sight[i] = scene::Sight::from_camera(g, s.cars[i], frame_race.cockpit(i));
        effects::draw(g, frame_race, &s.cars, i, s.coverage[i], &s.marks);
        if !s.clean {
            display::view(
                g,
                r,
                &s.cars,
                i,
                std::array::from_fn(|j| s.ids[j].is_some() && !s.keyboard[j]),
                s.missing,
            );
        }
        if !g.data.is_empty() {
            let ok = d.view_layer(area, &g.data);
            debug_assert!(ok && g.data.len() <= paint::VIEW_VERTICES);
        }
    }
}
