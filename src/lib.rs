use race::{Input, Phase, Race};
mod display;
mod effects;
mod marks;
mod paint;
mod players;
mod powertrain;
mod race;
mod scene;
mod sound;
mod split;
mod track;
mod tray;
use thrum::prelude::*;
mod art;
mod car;
mod rules;
mod sunlight;
mod suspension;
use car::Car;

// Choose once so both cameras and the slots reserved for them always agree.
// For stills, FLOOR_QUALITY=photo enables live mirrors and four samples per pixel.
fn photo() -> bool {
    static PHOTO: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *PHOTO.get_or_init(|| std::env::var("FLOOR_QUALITY").as_deref() == Ok("photo"))
}

pub fn game() -> Game {
    Game::new("Floor It!")
        .max_entities(1024)
        .scene_panes(2)
        .pane_supersampling(photo())
        .pane_floor_reflections(photo())
        // Baked together from the assembled bedroom by tools/daylight.py.
        .pane_daylight(
            sunlight::LOW,
            sunlight::HIGH,
            sunlight::CELLS,
            sunlight::FIELD,
        )
        .pane_floor_shade(0.82, [1856, 1424], include_bytes!("ground.bin"))
        .pane_reflections(17.4, [19, 3, 15], 96, include_bytes!("specular.bin"))
        .view_stream(270000, 512, include_bytes!("surface.rgba"))
        .look(
            thrum::Look::plain()
                .edges(thrum::Edges::Rough)
                .exposure(0.21)
                .lamps(16)
                .drawn_lamps(scene::EFFECT_LIGHTS)
                .bloom(0.313),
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
mod keyboard;
macro_rules! bindings {
    ($($name:ident $key:ident),*) => {
        #[derive(LocalActions)]
        struct KeysHere {
            $(#[bind(Key::$key)] $name: Button,)*
        }
        impl KeysHere {
            fn snapshot(&self) -> keyboard::Keys {
                keyboard::Keys {
                    $($name:keyboard::Tap{held:self.$name.held,pressed:self.$name.pressed},)*
                }
            }
        }
    }
}
keyboard::layout!(bindings);
#[derive(Default)]
struct Session {
    race: Race,
    tray: tray::Tray,
    film: race::flag::Film,
    split: split::Split,
    voices: [powertrain::Voice; 2],
    horns: powertrain::horns::Horns,
    players: players::Players<PadId>,
    canvas: paint::Canvas,
    remainder: f32,
    marks: marks::Marks,
    init: bool,
    preview: bool,
    auto_drive: bool,
    held_view: bool,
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
    let (mut input, mut horns, typed) = k.snapshot().read(&session.race);
    let paused =
        session
            .players
            .arrange(&mut session.race, || seats.pads().map(|(id, _)| id), typed);
    for (id, p) in seats.pads() {
        let Some(i) = session.players.seat(id) else {
            continue;
        };
        let a = &mut input[i];
        let button = |key| p.down(key) || seats.pad_pressed(id, key);
        let sign = |n| if button(n) { 1. } else { 0. };
        let bench = session.race.stage == Phase::Bench;
        let dx = sign(Pad::DPAD_RIGHT) - sign(Pad::DPAD_LEFT);
        let dy = sign(Pad::DPAD_UP) - sign(Pad::DPAD_DOWN);
        if bench && (dx != 0. || dy != 0.) {
            a.panel = [dx as i8, dy as i8];
        }
        let x = if !bench && dx != 0. {
            dx
        } else {
            p.travel(Pad::LEFT_STICK_X)
        };
        let y = if !bench && dy != 0. {
            dy
        } else {
            p.travel(Pad::LEFT_STICK_Y)
        };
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
                Pad::LEFT_STICK_CLICK,
                Pad::RIGHT_STICK_CLICK,
            ]
            .into_iter()
            .any(button);
        if used && !typed[i] {
            session.players.pad_used(i);
        }
        let horizontal = session.race.pad_x(x);
        if horizontal != 0. && !a.digital {
            a.x = horizontal;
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
        a.north |= button(Pad::NORTH);
        a.previous |= button(Pad::LEFT_SHOULDER);
        a.gear |= button(Pad::RIGHT_SHOULDER);
        a.lights |= !bench && session.race.course < 3 && button(Pad::DPAD_UP);
        a.pause |= button(Pad::START);
        // A diagonal steering input must never touch either pedal.
        a.gas = a.gas.max(p.travel(Pad::RIGHT_TRIGGER));
        a.brake = a.brake.max(p.travel(Pad::LEFT_TRIGGER));
    }
    if paused {
        // A held confirm or pending tap must not dismiss the unplug notice.
        session.pending = None;
        session.race.prev = input;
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
    mut options: Options,
) {
    let s = &mut *state;
    let (mut input, horn_keys) = sample(s, seats, k);
    // View is a camera switch on the road. Only the host can use it
    // to fill the TV, while the cars are still in the box. Sample before
    // replaying pending physics input so one tap cannot toggle twice.
    let full_screen = options.full_screen();
    if let Some(full) = full_screen
        && s.race.stage == Phase::Box
        && !s.race.radio.open
        && input[0].view
        && !s.held_view
    {
        options.set_full_screen(!full);
    }
    s.held_view = input[0].view;
    if let Some(prior) = s.pending.take() {
        for (now, was) in input.iter_mut().zip(prior) {
            now.retain_presses(was);
        }
    }
    if !s.init {
        s.init = true;
        s.auto_drive = std::env::var("FLOOR_AUTODRIVE").as_deref() == Ok("1");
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
            // Recorded sticks go out of sync when the display drops a frame.
            // For a timing drive, let each driver read the road on every physics
            // step. Seats, cars, contacts, effects and cameras all run as usual.
            let controls = if s.auto_drive && s.race.stage == Phase::Run {
                std::array::from_fn(|i| s.race.bot(i))
            } else {
                input
            };
            s.race.tick(controls);
            s.film.record(&s.race);
            s.tray.tick(&s.race);
            s.split.tick(&s.race);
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
    if s.auto_drive && (r.elapsed / 5.).floor() > (before.elapsed / 5.).floor() {
        let lap = r.track().length;
        eprintln!(
            "floor-drive {:.2} {} {} {:.3} {:.3}",
            r.elapsed,
            r.course,
            r.active(),
            r.players[0].d / lap,
            r.players[1].d / lap
        );
    }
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
        if r.stage == Phase::Box {
            for b in horns.iter().flatten() {
                s.tray.toot(b.toy, b.source);
            }
        }
        sound::signals(&mut audio, r, &before, horns);
        sound::cues(&mut audio, r, &before, &s.voices, &audible);
    }
    for i in 0..r.humans() {
        let p = r.players[i];
        let b = before.players[i];
        if let Some(id) = s.players.pad(i) {
            if p.finish.is_some() && b.finish.is_none() && r.stage == Phase::Run {
                seats.pulse(id, 0.478, 0.097);
            } else if p.rub.count > b.rub.count {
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
                let press = (p.contact.speed / 17.).min(1.);
                if p.contact.padded() {
                    seats.pulse(id, 0.064 + 0.204 * press, 0.139);
                } else {
                    seats.pulse(id, 0.114 + 0.449 * press, 0.084);
                }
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
    let frame_race = s.film.showing(r);
    s.cars = scene::cars(frame_race, if s.clean { None } else { Some(&s.tray) });
    scene::illuminate(&mut d, frame_race, &s.cars);
    let [width, height] = d.picture_size().unwrap_or([1600., 900.]);
    let views = if r.flagged()
        || r.shared_finish()
        || matches!(r.stage, Phase::Map | Phase::Box | Phase::Bench)
    {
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
            s.film.angle(r),
        );
        let watched = if frame_race.spectating(i) { 1 - i } else { i };
        s.sight[i] = scene::Sight::from_camera(g, s.cars[watched], frame_race.cockpit(i));
        effects::draw(g, frame_race, &s.cars, i, s.coverage[i], &s.marks);
        if !s.clean {
            display::view(
                g,
                r,
                &s.cars,
                i,
                s.players.labels(),
                s.players.missing(i),
                s.split.seconds(r),
                full_screen,
            );
        }
        if !g.data.is_empty() {
            let ok = d.view_layer(area, &g.data);
            debug_assert!(ok && g.data.len() <= paint::VIEW_VERTICES);
        }
    }
}
