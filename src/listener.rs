//! Feedback from the last solved contact patch and the nearest passing toy.
//! Event counters survive multiple 120 Hz physics ticks in one picture.
use super::{follow, smooth};
use crate::race::{Driver, Race, SLOTS, STEP, road::Surface};

#[derive(Default, Debug, Clone, Copy, PartialEq)]
pub struct RoadSound {
    pub cloth: f32,
    pub mud: f32,
    pub spill: f32,
    pub wood: f32,
    pub card: f32,
    pub bumps: u32,
    pub kick: f32,
    pub bias: f32,
    pub splashes: u32,
    wait: f32,
    wet: f32,
}
impl RoadSound {
    pub fn tick(&mut self, p: &Driver, rolling: bool) {
        use Surface::*;
        let mut amount = [0.; 5];
        let mut weight = 0.;
        let mut hit = 0.;
        let mut side = 0.;
        for k in 0..4 {
            if !rolling || p.springs.contacts & (1 << k) == 0 {
                continue;
            }
            let load = p.springs.load[k];
            weight += load;
            let surface = p.ground[k].material;
            let shock = smooth((p.springs.piston[k] - 0.76) / 3.7) * smooth((load - 1.15) / 1.83);
            if shock > hit {
                hit = shock;
                side = if k % 2 == 0 { -1. } else { 1. };
            }
            let index = match surface {
                Cloth | Shag | Quilt | Fleece => 0,
                Soil => 1,
                Milk => 2,
                Ruler | Cut => 3,
                Card => 4,
                _ => continue,
            };
            amount[index] += load;
        }
        let [cloth, mud, spill, wood, card] = amount.map(|a| a / weight.max(1.));
        for (ring, level) in [
            (&mut self.cloth, cloth),
            (&mut self.mud, mud),
            (&mut self.spill, spill),
            (&mut self.wood, wood),
            (&mut self.card, card),
        ] {
            follow(ring, level, 0.026, 0.076);
        }
        self.wait = (self.wait - STEP).max(0.);
        self.wet = (self.wet - STEP).max(0.);
        if spill > 0.12 && self.wet == 0. && p.speed > 5. {
            self.wet = 1.27;
            self.splashes += 1;
        }
        // The landing transient already has the full body closing onto its stops.
        if !rolling || p.land > 0. || p.speed < 4. {
            self.wait = 0.227;
        }
        if self.wait == 0. && hit > 0.352 {
            self.bumps += 1;
            self.kick = hit;
            self.bias = side;
            self.wait = if mud > 0.39 { 0.32 } else { 0.554 };
        }
    }
}

#[derive(Default, Clone, Copy, Debug, PartialEq)]
pub struct Traffic {
    pub seat: Option<usize>,
    pub level: f32,
    pub pan: f32,
    pub rate: f32,
    pub passes: u32,
    pub other: usize,
    pub side: f32,
    pub speed: f32,
    last: [f32; SLOTS],
    wait: f32,
}
impl Traffic {
    pub fn tick(&mut self, r: &Race, i: usize) {
        let p = &r.players[i];
        self.wait = (self.wait - STEP).max(0.);
        let mut top = 0.;
        let mut best = None;
        let mut pass = None;
        let mut rush = 0.;
        let w = r.track();
        for j in 0..r.active() {
            if j == i {
                continue;
            }
            let q = &r.players[j];
            let gap = q.d - p.d;
            let last = self.last[j];
            self.last[j] = gap;
            if q.finish.is_some()
                || p.route != q.route
                || p.shortcut != q.shortcut
                || gap.abs() > 14.
                || (p.rise(w) - q.rise(w)).abs() > 2.3
            {
                continue;
            }
            let side = q.x - p.x;
            let rel = q.speed - p.speed;
            let player = j < r.humans();
            // The audible peak of a toy's signature comes just after the attack.
            // Cue at shoulder distance. The human pair shares one pan and cooldown.
            let mark = if r.kit[j].guest { 1.79 } else { 0.18 };
            if j > i
                && self.wait == 0.
                && p.d > 17.
                && side.abs() < 4.53
                && last * rel.signum() < -mark
                && gap * rel.signum() >= -mark
                && rel.abs() > (if player { 4.7f32 } else { 6.2 }).max(rush)
            {
                pass = Some((j, side));
                rush = rel.abs();
            }
            // AI opponents share one throttle voice per human listener. Lock on
            // until a different car is substantially closer, then fade through zero.
            if player || r.course != 0 {
                continue;
            }
            let near = 1. - smooth((gap * gap + 1.3 * side * side).sqrt() / 13.8);
            let priority = near
                * if q.burn { 1.62 } else { 1. }
                * if self.seat == Some(j) { 1.31 } else { 1. };
            if priority > top {
                top = priority;
                best = Some((j, near, side, rel, gap));
            }
        }
        if let Some((j, side)) = pass {
            self.wait = if r.kit[j].guest { 2.31 } else { 1.13 };
            self.passes += 1;
            self.other = j;
            self.side = side;
            self.speed = rush;
        }
        if let Some((j, level, dx, rel, gap)) = best {
            if self.seat == Some(j) || self.level < 0.016 {
                self.seat = Some(j);
                let other = &r.players[j];
                let mut rate = if other.power.shaft.rpm > 0. {
                    0.53 + 0.88 * other.power.rev
                } else {
                    0.69 + 0.54 * other.speed / 32.
                };
                rate -= 0.112 * (rel * gap * 0.033).clamp(-1., 1.);
                follow(&mut self.rate, rate, 0.054, 0.054);
                follow(&mut self.pan, dx.clamp(-3., 3.) * 0.52, 0.056, 0.056);
                let level = level
                    * (0.62
                        + 0.38 * r.players[j].power.rev
                        + if r.players[j].burn { 0.51 } else { 0. });
                follow(&mut self.level, level, 0.112, 0.128);
                return;
            }
        }
        follow(&mut self.level, 0., 0.03, 0.042);
        if self.level < 0.001 {
            self.seat = None;
        }
    }
}
