//! A contact persists in world coordinates after the car has left it. One
//! fixed-step record feeds both viewpoints, including a split screen replay.
use crate::{
    race::{Driver, Kit, Phase, Race, STEP, road::Surface},
    track::{Track, smooth},
};
use glam::{Quat as Q, Vec3 as V, vec3};
use std::collections::VecDeque;

#[derive(Clone, Copy, Debug, Default)]
pub struct Print {
    pub at: V,
    pub across: V,
    pub up: V,
    pub gap: f32,
}
pub fn print(p: &Driver, k: Kit, w: &Track, i: usize) -> Print {
    let patch = p.ground[i];
    let (at, q) = p.chassis(w, 0.);
    let s = k.spec();
    let (x, z) = s.location(i);
    let r = s.radius(i);
    let y = p.springs.wheel(s, i) - r;
    let flat = at + q * vec3(x, patch.height, z);
    let gap = (y - patch.height).max(0.);
    let up = patch.normal;
    let tire = q
        * Q::from_rotation_z(p.springs.tilt[i / 2])
        * Q::from_rotation_y(s.steering_angle(i, p.springs.rack));
    let across = (tire * (-V::Z)).cross(up).normalize_or(q * V::X);
    let projected = flat - up * up.dot(flat - patch.point);
    // A flat cylinder can transfer to either shoulder on a one degree
    // change of slope. Hold the print around the centre of its contact area.
    Print {
        at: projected.lerp(patch.point, 0.18) + up * 0.012,
        across,
        up,
        gap,
    }
}

#[derive(Clone, Copy, Debug, Default)]
struct Tyre {
    last: Option<(Print, Surface)>,
    time: f32,
    wet: f32,
    muck: f32,
}

#[derive(Clone, Copy, Debug)]
pub struct Strip {
    pub a: Print,
    pub b: Print,
    pub half: f32,
    pub tint: Surface,
    pub heat: f32,
    pub force: f32,
    pub step: f32,
    pub fling: f32,
    pub seed: i32,
    pub truck: bool,
    pub side: f32,
    pub lasting: bool,
}
#[path = "rubber.rs"]
pub mod rubber;
#[path = "sparks.rs"]
mod sparks;
#[derive(Default)]
pub struct Marks {
    pub spray: sparks::Spray,
    pub rubber: rubber::Rubber,
    wheels: [[Tyre; 4]; crate::race::SLOTS],
    pub trail: VecDeque<Strip>,
    previous: f32,
    serial: i32,
}
const MAX_STRIPS: usize = 1600;
impl Marks {
    pub fn tick(&mut self, r: &Race) {
        use Surface::*;
        if r.stage == Phase::Pause || r.flagged() {
            return;
        }
        if r.course >= 3 || r.stage != Phase::Run || r.elapsed < self.previous {
            if r.stage == Phase::Results {
                return;
            }
            self.trail.clear();
            self.rubber.clear();
            self.spray = Default::default();
            self.previous = 0.;
            self.serial = 0;
            self.wheels = Default::default();
            return;
        }
        let now = r.elapsed;
        self.previous = now;
        self.spray.step();
        while self.trail.front().is_some_and(|s| now - s.step > 4.5) {
            self.trail.pop_front();
        }
        for seat in 0..r.active() {
            let p = &r.players[seat];
            let k = r.kit[seat];
            self.spray.contact(r.track(), k, p, seat);
            let s = k.spec();
            for j in 0..4 {
                let wheel = &mut self.wheels[seat][j];
                wheel.wet = (wheel.wet - STEP * 1.16).max(0.);
                wheel.muck = (wheel.muck - STEP * 0.9).max(0.);
                let actual = p.ground[j].material;
                let tyre = p.tyres.wheel[j];
                if !p.grounded()
                    || p.springs.contacts & (1 << j) == 0
                    || actual == Air
                    || p.finish.is_some()
                {
                    wheel.last = None;
                    continue;
                }
                if actual == Milk {
                    wheel.wet = 1.;
                }
                if actual == Soil {
                    wheel.muck = 1.;
                }
                let slip = (tyre.slip().abs() - 0.033).max(0.);
                let lat = tyre.used * smooth((tyre.side.abs() - 1.72) / 4.21);
                let breakaway = if j >= 2 {
                    p.drift.loose * smooth((tyre.side.abs() - 1.36) / 5.7)
                } else {
                    0.
                };
                let heat = (tyre.slide.max(lat).max(breakaway).max(smooth(slip / 0.262))
                    * smooth((p.speed + tyre.tread * 0.16) / 5.5))
                .clamp(0., 1.);
                let load = smooth((p.springs.load[j] + 0.12) / 1.62);
                let impact = if p.land > 0.17 { 0.72 * load } else { 0. };
                let (tint, force) = if wheel.wet > 0.0 {
                    (Milk, wheel.wet)
                } else if wheel.muck > 0. {
                    (Soil, wheel.muck)
                } else {
                    (
                        actual,
                        match actual {
                            Turf => 0.28 + 0.17 * load,
                            Cloth => 0.09 + 0.08 * load,
                            Shag | Quilt | Fleece => 0.18 + 0.16 * load,
                            _ => 0.,
                        },
                    )
                };
                let force = force.max(heat).max(impact);
                if force < 0.064 || p.speed + tyre.tread < 0.44 {
                    wheel.last = None;
                    continue;
                }
                let b = print(p, k, r.track(), j);
                // Match both ends of a stroke. Brushed cotton is a change
                // in the lay of the runner, while milk and mud travel with us.
                let Some((a, _)) = wheel.last.filter(|(_, dye)| *dye == tint) else {
                    wheel.last = Some((b, tint));
                    wheel.time = now;
                    continue;
                };
                let delta = b.at - a.at;
                let length = delta.length();
                if length < 0.215 || now - wheel.time < 0.016 {
                    continue;
                }
                wheel.last = Some((b, tint));
                wheel.time = now;
                // Never stretch a mark across a reset, a launch or a step edge.
                if length > 1.24 || delta.dot(a.up).abs() > 0.21 || a.up.dot(b.up) < 0.80 {
                    continue;
                }
                let seed = self.serial;
                self.serial = (self.serial + 17) % 1_000_000;
                if self.trail.len() >= MAX_STRIPS {
                    self.trail.pop_front();
                }
                let pull = (0.62 * heat + impact + 0.16 * load).max(match actual {
                    Milk => 1.,
                    Soil => 0.76,
                    Turf => 0.38,
                    Cloth => 0.16,
                    Shag | Quilt | Fleece => 0.61,
                    _ => 0.,
                });
                // Record rubber throughout a race. Flat yarn springs
                // back after a rolling tyre, but a skid scuffs the pile.
                let lasting = r.course == 0
                    && match tint {
                        Oak | Card | Tape | Ruler | Cut => true,
                        Cloth | Shag | Quilt | Fleece => heat >= 0.095 || impact > 0.25,
                        _ => false,
                    };
                let strip = Strip {
                    lasting,
                    a,
                    b,
                    half: s.h * (0.72 + 0.17 * load),
                    tint,
                    force,
                    heat,
                    step: now,
                    fling: pull * smooth(p.speed / 11.),
                    seed,
                    truck: k.setup().chunky(),
                    side: if j % 2 == 0 { -1. } else { 1. },
                };
                if lasting {
                    self.rubber.lay(strip, seat < r.humans());
                }
                self.trail.push_back(strip);
            }
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        race::{Input, Kit},
        track::TRACKS,
    };

    #[test]
    fn a_tyre_combs_the_runner_without_painting_the_boards() {
        let mut r = Race {
            extras: false,
            ..Race::default()
        };
        r.start(true);
        r.stage = Phase::Run;
        let mut marks = Marks::default();
        for n in 0..40 {
            let p = &mut r.players[0];
            p.d = 43. + n as f32 * 0.18;
            p.speed = 21.;
            p.repose(&TRACKS[0], r.kit[0]);
            for contact in &mut p.ground {
                contact.material = if (10..26).contains(&n) {
                    Surface::Cloth
                } else {
                    Surface::Oak
                };
            }
            for w in &mut p.tyres.wheel {
                w.slide = 0.75;
            }
            r.elapsed += STEP;
            let shared = marks.trail.len();
            marks.tick(&r);
            if n == 10 || n == 26 {
                assert_eq!(marks.trail.len(), shared, "wrote across the seam");
            }
        }
        for dye in [Surface::Oak, Surface::Cloth] {
            assert!(marks.trail.iter().any(|q| q.tint == dye));
        }
    }

    #[test]
    fn milk_stays_where_each_wheel_touched_and_never_draws_in_air() {
        let mut r = Race {
            course: 1,
            extras: false,
            ..Race::default()
        };
        r.start(true);
        r.stage = Phase::Run;
        let mut marks = Marks::default();
        for j in 0..42 {
            let p = &mut r.players[0];
            p.x = -2.9;
            p.d = 93. + j as f32 * 0.17;
            p.speed = 20.4;
            p.repose(&TRACKS[1], r.kit[0]);
            r.elapsed += STEP;
            marks.tick(&r);
        }
        let count = marks.trail.len();
        assert!(
            count > 22
                && marks
                    .trail
                    .iter()
                    .any(|a| a.side < 0. && a.tint == Surface::Milk)
        );
        let at = marks.trail[0].a.at;
        r.players[0].height = 2.4;
        for _ in 0..15 {
            r.players[0].d += 0.19;
            r.elapsed += STEP;
            marks.tick(&r)
        }
        assert_eq!(marks.trail.len(), count);
        assert_eq!(marks.trail[0].a.at, at);
        r.stage = Phase::Pause;
        marks.tick(&r);
        assert_eq!(marks.trail.len(), count);
        r.stage = Phase::Grid;
        marks.tick(&r);
        assert!(marks.trail.is_empty());
    }
    #[test]
    fn wheel_marks_survive_a_split_and_stay_under_the_vertex_budget() {
        let mut r = Race {
            course: 2,
            extras: true,
            ..Race::default()
        };
        r.kit[0] = Kit::new(3);
        r.start(true);
        let mut marks = Marks::default();
        let mut dirt = 0;
        for n in 0..2800 {
            let steering = (n as f32 * 0.035).sin() * 0.61;
            r.tick([
                Input {
                    x: steering,
                    a: n == 688,
                    ..Default::default()
                },
                Input::default(),
            ]);
            marks.tick(&r);
            assert!(marks.trail.len() <= MAX_STRIPS);
            if let Some(t) = marks.trail.back() {
                assert!(t.a.at.is_finite() && t.b.at.is_finite());
                assert!(t.a.at.distance(t.b.at) < 1.25);
                if t.tint == Surface::Turf {
                    dirt += 1
                }
            }
        }
        assert!(dirt > 820);
    }
}
