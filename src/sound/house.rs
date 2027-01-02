//! The room is common to both players. Hazards, surfaces and pursuit follow each toy.
use super::{one, position};
use crate::{
    art::{contact as f, course::*, roomsound as beds, sounds},
    powertrain::Voice,
    race::{Driver, Impact, Kind, Phase, Race},
    track::{RAIL, SNOOZE as SWITCH, TV, band, smooth},
};
use thrum::prelude::*;

pub(super) fn stereo(r: &Race) -> (SoundAsset, f32) {
    let scene = if matches!(r.stage, Phase::Box | Phase::Bench) {
        0
    } else {
        r.course
    };
    let (a, g) = [
        (beds::BEDROOM, 0.107),
        (beds::BREAKFAST, 0.115),
        (beds::GARDEN, 0.244),
        (beds::LOFT, 0.139),
        (beds::BATH, 0.261),
    ][scene];
    let level = match r.stage {
        Phase::Pause => 0.46,
        Phase::Grid | Phase::Run => 1.,
        _ => 0.74,
    };
    (a, g * level)
}

// One sound per physical event. Close scrapes belong to the side that
// heard the hit, even if both players are looking at the same pencil.
fn pencils(audio: &mut Audio, r: &Race, prior: &Race) {
    for (&e, &was) in r.pencils.0.iter().zip(&prior.pencils.0) {
        let first = e.hits > was.hits;
        let rolling = e.rolls >= 3 && was.rolls < 3;
        if !(first || rolling) {
            continue;
        }
        let mut hear = 0.;
        let mut ear = 0.;
        let mut amount = 0.;
        for i in 0..r.humans() {
            let p = &r.players[i];
            let f = p.frame(r.track());
            let dx = e.centre.x - f.at.x;
            let dz = e.centre.y - f.at.z;
            let near = 1. - smooth((dx.hypot(dz) - 3.) / 24.);
            if near <= 0. {
                continue;
            }
            let pan = (dx * f.right.x + dz * f.right.z).clamp(-8., 8.) * 0.093;
            let weight = near * if i == e.hit_by { 1.5 } else { 1. };
            ear += weight * (position(r, i) + pan);
            amount += weight;
            hear = f32::max(hear, near);
        }
        if amount <= 0. {
            continue;
        }
        let (clip, level, rate) = if first {
            (
                if e.eraser {
                    WOODEND
                } else if e.energy > 0.66 {
                    WOODEDGE
                } else {
                    WOODTAP
                },
                0.238 + 0.38 * e.energy,
                0.84 + 0.186 * e.energy,
            )
        } else {
            (WOODROLL, 0.131 + 0.26 * e.energy, 0.766 + 0.38 * e.energy)
        };
        one(audio, clip, ear / amount, hear * level, rate);
    }
}

pub(super) fn shared(audio: &mut Audio, r: &Race, prior: &Race) {
    let entered = r.stage != prior.stage;
    let ui = |audio: &mut Audio, clip, g, p| {
        audio.play(clip).volume(g).pitch(p);
    };
    if r.course == 0 && r.stage == Phase::Run && !entered && !r.flagged() {
        pencils(audio, r, prior);
    }
    if r.flagged() {
        if prior.flag_time == 0. {
            ui(audio, ROAR, 0.538, 1.);
        }
        let shutter = crate::race::flag::FREEZE - 0.041;
        if r.flag_time >= shutter && prior.flag_time < shutter {
            ui(audio, PRINT, 0.578, 1.);
        }
        return;
    }
    if entered {
        match r.stage {
            Phase::Pause => ui(audio, PACK, 0.284, 0.871),
            Phase::Results if r.course == 0 && r.flag_time > 0. => {}
            Phase::Results => {
                ui(audio, APPLAUSE, 0.478, 1.);
                ui(audio, PUFF, 0.392, 1.08);
                if r.cup_final() {
                    ui(audio, RATTLE, 0.322, 0.928);
                }
            }
            Phase::Box | Phase::Bench => ui(audio, PACK, 0.246, 1.009),
            Phase::Map => ui(audio, SET, 0.278, 1.19),
            Phase::Run | Phase::Grid if prior.stage == Phase::Pause => ui(audio, AWAY, 0.26, 0.87),
            _ => {}
        }
    }
    if !entered {
        if r.radio.open != prior.radio.open
            || r.radio.row != prior.radio.row
            || r.radio.record != prior.radio.record
            || r.radio.level != prior.radio.level
            || r.pace != prior.pace
            || r.map != prior.map
            || r.extras != prior.extras
            || r.pause_choice != prior.pause_choice
            || r.result_choice != prior.result_choice
        {
            ui(audio, AWAY, 0.214, 1.08);
        }
        if r.stage == Phase::Box {
            for i in 0..2 {
                let k = r.kit[i];
                let b = prior.kit[i];
                let x = position(r, i);
                if k.ready != b.ready {
                    one(
                        audio,
                        if k.ready { SET } else { PACK },
                        x,
                        0.363,
                        1.026 + i as f32 * 0.187,
                    );
                } else if k.toy != b.toy {
                    one(audio, AWAY, x, 0.283, 1. + k.toy as f32 * 0.064);
                }
            }
        }
    }
    if r.stage == Phase::Grid && r.countdown.ceil() != prior.countdown.ceil() && r.countdown <= 3. {
        ui(audio, sounds::COUNT, 0.394, 1.);
    }
    if r.stage == Phase::Run && prior.stage == Phase::Grid {
        if r.course == 0 {
            ui(audio, sounds::GREEN, 0.63, 1.);
        } else {
            ui(audio, sounds::COUNT, 0.508, 1.61);
        }
    }
    if r.stage != Phase::Run || prior.stage != Phase::Run {
        return;
    }
    if r.paw_lap > prior.paw_lap {
        one(
            audio,
            if r.returning { CHIRRUP } else { MEW },
            0.76,
            0.49,
            1.,
        );
    }
    if r.paw_clock >= 0.526 && prior.paw_clock < 0.526 {
        one(audio, SWISH, 0.91, 0.301, 1.488);
    }
    if r.bridge_lap > prior.bridge_lap {
        ui(audio, FALL, 0.421, 1.22);
    }
    let w = r.track();
    if r.course == 3
        && (0..r.humans())
            .any(|i| w.wrap(prior.players[i].d) < 26. && w.wrap(r.players[i].d) >= 26.)
    {
        ui(audio, TRAINBELL, 0.099, 0.89);
    }
    if (0..r.humans()).any(|i| r.players[i].last_lap > prior.players[i].last_lap)
        && !prior.players[..r.humans()].iter().any(|b| b.last_lap > 0.)
    {
        ui(audio, BELL, 0.37, 1.);
    }
    if r.course == 0 {
        // Mechanical landmarks belong to one room. Even a dead heat trips
        // each warning once. Lap crossings are tested in absolute distance.
        let leading = |frame: &Race| {
            frame.players[..frame.active()]
                .iter()
                .map(|p| p.d)
                .fold(0., f32::max)
        };
        if r.ringing()
            && leading(prior) < w.length + SWITCH[0] - 61.
            && leading(r) >= w.length + SWITCH[0] - 61.
        {
            one(audio, CLOCK, -1.32, 0.208, 1.);
        }
        if r.morning.asleep() && !prior.morning.asleep() {
            one(audio, SNOOZE, -1.14, 0.358, 1.);
        }
        if r.train.lap > prior.train.lap {
            one(
                audio,
                WHISTLE,
                -1.39 * r.train.sign(),
                0.412,
                1.03 - r.train.lap as f32 * 0.071,
            );
        }
        if (0..2).any(|lap| {
            let at = w.merge + 1. + w.length * lap as f32;
            prior.players[..prior.humans()].iter().all(|p| p.d < at)
                && r.players[..r.humans()].iter().any(|p| p.d >= at)
        }) {
            one(audio, TELEVISION, 0.93, 0.238, 1.);
        }
    }
}

pub(super) fn overtake(audio: &mut Audio, r: &Race, voices: &[Voice; 2], last: &[Voice; 2]) {
    // When both players cross the same toy together, keep the faster pass.
    let mut hot = 0.;
    let mut cue = None;
    for i in 0..r.humans() {
        let v = voices[i].traffic;
        if v.passes > last[i].traffic.passes && v.speed > hot {
            cue = Some((v, i));
            hot = v.speed;
        }
    }
    if let Some((v, i)) = cue {
        let kit = r.kit[v.other];
        let x = position(r, i) + v.side * 0.408;
        if kit.guest {
            let clip = [
                PASS_SKIPPER,
                PASS_SCOOPS,
                PASS_ORBIT,
                PASS_CHOMP,
                PASS_CABBIE,
                PASS_WHISTLE,
                PASS_ALARM,
                PASS_STATIC,
                PASS_MATCHSTICK,
                PASS_KICKFLIP,
                PASS_DODGEM,
                PASS_SUNSET,
                PASS_SOAPBOX,
                PASS_RALLY,
            ][kit.toy];
            one(
                audio,
                clip,
                x,
                0.152 + 0.074 * smooth(hot / 18.),
                0.981 + 0.005 * hot,
            );
        } else {
            one(audio, GAP, x, 0.226, 0.91 + hot * 0.019);
        }
    }
}

pub(super) fn board(r: &Race, p: Driver) -> bool {
    p.shortcut
        || match r.course {
            0 | 2 => p.route < 0,
            1 => p.route > 0,
            _ => false,
        }
}

pub(super) fn events(audio: &mut Audio, r: &Race, prior: &Race, i: usize, level: f32) {
    let p = r.players[i];
    let b = prior.players[i];
    let kit = r.kit[i];
    let tune = [1.11, 0.978, 1.14, 0.873, 1.04, 1.23][kit.toy];
    let x = position(r, i);
    let mut play = |sample, gain, rate| one(audio, sample, x, gain * level, rate);
    if p.hits > b.hits {
        match p.struck {
            Impact::Rail => play(THUD, 0.419, 1.31),
            Impact::Paw => play(SWAT, 0.496, 1.),
            Impact::Prop(kind) => match kind {
                Kind::Apple => play(APPLE_HIT, 0.582, tune),
                Kind::Ball => play(BOUNCE, 0.567, 0.836 * tune),
                Kind::Duck => play(if r.returning { QUACK } else { DUCK }, 0.478, tune),
                Kind::Sprinkler => play(JET, 0.547, 1.212),
                Kind::Ring => {}
            },
            Impact::Body => {}
        }
    }
    if r.course == 0 {
        if p.trip.rewinds > b.trip.rewinds {
            play(REWIND, 0.369, 1. + 0.039 * i as f32);
        }
        if p.trip.jumps > b.trip.jumps {
            play(STEAM, 0.344, tune);
        }
        if p.launches > b.launches && (r.track().wrap(p.d) - TV).abs() < 4. {
            play(ARCADE, 0.239, 1.);
        }
    }
    if p.launches > b.launches {
        play(if r.course == 4 { SPRAY } else { FLEX }, 0.264, tune * 1.07);
        play(sounds::ZIP, 0.217, tune * 0.946);
    }
    if p.charged() && !b.charged() && prior.stage == Phase::Run {
        play(CHARGE, 0.226, 1.21);
    }
    if p.gold && !b.gold {
        play(HOOP, 0.433, tune);
    } else if p.shortcut && !b.shortcut {
        play(CHIRP, 0.298, tune);
    }
    if p.pad_flash > b.pad_flash {
        play(CHIRP, 0.231, 1.37);
    }
    if p.grounded() && p.speed > 4. && p.d > 0. {
        if board(r, p) && !board(prior, b) {
            play(BOARD, 0.231, 0.967 * tune);
        }
        if r.course == 1 && !board(r, p) && (p.d / 16.).floor() > (b.d / 16.).floor() {
            play(SEAM, 0.094, tune * 0.786);
        }
        if r.course == 4 && p.skid > b.skid && b.skid <= 0. {
            play(GURGLE, 0.224, tune);
        }
    }
    if r.course == 3 && p.contacted != b.contacted && !p.gold && p.contacted != 0 {
        play(SWISH, 0.209, 1.432);
    }
}

pub(super) fn layer(r: &Race, v: &Voice, i: usize, index: usize) -> (SoundAsset, f32, f32) {
    let p = r.players[i];
    let w = r.track();
    let at = w.wrap(p.d);
    let sp = (v.speed / 32.).min(1.32);
    let rate = (0.671 + 0.706 * sp) * (1. + i as f32 * 0.021);
    let road = v.road;
    let near = 1. - smooth((w.paw - at).abs() / 38.);
    let wet = (1. - v.flight) * sp;
    match index {
        13 if road.card > 0.066 => (CARD, 0.236 * v.roll * road.card, rate),
        13 if road.wood > 0.066 => (RULER, 0.189 * v.roll * road.wood, rate),
        13 if road.spill > 0.061 => (FOAM, 0.211 * v.roll * road.spill, rate),
        13 => match r.course {
            0 => (RUG, 0.258 * v.roll * road.cloth, rate),
            1 => (TILE, 0.143 * v.roll, rate),
            2 => (GRASS, 0.215 * v.roll, rate),
            3 => (TRAIN, 0.086 * band(at, 8., 142., 25.), 0.94 + sp * 0.077),
            _ => (FOAM, 0.312 * wet, rate),
        },
        14 => match r.course {
            0 if r.train.visible(0) && (RAIL - at).abs() < 62. => {
                let peak = 1. - smooth((RAIL - at).abs() / 60.);
                (CLICKETY, 0.261 * peak, 0.984 + r.train.lap as f32 * 0.041)
            }
            0 => (PURR, near * if p.route > 0 { 0.144 } else { 0.042 }, 1.),
            1 => (
                APPLE,
                near * if p.route < 0 { 0.159 } else { 0.042 },
                0.904 + 0.161 * (r.elapsed * 1.72).cos().abs(),
            ),
            2 => (
                SPRINKLER,
                near * if p.route > 0 { 0.189 } else { 0.066 },
                0.941 + 0.11 * (r.elapsed * 3.85).cos(),
            ),
            3 => (
                f::AIR,
                0.083 * p.bank.abs() * sp,
                1.19 - 0.069 * p.elevation,
            ),
            _ => (PADDLE, (0.054 + 0.031 * p.dx.abs().min(7.)) * wet, rate),
        },
        15 => (SLIPSTREAM, 0.148 * p.draft * sp, rate),
        16 => (TOW, 0.104 * p.tow * sp, 0.798 + 0.41 * sp),
        17 if r.course == 0 => {
            let at_tape = 1. - smooth((w.delta(p.d, 0.).abs() - 9.) / 46.);
            let last = p.d > r.distance() - 66.;
            let swell = if last {
                0.219
            } else if p.d > 80. {
                0.086
            } else {
                0.031
            };
            (TERRACE, swell * at_tape, 0.96 + 0.051 * i as f32)
        }
        17 if r.course == 2 => (LEAVES, 0.227 * road.mud * v.roll, rate),
        _ => (LEAVES, 0., 1.),
    }
}
