//! One shared room with two moving listeners.
//! Seat placement is listener-relative, including on the dyno.
use crate::{
    Session,
    art::{contact as f, course as c},
    powertrain::Voice,
    race::{Impact, Phase, Race},
};
use thrum::prelude::*;
mod banks;
mod house;
mod workshop;
use banks::CARS;

fn position(r: &Race, seat: usize) -> f32 {
    if r.cpu || r.stage == Phase::Bench {
        0.
    } else if seat == 0 {
        -1.59
    } else {
        1.59
    }
}
fn one(audio: &mut Audio, clip: SoundAsset, x: f32, gain: f32, pitch: f32) {
    if gain > 0.0001 {
        audio
            .play(clip)
            .at([x, 0., -2.])
            .radius(15.)
            .pitch(pitch.clamp(0.50, 1.98))
            .volume(gain.min(1.))
            .limit(8);
    }
}
pub fn signals(
    audio: &mut Audio,
    r: &Race,
    prior: &Race,
    horns: [Option<crate::powertrain::horns::Beep>; 3],
) {
    const SOUNDS: [SoundAsset; crate::race::SLOTS] = [
        c::HORN_BUTTON,
        c::HORN_PARCEL,
        c::HORN_COMET,
        c::HORN_GRAPE,
        c::HORN_TANGO,
        c::HORN_FRANK,
        c::HORN_SKIPPER,
        c::HORN_SCOOPS,
        c::HORN_ORBIT,
        c::HORN_CHOMP,
        c::HORN_CABBIE,
        c::HORN_WHISTLE,
        c::HORN_ALARM,
        c::HORN_STATIC,
        c::HORN_MATCHSTICK,
        c::HORN_KICKFLIP,
        c::HORN_DODGEM,
        c::HORN_SUNSET,
        c::HORN_SOAPBOX,
        c::HORN_RALLY,
    ];
    for b in horns.into_iter().flatten() {
        let player = b.listener == b.source;
        let x = position(r, b.listener) + b.pan;
        let gain = if !player {
            0.219
        } else if r.stage == Phase::Run {
            0.513
        } else {
            0.421
        };
        // Two copies of the same toy still sound like two little horns.
        let rate = if player && b.listener == 1 { 1.033 } else { 1. };
        one(audio, SOUNDS[b.toy], x, gain, rate);
    }
    if r.stage == Phase::Run
        && prior.stage == Phase::Run
        && let Some(b) = crate::powertrain::horns::rubber(r, prior)
    {
        let q = r.players[b.source];
        let f = q.skirt.strength;
        let p = r.players[b.listener];
        let near = 1. - crate::track::smooth((p.d - q.d).hypot(p.x - q.x) / 9.);
        let clip = if f > 0.53 { c::RUBBER_BANK } else { c::RUBBER };
        one(
            audio,
            clip,
            position(r, b.listener) + b.pan,
            (0.276 + 0.251 * f) * near,
            1.079 - 0.234 * f,
        );
    }
}

fn light_switch(a: &mut Audio, toy: usize, on: bool, x: f32) {
    one(a, if on { f::SWITCH } else { f::TOGGLE }, x, 0.419, 1.);
    if toy == 4 {
        one(a, f::LAMPS, x, 0.301, if on { 1.19 } else { 1.37 });
    }
}

pub fn cues(audio: &mut Audio, r: &Race, prior: &Race, voices: &[Voice; 2], last: &[Voice; 2]) {
    if r.course == 0 && r.stage == Phase::Run {
        let w = r.track();
        let distance = (0..r.humans())
            .map(|i| w.delta(r.players[i].d, 0.).abs())
            .fold(f32::INFINITY, f32::min);
        let near = 1. - crate::track::smooth((distance - 4.) / 28.);
        for (i, e) in r.letters.0.iter().enumerate() {
            if e.knocks > prior.letters.0[i].knocks && near > 0.01 {
                let clip = if e.knocks == 1 { c::THUD } else { c::SOFT_TAP };
                one(
                    audio,
                    clip,
                    e.at.x * 0.105,
                    near * (0.16 + 0.25 * e.energy),
                    0.97 + 0.135 * (i % 3) as f32,
                );
            }
        }
    }
    house::shared(audio, r, prior);
    if r.stage == Phase::Run && prior.stage == Phase::Run {
        house::overtake(audio, r, voices, last);
    }
    if r.stage == Phase::Bench && prior.stage == Phase::Bench {
        workshop::listen(audio, r, prior);
    }
    if !matches!(r.stage, Phase::Bench | Phase::Run | Phase::Grid) {
        return;
    }
    for i in 0..2 {
        let mut b = last[i];
        let v = voices[i];
        if v.toy != b.toy || v.bench != b.bench {
            b = Voice::default();
        }
        let x = position(r, i);
        let toy = r.kit[i].toy;
        if i >= r.humans() && !v.bench {
            continue;
        }
        let car = &CARS[toy];
        let p = r.players[i];
        let prev = prior.players[i];
        let g = if r.cpu || v.bench { 1. } else { 0.822 };
        let rate = 1. + i as f32 * 0.022;
        let send = |a: &mut Audio, c, amount, pitch| one(a, c, x, amount * g, pitch * rate);
        if !v.bench && i < r.humans() && p.finish.is_some() && prev.finish.is_none() {
            if r.course == 0 {
                use crate::art::motors::*;
                let flyby = [
                    BUTTON_STRIPE,
                    PARCEL_STRIPE,
                    COMET_STRIPE,
                    GRAPE_STRIPE,
                    TANGO_STRIPE,
                    FRANK_STRIPE,
                ][toy];
                let speed = (prev.speed / 28.).clamp(0., 1.16);
                let pitch = (0.61 + 0.444 * prev.power.rev).clamp(0.61, 1.116);
                send(audio, flyby, 0.203 + 0.164 * speed, pitch);
            } else {
                send(audio, c::PASS, 0.476, 0.82);
            }
        }
        if !v.active {
            continue;
        }
        if !v.bench && p.lights != prev.lights {
            light_switch(audio, toy, p.lights, x);
        }
        if r.course < 3 && !v.bench {
            if prev.speed < 0.78 && p.speed >= 0.78 && r.elapsed < 2.1 {
                send(
                    audio,
                    crate::art::motors::CLUTCH,
                    0.327,
                    [1.01, 0.89, 1.14, 0.78, 1.18, 1.08][toy],
                );
            }
            if let Some(j) = v.traffic.seat {
                let rival = r.players[j];
                if rival.burn
                    && rival.d >= p.d
                    && prior.players[j].d < prev.d
                    && (p.x - rival.x).abs() < 5.2
                {
                    one(
                        audio,
                        crate::art::motors::RUSH,
                        x + v.traffic.pan,
                        0.388,
                        1.03,
                    );
                }
            }
        }
        if v.bench || r.course < 3 {
            if v.starter > b.starter {
                send(audio, car.start, if v.bench { 0.283 } else { 0.424 }, 1.);
            }
            if v.shifts > b.shifts {
                send(audio, car.shift, 0.298, 0.99 + 0.013 * v.gear as f32);
            }
            if v.blips > b.blips {
                send(audio, car.blip, 0.176, 1.03);
            }
            if v.releases > b.releases {
                send(
                    audio,
                    car.lift,
                    0.19 * crate::track::smooth(v.rpm / 2.1),
                    0.76 + 0.113 * v.rpm,
                );
            }
            if v.catches > b.catches {
                if v.speed < 5. {
                    send(audio, f::SLIP, 0.182, 0.91);
                } else {
                    send(audio, car.bite, 0.122, 0.687 + 0.006 * v.speed);
                }
            }
        }
        if !v.bench && r.course >= 3 && v.starter > b.starter {
            send(
                audio,
                if r.course == 3 { c::CRANK } else { c::GURGLE },
                0.34,
                rate,
            );
        }
        if r.stage != Phase::Run {
            continue;
        }
        house::events(audio, r, prior, i, g);
        // Once the first impact has spoken, continuous rubbing belongs
        // to the tyre and body loops. The other car still gets its own hit.
        let knock = |a: &mut Audio, clip, level: f32, pitch: f32| {
            a.play(clip)
                .at([x, 0., -2.])
                .radius(15.)
                .pitch(pitch * rate)
                .volume((level * g).min(1.))
                .cooldown_for(i as u64, seconds(0.081))
                .limit(5);
        };
        if p.contact.count > prev.contact.count && p.contact.padded() {
            let press = (p.contact.speed / 24.).min(1.);
            knock(
                audio,
                c::SOFT_TAP,
                0.18 + 0.234 * press,
                0.91 - 0.24 * press,
            );
        }
        if p.contact.strikes > prev.contact.strikes && p.contact.tag <= 3 {
            knock(
                audio,
                car.tap,
                0.16 + 0.15 * p.contact.flare,
                1.24 + 0.19 * p.contact.flare,
            );
        }
        if p.cards > prev.cards {
            send(audio, c::CARD, 0.175, 1.31 + 0.082 * (p.cards % 3) as f32);
        }
        let impact = p.hits > prev.hits;
        let bumped = v.strikes > b.strikes;
        let traded = p.rub.count > prev.rub.count;
        if traded || (impact && p.struck == Impact::Body) || bumped {
            let force = if traded {
                p.rub.intensity
            } else if impact {
                (prev.speed - p.speed).max(0.) * 0.065 + p.stun
            } else {
                0.157 + 0.15 * v.force
            };
            let sound = if force > 0.56 {
                car.crash
            } else if force > 0.25 {
                car.hit
            } else {
                car.tap
            };
            knock(
                audio,
                sound,
                if traded && !impact {
                    0.146 + 0.17 * force
                } else {
                    0.328 + 0.181 * force.min(1.)
                },
                0.96 + 0.11 * force.min(1.),
            );
            knock(audio, car.loose, 0.168 + 0.13 * force.min(1.), 1.);
        }
        if v.road.splashes > b.road.splashes {
            send(audio, c::SPLASH, 0.267, 1.486);
        }
        if v.road.bumps > b.road.bumps && !impact {
            let kick = v.road.kick;
            let clip = if kick > 0.66 {
                c::COMPRESS
            } else if v.road.bias > 0. {
                c::SECOND
            } else {
                c::SOFT_TAP
            };
            one(
                audio,
                clip,
                x + v.road.bias * 0.41,
                (0.106 + 0.118 * kick) * g,
                1.146 - kick * 0.324,
            );
            if kick > 0.66 {
                knock(audio, car.loose, 0.125, 1.107);
            }
        }
        if p.land > prev.land {
            send(
                audio,
                if r.course == 4 { c::SPLASH } else { car.land },
                0.478,
                1.,
            );
            if r.course < 3 {
                send(audio, car.loose, 0.216, 0.96);
            }
        }
        if p.bursts > prev.bursts {
            let surge = 1. - crate::track::smooth(b.pressure);
            send(audio, car.ignite, 0.213 * surge, 1.);
            send(
                audio,
                crate::art::motors::ROCKET,
                0.396 * surge,
                0.88 + 0.041 * toy as f32,
            );
            if toy == 1 {
                send(audio, f::STRAP, 0.216, 0.91);
            }
        }
        if !p.burn && prev.burn {
            send(audio, car.spit, 0.153 * b.boost, 1.);
        }
    }
}

// The same visitor has the same underlying engine on the line and in a
// pass. Keep these voices out of the two human channels.
fn rival(kit: crate::race::Kit) -> (usize, f32) {
    if kit.guest {
        let i = kit.toy;
        (
            [0, 1, 4, 3, 2, 5, 3, 4, 3, 5, 5, 1, 5, 0][i],
            [
                1.136, 0.915, 1.231, 0.812, 1.062, 0.76, 0.712, 1.322, 1.241, 1.307, 0.984, 0.866,
                0.703, 1.282,
            ][i],
        )
    } else {
        (kit.toy, 1.)
    }
}

fn grid_level(r: &Race) -> f32 {
    if r.course != 0 {
        return 0.;
    }
    match r.stage {
        Phase::Grid => crate::track::smooth((3.14 - r.countdown) / 0.26),
        Phase::Run => 1. - crate::track::smooth((r.elapsed - 0.073) / 1.31),
        _ => 0.,
    }
}

fn layer(r: &Race, v: &Voice, i: usize, index: usize) -> (SoundAsset, f32, f32) {
    let car = &CARS[v.toy];
    let speed = (v.speed / 32.).min(1.303);
    let wheel = 0.612 + 0.662 * speed;
    let gear = [1.01, 0.89, 1.078, 0.782, 1.158, 1.222][v.toy] + i as f32 * 0.022;
    let ride = if v.bench { 0 } else { r.course };
    let ground = if ride == 2 { 0.44 } else { 1. };
    let slip = ground * (1. - 0.61 * v.rough);
    match index {
        0 | 1 if ride == 3 => {
            let t = crate::track::smooth((v.rpm - 1.11) / 1.82);
            let rotor = if index == 0 { c::PROP } else { c::DIVE };
            let amount = if index == 0 { 1. - t } else { t };
            (
                rotor,
                0.369 * amount.sqrt() * v.drive,
                gear * (0.83 + 0.18 * v.rpm) * if index == 0 { 1. } else { 0.854 },
            )
        }
        0 if ride == 4 => (c::BOAT, 0.184 * v.drive, gear * (0.795 + 0.176 * v.rpm)),
        4 => (
            car.roll,
            0.18 * v.roll * ground * (1. - 0.49 * v.rough),
            wheel,
        ),
        5 => (
            car.spin,
            0.247 * v.spin * slip,
            (wheel + 0.042 + 0.12 * v.spin).min(1.32),
        ),
        6 => (
            car.corner,
            0.344 * v.corner * slip,
            0.682 + 0.34 * speed + 0.136 * v.corner,
        ),
        7 => (car.brake, 0.308 * v.braking * slip, wheel + 0.117),
        8 if ride >= 3 => (
            if ride == 3 { f::AIR } else { c::FOAM },
            0.215 * v.scrape,
            0.77 + 0.35 * speed,
        ),
        8 => (car.scrape, 0.322 * v.scrape, 0.74 + 0.452 * speed),
        9 => (car.burn, 0.208 * v.boost, 0.901 + 0.186 * speed),
        10 => (
            f::AERO,
            0.178 * v.wind * (1. - v.flight * 0.49),
            0.72 + 0.421 * speed,
        ),
        11 if ride < 3 && v.boost > 0.01 => {
            (crate::art::motors::PRESSURE, 0.246 * v.boost, gear * 0.944)
        }
        11 => (f::AIR, 0.157 * v.flight, 0.873 + 0.307 * speed),
        12 if !v.bench && ride == 0 && v.traffic.seat.is_some() => {
            let other = r.kit[v.traffic.seat.unwrap_or(0)];
            let (voice, speed) = rival(other);
            (
                CARS[voice].rev[2],
                0.276 * v.traffic.level * (1. - grid_level(r)),
                v.traffic.rate.clamp(0.621, 1.576) * speed,
            )
        }
        12 => (f::DRUM, 0.076 * v.mesh, 0.593 + 0.722 * speed),
        13..=17 if !v.bench => house::layer(r, v, i, index),
        _ => (car.rev[0], 0., 1.),
    }
}
// A layer name plus a driver is the voice. The same clip can be at idle
// on one side and fully wound up on the other, or silent in the air.
pub fn motors(s: Screen<Session>, mut audio: Audio) {
    let r = &s.race;
    let (clip, room) = house::stereo(r);
    if room > 0.0001 {
        audio.layer(SoundLayer::new("room").volume(room), clip);
    }
    let grid = grid_level(r);
    if grid > 0. {
        // The entire pack revs on the same clock that controls the clutch.
        // Fade to the closest pursuer at each ear when the rows break up.
        for j in r.humans()..r.active().min(8) {
            let p = &r.players[j];
            let (n, ratio) = rival(r.kit[j]);
            let x = (p.x * 0.59).clamp(-2.39, 2.39);
            let u = p.power.rev.clamp(0.11, 1.);
            let load = p.power.shaft.throttle.max(p.power.pedal * 0.87);
            let gain = (0.127 + 0.183 * load + 0.167 * u) * grid;
            let source = SoundLayer::new("grid")
                .source(j as u64)
                .at([x, 0., -2.6])
                .radius(15.)
                .pitch((ratio * (0.344 + 2.17 * u)).clamp(0.507, 1.93))
                .muffled(0.117)
                .volume(gain);
            audio.layer(source, CARS[n].rev[1]);
        }
    }
    for (i, v) in s.voices.iter().enumerate() {
        if v.active && r.stage != Phase::Pause {
            driver(&mut audio, r, v, i);
        }
    }
}

fn driver(audio: &mut Audio, r: &Race, v: &Voice, i: usize) {
    let x = position(r, i);
    let at = |name, pan| {
        SoundLayer::new(name)
            .source(i as u64)
            .at([x + pan, 0., if x == 0. { -2. } else { -1.65 }])
            .radius(15.)
    };
    let gain = if x == 0. { 1. } else { 0.79 };
    // Two sets of revs and rattles share the same speakers after the start.
    let duet = if r.course == 0
        && !r.cpu
        && r.stage == Phase::Run
        && r.players[..2].iter().all(|p| p.finish.is_none())
    {
        crate::track::smooth((r.elapsed - 0.51) / 1.55)
    } else {
        0.
    };
    let mut cloth = if !v.bench && r.course == 0 && r.players[i].route > 0 {
        0.128
    } else {
        0.
    };
    if !v.bench {
        cloth += 0.071 * v.road.cloth;
    }
    let land = v.bench || r.course < 3;
    if land {
        let car = &CARS[v.toy];
        let character = [0.983, 1.05, 0.944, 1.048, 0.958, 1.013][v.toy];
        let engine = character
            * v.drive
            * (1. + 0.042 * v.boost)
            * (1. - 0.18 * v.corner.max(v.braking).max(v.scrape).min(1.));
        let drive = at("drive", 0.)
            .muffled(0.118 * v.cabin + cloth)
            .pitch(v.breath(i))
            .volume(gain * (0.759 - duet * 0.109) * engine);
        let bank = std::array::from_fn::<_, 4, _>(|j| (crate::powertrain::ANCHORS[j], car.rev[j]));
        audio.pitched_blend(drive, v.turns(), &bank);
        if v.inlet > 0.0001 {
            let inlet = at("inlet", 0.)
                .pitch((0.507 + 0.131 * v.turns()) * v.breath(i))
                .muffled(0.135 * v.cabin + cloth)
                .volume(gain * v.inlet);
            audio.layer(inlet, car.inlet);
        }
        if v.panel > 0.0001 {
            let sound = at("panel", r.players[i].rub.side * 0.42)
                .muffled(0.39 + 0.125 * v.cabin)
                .pitch(0.69 + 0.233 * v.panel)
                .volume(0.239 * gain * v.panel);
            audio.layer(sound, car.scrape);
        }
    }
    const NAMES: [&str; 18] = [
        "propeller",
        "dive",
        "",
        "",
        "road",
        "wheelspin",
        "corner",
        "brake",
        "scrape",
        "boost",
        "wind",
        "pressure",
        "pursuit",
        "floor",
        "landmark",
        "draft",
        "tow",
        "neighbour",
    ];
    for j in if land { 4..18 } else { 0..18 } {
        let (clip, level, rate) = layer(r, v, i, j);
        if level <= 0.0001 {
            continue;
        }
        let pan = if j == 8 && r.course == 0 && !v.bench && r.players[i].contact.grind > 0. {
            r.players[i].contact.wall_side * 0.934
        } else if j == 12 {
            v.traffic.pan
        } else if j == 14
            && r.course == 0
            && r.train.visible(0)
            && (r.track().wrap(r.players[i].d) - crate::track::RAIL).abs() < 62.
        {
            r.train.along(0, 0.).clamp(-8., 8.) * 0.231
        } else {
            0.
        };
        let cabinet = if j < 4 { 0.118 } else { 0.236 };
        let source = at(NAMES[j], pan)
            .pitch(rate)
            .muffled(cabinet * v.cabin + cloth)
            .volume(
                level
                    * gain
                    * if matches!(j, 4 | 10 | 12) {
                        1. - 0.211 * duet
                    } else {
                        1.
                    },
            );
        audio.layer(source, clip);
    }
}

pub fn score(s: Screen<Session>, mut music: Screen<Music>) {
    use crate::art::music::*;
    if let Some(cue) = s.race.score() {
        let (song, bed, tune) = [
            (MINUTES, minutes::MINUTES_RHYTHM, minutes::MINUTES_TUNE),
            (POCKET, pocket::POCKET_RHYTHM, pocket::POCKET_TUNE),
            (
                BREAKFAST,
                breakfast::BREAKFAST_RHYTHM,
                breakfast::BREAKFAST_TUNE,
            ),
            (SOCKS, socks::SOCKS_RHYTHM, socks::SOCKS_TUNE),
            (WINGS, wings::WINGS_RHYTHM, wings::WINGS_TUNE),
            (BUBBLE, bubble::BUBBLE_RHYTHM, bubble::BUBBLE_TUNE),
        ][cue.index];
        music.track = song;
        music.fade = cue.fade;
        music.layer(bed, cue.rhythm);
        music.layer(tune, cue.tune);
    } else {
        music.track = MusicAsset::SILENCE;
        music.fade = if s.race.stage == Phase::Bench {
            0.142
        } else {
            0.389
        };
    }
}
