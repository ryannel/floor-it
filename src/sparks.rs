//! Hot flecks from the edge of a stamping. Advance at the physics rate,
//! persist after separation and share the same bounce between both views.
use super::{Driver, Kit, STEP, Track, V, smooth, vec3};
use std::collections::VecDeque;

#[derive(Clone, Copy, Debug)]
pub struct Spark {
    pub at: V,
    pub velocity: V,
    pub age: f32,
    pub life: f32,
    pub scale: f32,
    floor: f32,
    hopped: bool,
}
#[derive(Default)]
pub struct Spray {
    pub live: VecDeque<Spark>,
    rng: u32,
    last: [u32; crate::race::SLOTS],
    flow: [f32; crate::race::SLOTS],
}
impl Spray {
    fn sample(&mut self) -> f32 {
        self.rng = self.rng.wrapping_mul(1664525).wrapping_add(1013904223);
        (self.rng >> 8) as f32 * (1. / 16777216.)
    }
    pub fn step(&mut self) {
        self.live.retain_mut(|s| {
            s.age += STEP;
            s.velocity *= 1. - STEP * 1.17;
            s.velocity.y -= STEP * 46.;
            s.at += s.velocity * STEP;
            if s.at.y < s.floor && s.velocity.y < 0. {
                if s.hopped {
                    return false;
                }
                s.hopped = true;
                s.at.y = s.floor;
                s.velocity *= vec3(0.65, -0.41, 0.65);
                s.scale *= 0.74;
            }
            s.age < s.life
        })
    }
    pub fn contact(&mut self, w: &Track, k: Kit, p: &Driver, slot: usize) {
        let c = p.contact;
        let tap = c.strikes > self.last[slot];
        self.last[slot] = c.strikes;
        if w.id != 0 || (!p.rubbing && !tap) || c.grind <= 0. || p.speed < 4.2 {
            return;
        }
        let amount = smooth((p.speed - 3.) / 12.) * (0.39 + 0.61 * c.flare);
        let edge = if c.tag <= 3 { 1. } else { 0.39 };
        self.flow[slot] += edge * amount * (STEP * 133. + if tap { 14. } else { 0. });
        let count = self.flow[slot].floor() as usize;
        self.flow[slot] -= count as f32;
        if count == 0 {
            return;
        }
        let (body, q) = p.chassis(w, 0.);
        let [width, nose, _] = k.footprint();
        let outward = q * V::X * c.wall_side;
        let frame = p.frame(w);
        let [forward, across] = p.velocity().components();
        let carried = frame.forward * forward + frame.right * across;
        let at = body + outward * (width - 0.017) + q * vec3(0., 0.296, -nose * 0.32);
        for _ in 0..count {
            let at = at + q * vec3(0., 0.16 * self.sample(), self.sample() * 0.99);
            let velocity = carried * (self.sample() * 0.48 - 0.15)
                - outward * (self.sample() * 4.25 - 1.6)
                + V::Y * (0.7 + self.sample() * 5.17);
            let life = 0.105 + self.sample() * 0.208;
            let scale = 0.015 + 0.023 * self.sample();
            if self.live.len() >= 256 {
                self.live.pop_front();
            }
            self.live.push_back(Spark {
                at,
                velocity,
                life,
                age: 0.,
                scale,
                floor: body.y + 0.039,
                hopped: false,
            });
        }
    }
}
