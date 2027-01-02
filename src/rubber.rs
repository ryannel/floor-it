//! Lasting scuffs on the bedroom floor. Keep the four corners that
//! touched the road. No reprojection onto a different deck on lap two.
use super::Strip;
use crate::race::road::Surface;
use glam::Vec3;
use std::collections::HashMap;

const TILE: f32 = 8.;
const CAPACITY: usize = 768;
pub const RANGE: f32 = 38.;

#[derive(Clone, Copy, Debug)]
pub struct Skid {
    pub start: Vec3,
    pub end: Vec3,
    pub start_width: Vec3,
    pub end_width: Vec3,
    pub time: f32,
    pub density: f32,
    pub pile: bool,
    human: bool,
}

impl Skid {
    fn importance(self) -> f32 {
        self.density + if self.human { 1. } else { 0. }
    }
}

#[derive(Default)]
pub struct Rubber {
    squares: HashMap<(i32, i32), Vec<Skid>>,
}

fn square(at: Vec3) -> (i32, i32) {
    ((at.x / TILE).floor() as i32, (at.z / TILE).floor() as i32)
}

impl Rubber {
    pub fn clear(&mut self) {
        self.squares.clear();
    }

    pub fn lay(&mut self, s: Strip, human: bool) {
        let pile = matches!(s.tint, Surface::Cloth) || s.tint.pile();
        let stain = Skid {
            start: s.a.at,
            end: s.b.at,
            start_width: s.a.across * s.half,
            end_width: s.b.across * s.half,
            time: s.step,
            density: s.force * if pile { 0.39 } else { 0.59 },
            pile,
            human,
        };
        let cell = self.squares.entry(square(s.b.at)).or_default();
        // Repeated doughnuts can fill one small patch indefinitely.
        // Saturate it locally. A guest cannot displace a human driver's
        // line and a busy corner never erases a mark elsewhere.
        if cell.len() < CAPACITY {
            cell.push(stain);
        } else if let Some(weak) = cell
            .iter_mut()
            .min_by(|a, b| a.importance().total_cmp(&b.importance()))
            && weak.importance() < stain.importance()
        {
            *weak = stain;
        }
    }

    /// Nearest tiles first. Each view visits its own neighbourhood. The
    /// order is independent of both the hash seed and the other view.
    pub fn near(&self, eye: Vec3, time: f32, mut visit: impl FnMut(&Skid) -> bool) {
        if self.squares.is_empty() {
            return;
        }
        let (cx, cz) = square(eye);
        let edge = (RANGE / TILE).ceil() as i32;
        for r in 0..=edge {
            for z in -r..=r {
                for x in -r..=r {
                    if x.abs().max(z.abs()) != r {
                        continue;
                    }
                    if let Some(cell) = self.squares.get(&(cx + x, cz + z)) {
                        for s in cell {
                            // A photo finish can show a moment before
                            // the second car crossed the line.
                            if s.time <= time
                                && s.end.distance_squared(eye) < RANGE * RANGE
                                && !visit(s)
                            {
                                return;
                            }
                        }
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        marks::{Marks, Print},
        race::{Phase, Race, STEP},
    };

    fn count(book: &Rubber, eye: Vec3, t: f32) -> usize {
        let mut n = 0;
        book.near(eye, t, |_| {
            n += 1;
            true
        });
        n
    }

    #[test]
    fn both_views_find_the_skid_a_lap_later_until_the_next_grid() {
        let mut r = Race {
            extras: false,
            ..Race::two_players()
        };
        r.start(true);
        r.stage = Phase::Run;
        let mut marks = Marks::default();
        for n in 0..45 {
            let w = r.track();
            let p = &mut r.players[0];
            p.d = 42. + 0.18 * n as f32;
            p.speed = 21.;
            p.repose(w, r.kit[0]);
            for wheel in &mut p.tyres.wheel {
                wheel.slide = 0.9;
            }
            r.elapsed += STEP;
            marks.tick(&r);
        }
        let s = *marks.trail.iter().find(|q| q.lasting).unwrap();
        let at = s.b.at;
        let n = count(&marks.rubber, at, r.elapsed);
        assert!(n > 12);
        assert_eq!(count(&marks.rubber, at, 0.), 0);
        r.elapsed += 52.;
        for p in &mut r.players {
            p.springs.contacts = 0;
        }
        marks.tick(&r);
        assert!(marks.trail.is_empty());
        for eye in [at - Vec3::Z * 8., at + Vec3::X * 5.] {
            assert_eq!(count(&marks.rubber, eye, r.elapsed), n);
        }
        assert_eq!(count(&marks.rubber, at + Vec3::X * 64., r.elapsed), 0);
        r.stage = Phase::Pause;
        marks.tick(&r);
        assert_eq!(count(&marks.rubber, at, r.elapsed), n);
        r.stage = Phase::Grid;
        marks.tick(&r);
        assert_eq!(count(&marks.rubber, at, r.elapsed), 0);
    }

    #[test]
    fn a_guest_spinning_on_the_spot_cannot_bury_the_players_line() {
        let mut book = Rubber::default();
        let mut s = Strip {
            a: Print::default(),
            b: Print {
                at: Vec3::Z * 0.7,
                ..Print::default()
            },
            half: 0.12,
            tint: Surface::Oak,
            heat: 0.5,
            force: 0.22,
            step: 0.6,
            fling: 0.,
            seed: 1,
            truck: false,
            side: 1.,
            lasting: true,
        };
        book.lay(s, true);
        s.step = 40.;
        s.force = 1.;
        for _ in 0..CAPACITY + 13 {
            book.lay(s, false);
        }
        assert_eq!(count(&book, Vec3::ZERO, 3.), 1);
        assert_eq!(count(&book, Vec3::ZERO, 96.), CAPACITY);
    }
}
