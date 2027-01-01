//! Test tapes send controller readings through Race::tick. No callbacks
//! here are linked into the game or used for the two local players.
use crate::race::{Input, Phase, Race, drivers};

pub fn lane(r: &Race, seat: usize, target: f32) -> f32 {
    let p = &r.players[seat];
    let w = r.track();
    if w.id < 3 {
        drivers::aim_stick(p, r.kit[seat], w, target, 1.)
    } else {
        ((target - p.x - 0.09 * p.dx) * 0.27 + w.bend(p.d) * 0.0043 * p.speed * p.speed)
            .clamp(-1., 1.)
    }
}

pub fn pedals(r: &Race, seat: usize) -> Input {
    let p = r.players[seat];
    if r.stage != Phase::Run || p.finish.is_some() {
        return Input::default();
    }
    let sign = if seat == 0 { -1. } else { 1. };
    let w = r.track();
    let s = w.wrap(p.d);
    let goal = if (w.fork - 24.0..w.merge).contains(&s) {
        3.62
    } else {
        1.87
    };
    Input {
        gas: 1.,
        x: lane(r, seat, goal * sign),
        ..Default::default()
    }
}
