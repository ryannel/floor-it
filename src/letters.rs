//! Hollow alphabet blocks at the flag. The banner has its own two pencil
//! supports. Knocking out the bottom block brings the letters tumbling down.
//! The simulation uses coordinates fixed to the arch, shared by both seats.
use super::{Driver, Kit, Race, STEP};
use crate::track::Track;
use glam::{Quat, Vec3, vec3};

const HALF: f32 = 1.5;
const FLOOR: f32 = 0.031;
#[derive(Clone, Copy, Debug, Default)]
pub struct Letter {
    pub at: Vec3,
    pub q: Quat,
    v: Vec3,
    spin: Vec3,
    rest: f32,
    loose: bool,
    struck: f32,
    pub knocks: u32,
    pub energy: f32,
}

#[derive(Clone, Copy, Debug)]
pub struct Letters(pub [Letter; 6]);

impl Default for Letters {
    fn default() -> Self {
        Self(std::array::from_fn(|i| {
            let side = if i < 3 { -1. } else { 1. };
            let j = (i % 3) as f32;
            Letter {
                at: vec3(10. * side, (2. * j + 1.) * HALF + FLOOR, 0.),
                q: Quat::from_rotation_y((j * 0.084 - 0.048) * side),
                ..Letter::default()
            }
        }))
    }
}

impl Letter {
    fn support(self) -> f32 {
        (self.q.conjugate() * Vec3::Y).abs().element_sum() * HALF
    }
    fn knock(&mut self, energy: f32) {
        self.knocks += 1;
        self.energy = energy;
    }
    fn fall(&mut self) {
        if !self.loose {
            return;
        }
        self.struck = (self.struck - STEP).max(0.);
        self.v.y -= 29.6 * STEP;
        self.at += self.v * STEP;
        self.q = (Quat::from_scaled_axis(self.spin * STEP) * self.q).normalize();
        let base = FLOOR + self.support();
        if self.at.y > base {
            return;
        }
        self.at.y = base;
        let incoming = (-self.v.y).max(0.);
        if incoming > 4.5 {
            self.knock((incoming / 18.).min(1.));
        }
        let rebound = if incoming < 1.46 {
            0.
        } else {
            incoming * 0.244
        };
        let drag =
            (1. - 0.51 * (incoming + rebound) / self.v.with_y(0.).length().max(0.01)).max(0.);
        self.v = (self.v * drag).with_y(rebound);
        self.spin *= 1. - (incoming * 0.033).min(0.49);
        if rebound > 0. {
            return;
        }
        // As the cube runs out of energy, gravity turns its nearest face
        // down. Keep the centre height tied to the lowest corner throughout.
        let up = self.q.conjugate() * Vec3::Y;
        let axis = up.abs().max_position();
        let face = self.q * Vec3::AXES[axis] * up[axis].signum();
        let alignment = Quat::from_rotation_arc(face, Vec3::Y);
        self.rest += STEP;
        let u = if self.rest > 0.52 {
            1.
        } else {
            1. - (-12. * STEP).exp()
        };
        self.spin *= 1. - u;
        self.q = Quat::IDENTITY.slerp(alignment, u) * self.q;
        self.at.y = FLOOR + self.support();
        if u == 1. && self.v.length_squared() < 0.0001 {
            self.loose = false;
        }
    }
}

impl Letters {
    fn bump(&mut self, p: &mut Driver, k: Kit, w: &Track) {
        if p.speed < 0.24 || p.finish.is_some() {
            return;
        }
        let base = w.frame(0., 0.);
        let car = p.frame(w);
        let diff = car.at - base.at;
        if diff.length_squared() > 40. * 40. {
            return;
        }
        let origin = vec3(
            diff.dot(base.right),
            diff.y + p.rise(w),
            -diff.dot(base.forward),
        );
        let turn = Quat::from_rotation_y(car.yaw() - base.yaw());
        let heading = turn * Quat::from_rotation_y(p.yaw) * Vec3::NEG_Z;
        let [along, across] = p.velocity().components();
        let speed = turn * vec3(across, 0., -along);
        let [r, f, b] = k.footprint();
        for j in [0, 3] {
            for i in j..j + 3 {
                let piece = self.0[i];
                let to = piece.at - origin;
                if piece.struck > 0. || to.y > r * 1.98 + piece.support() || to.y < -piece.support()
                {
                    continue;
                }
                let arm = to.dot(heading).clamp((r - b).min(0.), (f - r).max(0.));
                let gap = (to - heading * arm).with_y(0.);
                let normal = gap.normalize_or_zero();
                let closing = (speed - piece.v).dot(normal);
                if gap.length_squared() > (HALF + r).powi(2) || closing <= 0.05 {
                    continue;
                }
                let speed_in = closing.min(38.);
                let sign = if j == 0 { -1. } else { 1. };
                let impulse = (speed.normalize_or_zero() * 0.43 + normal * 0.57) * speed_in;
                // The struck block goes ahead. The next one tips towards
                // the car's wake while the top one lags behind. Do not
                // impart another impulse to letters already in flight.
                for h in i..j + 3 {
                    let e = &mut self.0[h];
                    if h != i && (e.loose || e.knocks > 0) {
                        continue;
                    }
                    let step = h - i;
                    e.loose = true;
                    e.rest = 0.;
                    e.struck = 0.32;
                    let force = (speed_in * 0.08).clamp(0.26, 1.);
                    e.v = match step {
                        0 => impulse * 1.135 + vec3(sign * 8.86, 6.28, 0.) * force,
                        1 => impulse * 0.41 + vec3(-sign * 9.91, 4.38, 0.58) * force,
                        _ => vec3(sign * 4.95, 1.92, 3.47) * force,
                    };
                    e.spin = vec3(
                        e.v.z * 0.45,
                        sign * (2. + step as f32) * force,
                        -e.v.x * 0.65 + sign * force,
                    );
                    if h == i {
                        e.knock((speed_in / 16.).min(1.));
                    }
                }
                // Little hollow castings. A broadside clips a little paint,
                // a direct square-on impact costs about one car length.
                let mass = k.motor().body.mass;
                let spend = (0.137 / (mass + 0.137)) * (speed_in / p.speed.max(0.01)).min(1.);
                p.speed *= 1. - spend;
                p.dx *= 1. - spend;
                p.grit = p.grit.max(0.08);
                break;
            }
        }
    }
}

impl Race {
    pub(super) fn turn_letters(&mut self, w: &Track) {
        if w.id != 0 {
            return;
        }
        for e in &mut self.letters.0 {
            e.fall()
        }
        for i in 0..self.active() {
            self.letters.bump(&mut self.players[i], self.kit[i], w);
        }
    }
}
