//! Rolled edges on the cardboard and the split planks. These rails run
//! lengthwise. Treat the round end as a tapered skid, not a row of posts.
//! Keep the tyres and momentum on whichever side the bumper approached.
use super::{BOARD, CUT, Driver, Kit, LIP, STEP, Track, smooth};
use crate::track::MOON;

impl Driver {
    pub(super) fn rails(&mut self, w: &Track, k: Kit, old: &Self) {
        let s = w.wrap(self.d);
        let [r, nose, tail] = k.footprint();
        let shortcut = self.shortcut;
        let height = self.height;
        let yaw = self.yaw.sin();
        let mut rail = |tag, line: f32, from: f32, to: f32, side: f32| {
            let at = s - from;
            let left = to - s;
            if at < -nose || left < -tail {
                return;
            }
            let side = if side != 0. {
                side
            } else if old.x > line {
                1.
            } else {
                -1.
            };
            let length = if yaw * side > 0. { nose } else { tail };
            let width = r + (length - r) * yaw.abs() + 0.09;
            let taper = smooth((at + nose) / (nose + 0.38)).min(smooth((left + tail) / tail));
            let clearance = (self.x - line) * side;
            let depth = width * taper - clearance;
            if depth <= 0. || clearance < -width && tag != CUT {
                return;
            }
            // The piece widens over its rolled nose. Contact takes the
            // transverse component and a little paint, never reverses thrust.
            let closing = (-self.dx * side).max(0.);
            let speed = self.speed;
            let normal = (closing / speed.max(0.1)).min(1.);
            let friction = (0.65 + 1.9 * self.steer.abs()) * STEP;
            let cost = speed * (1. - (1. - normal * normal).sqrt()).min(0.50)
                + depth.min(0.18) * 0.63
                + friction * speed.min(1.);
            self.x += depth * side;
            self.speed = (speed - cost).max(0.);
            self.dx = (self.dx * side).clamp(0., self.speed) * side;
            // Torque about the bumper aligns the nose but allows immediate
            // steer-off. No attraction to a rail and no steering after release.
            let into = (yaw * side).max(0.);
            self.yaw -= side * (into * (STEP * 10. + 0.12 * normal)).min(4.8 * STEP);
            if self.tyres.yaw_rate * side > 0. {
                self.tyres.yaw_rate *= 0.23;
            }
            self.contact.tangent = 0.;
            self.contact.side = 0.061;
            self.contact.normal = -side;
            self.grinding(tag, -side, closing.max((depth / STEP).min(5.)));
        };
        if shortcut {
            let (a, b) = w.cut_limits();
            rail(CUT, 0.424, a + nose, b, 1.);
            rail(CUT, 7.176, a + nose, b, -1.);
            return;
        }
        for j in w.jumps {
            if s < j.lip - j.ramp - nose || s > j.lip + tail {
                continue;
            }
            if height > w.ramp(s.min(j.lip), j.x) + 0.51 {
                continue;
            }
            for line in [j.x - j.half, j.x + j.half] {
                rail(LIP, line, j.lip - j.ramp, j.lip, 0.);
            }
        }
        for [a, b, width] in [[w.fork, w.merge, 7.79], [MOON[0], MOON[1], 7.60]] {
            if s < a - nose || s > b + tail || height > 0.54 {
                continue;
            }
            let split = 0.174 * ((s - a).min(b - s) / 3.).clamp(0., 1.);
            let sign = if old.x < 0. || old.x == 0. && old.dx < 0. {
                -1.
            } else {
                1.
            };
            rail(BOARD, sign * split, a, b, sign);
            rail(BOARD, -width + 0.058, a, b, 0.);
        }
    }

    pub(super) fn grinding(&mut self, tag: u32, wall: f32, closing: f32) {
        self.rubbing = true;
        let c = &mut self.contact;
        let amount = smooth(self.speed / 14.) * (0.34 + 0.66 * smooth(closing / 6.));
        if c.grind <= 0. && self.speed > 5. {
            c.strikes += 1;
            c.speed = closing;
        }
        c.tag = tag;
        c.grind = 0.135;
        c.flare = c.flare.max(amount);
        c.wall_side = wall.signum();
        self.clean = 0.;
    }
}
