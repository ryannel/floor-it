//! The finish belongs to the people still racing. Once both are clear,
//! spend a short real-time beat showing the flag and let the toys come
//! home using their ordinary controls, tyres and times.
use super::{Driver, Input, Phase, Race, STEP};
use std::collections::VecDeque;

pub const DURATION: f32 = 2.14;
pub const FREEZE: f32 = 1.38;
const BEFORE: usize = 64;

pub fn ms(seconds: f32) -> u32 {
    (seconds * 1000.).round() as u32
}

impl Race {
    pub fn margin(&self) -> Option<f32> {
        if self.humans() != 2 {
            return None;
        }
        let a = ms(self.players[0].finish?);
        let b = ms(self.players[1].finish?);
        Some(a.abs_diff(b) as f32 * 0.001)
    }
    pub fn flagged(&self) -> bool {
        self.stage == Phase::Run && self.flag_time > 0.
    }
    pub fn spectating(&self, i: usize) -> bool {
        self.course == 0
            && self.stage == Phase::Run
            && self.humans() == 2
            && self.players[i]
                .finish
                .is_some_and(|t| self.elapsed - t > 0.71)
            && self.players[1 - i].finish.is_none()
    }
    pub(super) fn flag_crossing(&mut self, old: &[Driver]) {
        if self.course != 0 || self.cup || self.flag_time > 0. {
            return;
        }
        let h = self.humans();
        if self.players[..h].iter().all(|p| p.finish.is_some())
            && old[..h].iter().any(|p| p.finish.is_none())
        {
            self.flag_time = STEP;
        }
    }
    pub(super) fn play_through(&mut self, input: [Input; 2], edges: [Input; 2]) {
        if !self.flagged() {
            self.drive(input, edges);
            return;
        }
        // Never change time while another person has their foot down.
        // On the other side of the line, play out the remaining racers
        // while the camera shows the tape. Do not invent finish times.
        self.flag_time += STEP;
        let skip = self.flag_time > 0.48 && edges[..self.humans()].iter().any(|a| a.a || a.pause);
        if skip {
            self.flag_time = DURATION;
        }
        let next = if skip {
            12
        } else if self.flag_time > 0.16 {
            4
        } else {
            1
        };
        for _ in 0..next {
            self.drive([Input::default(); 2], [Input::default(); 2]);
            if self.stage != Phase::Run
                || self.players[..self.active()]
                    .iter()
                    .all(|p| p.finish.is_some())
                || self.elapsed - self.first_finish > 8.5
            {
                break;
            }
        }
    }
}

/// A short strip of the actual 120 Hz race. No extra racer, interpolation,
/// position prediction, or changes to the driving state are needed for a
/// close-up. Memory is independent of lap count and release frame rate.
#[derive(Default)]
pub struct Film {
    frames: VecDeque<Box<Race>>,
    ready: bool,
}
impl Film {
    pub fn record(&mut self, r: &Race) {
        if matches!(r.stage, Phase::Grid | Phase::Box | Phase::Map) {
            self.frames.clear();
            self.ready = false;
            return;
        }
        if self.ready
            || r.cup
            || (r.course != 0 && r.humans() != 2)
            || !matches!(r.stage, Phase::Run | Phase::Results)
        {
            return;
        }
        let line = r.distance();
        if !r.players[..r.humans()]
            .iter()
            .any(|p| p.d > line - 41. || p.finish.is_some())
        {
            return;
        }
        let limit = if r.course == 0 { BEFORE + 1 } else { 1 };
        if self.frames.len() == limit {
            let mut next = self.frames.pop_front().unwrap();
            *next = *r;
            self.frames.push_back(next);
        } else {
            self.frames.push_back(Box::new(*r));
        }
        self.frames.back_mut().unwrap().stage = Phase::Results;
        if r.players[..r.humans()].iter().any(|p| p.finish.is_some()) {
            self.ready = true;
        }
    }
    pub fn angle<'a>(&'a self, live: &'a Race) -> Option<(&'a Race, f32)> {
        if live.flagged() && self.ready {
            Some((self.frames.back()?, live.flag_time))
        } else {
            None
        }
    }
    pub fn showing<'a>(&'a self, live: &'a Race) -> &'a Race {
        if !self.ready || !(live.flagged() || live.shared_finish()) {
            return live;
        }
        let last = self.frames.len() - 1;
        if !live.flagged() {
            return &self.frames[last];
        }
        // Settle into a still as the winner's axle trips the clock.
        let at = (live.flag_time / FREEZE).min(1.);
        let time = at * (1.16 - 0.16 * at);
        &self.frames[(last as f32 * time).round() as usize]
    }
}
