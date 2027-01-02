//! Time behind means the age of the leading car's pass through this
//! piece of road. Dividing by the chaser's speed jumps all over the
//! place in corners and makes a trip into the rug read as infinite.
use crate::race::{Phase, Race, STEP};

const STRIDE: f32 = 3.;

#[derive(Default)]
struct Line {
    passes: Vec<f32>,
    last: Option<f32>,
}

impl Line {
    fn push(&mut self, distance: f32, now: f32, finish: f32) {
        let start = self.last.replace(distance).unwrap_or(distance);
        loop {
            let at = self.passes.len() as f32 * STRIDE;
            if at > distance || at > finish {
                break;
            }
            let over = ((distance - at) / (distance - start).max(0.0001)).clamp(0., 1.);
            self.passes.push(now - STEP * over);
        }
    }

    fn clock(&self, distance: f32) -> Option<f32> {
        if distance < 0. {
            return None;
        }
        let u = distance / STRIDE;
        let i = u.floor() as usize;
        let a = *self.passes.get(i)?;
        let b = *self.passes.get(i + 1)?;
        Some(a + (u - i as f32) * (b - a))
    }
}

#[derive(Default)]
pub struct Split {
    lines: [Line; 2],
}

impl Split {
    pub fn tick(&mut self, r: &Race) {
        if r.stage == Phase::Grid {
            for (i, line) in self.lines.iter_mut().enumerate() {
                line.passes.clear();
                line.last = Some(r.players[i].d);
            }
        }
        if r.stage == Phase::Run && r.course == 0 && r.humans() == 2 && !r.flagged() {
            for (i, line) in self.lines.iter_mut().enumerate() {
                line.push(r.players[i].d, r.elapsed, r.distance());
            }
        }
    }

    pub fn seconds(&self, r: &Race) -> Option<f32> {
        if r.stage != Phase::Run || r.course != 0 || r.humans() != 2 {
            return None;
        }
        let leader = usize::from(r.players[1].d > r.players[0].d);
        let then = self.lines[leader].clock(r.players[1 - leader].d)?;
        Some((r.elapsed - then).max(0.))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn splits_compare_the_same_ground_even_if_a_player_stops() {
        let mut r = Race {
            stage: Phase::Grid,
            ..Race::two_players()
        };
        let mut split = Split::default();
        split.tick(&r);
        r.stage = Phase::Run;
        for i in 0..=1200 {
            r.elapsed = i as f32 * STEP;
            r.players[0].d = r.elapsed * 26. - 3.;
            r.players[1].d = 61.27f32.min(r.elapsed * 20. - 3.);
            split.tick(&r);
        }
        assert!((split.seconds(&r).unwrap() - (10. - 64.27 / 26.)).abs() < 0.0001);
        r.stage = Phase::Pause;
        split.tick(&r);
        r.stage = Phase::Run;
        assert!(split.seconds(&r).unwrap() > 7.);
        r.stage = Phase::Grid;
        split.tick(&r);
        r.stage = Phase::Run;
        assert_eq!(split.seconds(&r), None);
    }
}
