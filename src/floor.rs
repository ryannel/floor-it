//! Integrate once in the bedroom, then measure lap progress. The two
//! coordinates may disagree away from the tape, particularly on the inside
//! of a hairpin. Preserve the actual position and horizontal momentum there.
use super::{Driver, driving::wrap_angle};
use crate::track::{Frame3, Track};
use glam::Vec3;

#[derive(Clone, Copy, Debug)]
pub struct Floor {
    frame: Frame3,
    station: f32,
    lane: f32,
}

impl Driver {
    // Impulses and bumper separations since the last projection act in the
    // stored horizontal axes. A stationary surface never moves the chassis.
    pub fn frame(&self, w: &Track) -> Frame3 {
        if let Some(f) = self.floor {
            let at = f.frame.at
                + (self.x - f.lane) * f.frame.right
                + (self.d - f.station) * f.frame.forward;
            Frame3 { at, ..f.frame }
        } else {
            w.route(self.d, self.x, self.shortcut)
        }
    }

    fn orient(&mut self, old: Frame3, new: Frame3) {
        let change = wrap_angle(old.yaw() - new.yaw());
        if change == 0. {
            return;
        }
        let [along, across] = self.velocity().components();
        let (sn, cs) = change.sin_cos();
        self.yaw = wrap_angle(self.yaw + change);
        self.dx = (across * cs - along * sn).clamp(-self.speed, self.speed);
        self.tyres.reversed = along * cs + across * sn < -0.0001;
    }

    // The ruler connects the same two gates with a different arc length.
    // Invert its centre spline, including the two curved approaches. An
    // inside pass on a curve earns time according to the metres saved.
    fn ruler(w: &Track, at: Vec3, from: f32, guess: f32, budget: f32) -> (f32, f32) {
        let mut d = guess;
        for _ in 0..4 {
            let f = w.route(d, 3.8, true);
            let dir = f.forward.with_y(0.).normalize_or(f.forward);
            let along = (at - f.at).dot(dir);
            if along.abs() < 0.00014 {
                break;
            }
            let x = 3.8 + (at - f.at).dot(f.right);
            let stretch =
                (w.route(d + 0.043, x, true).at - w.route(d - 0.043, x, true).at).dot(dir) / 0.086;
            d = (d + along / stretch.max(0.223)).clamp(from - budget, from + budget);
        }
        let f = w.route(d, 3.8, true);
        (d, 3.8 + (at - f.at).dot(f.right))
    }

    pub(super) fn take_ruler(&mut self, w: &Track) {
        let base = self.frame(w);
        let (d, lane) = Self::ruler(w, base.at, self.d, self.d, 0.22);
        self.d = d;
        self.x = lane;
        self.shortcut = true;
        self.orient(base, self.frame(w));
    }

    pub(super) fn travel(&mut self, w: &Track, old: &Self, forward: f32) {
        let right = self.x - old.x;
        let distance = right.hypot(forward);
        if distance < 1e-7 {
            return;
        }
        let base = old.frame(w);
        let at = base.at + base.forward * forward + base.right * right;
        if old.shortcut {
            let (d, lane) = Self::ruler(w, at, old.d, old.d + forward, distance * 4.58);
            self.x = lane;
            self.d = d;
            self.orient(base, w.route(d, lane, true));
            return;
        }
        // Only project in a continuous neighbourhood of the previous
        // station. A nearby leg of the lap can never buy an extra corner.
        let budget = distance * if old.floor.is_some() { 1.52 } else { 2.52 };
        let mut d = old.d + forward;
        for _ in 0..4 {
            let s = w.section(d);
            let diff = at - s.origin;
            let x = diff.dot(s.right);
            let along = diff.dot(s.forward);
            if along.abs() < 0.00009 {
                break;
            }
            let next = (d + along / s.stretch(x).max(0.26)).clamp(old.d - budget, old.d + budget);
            if next == d {
                break;
            }
            d = next;
        }
        let s = w.section(d);
        let diff = (at - s.origin).with_y(0.);
        let lateral = diff.dot(s.right);
        let inside = w.inside(w.wrap(d));
        let side = if inside && old.route != 0 {
            old.route as f32
        } else if lateral < 0. {
            -1.
        } else {
            1.
        };
        let lane = lateral - side * s.gap;
        // A divider is resolved by the tapered bumper pass. Never jump
        // between elevated and floor-level roads while solving a contact.
        self.x = if inside && lane * side < 0. {
            side * 0.0001
        } else {
            lane
        };
        self.d = d;
        let far = (diff - s.right * (s.gap * side)).length();
        let free = far > if old.floor.is_some() { 7.81 } else { 7.88 };
        // A tight inside cut can outrun the bounded progress estimate.
        // On the way back in, a small distance to the centreline is NOT
        // proof that (d,x) reproduces the car's position along that line.
        // Hand back to road coordinates only when both axes agree.
        let unresolved = old.floor.is_some()
            && (diff - s.right * (self.x + s.gap * side)).length_squared() > 0.00042_f32.powi(2);
        self.floor = if (free && !old.climbing) || unresolved {
            self.x = far * side;
            Some(Floor {
                frame: Frame3::new(at.with_y(0.), s.forward),
                station: d,
                lane: self.x,
            })
        } else {
            None
        };
        let next = self.frame(w);
        self.orient(base, next);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::track::TRACKS;

    fn wide(d: f32, x: f32) -> Driver {
        let w = &TRACKS[0];
        let s = w.section(d);
        Driver {
            d,
            x,
            speed: 17.,
            yaw: -x.signum() * 0.41,
            floor: Some(Floor {
                frame: Frame3::new(s.origin + s.right * x, s.forward),
                station: d,
                lane: x,
            }),
            ..Default::default()
        }
    }

    #[test]
    fn only_a_driver_who_stays_wide_needs_directions() {
        use crate::race::{Kit, scenery::Tape};
        let w = &TRACKS[0];
        for toy in 0..6 {
            for side in [-1., 1.] {
                let k = Kit::new(toy);
                // Between the tape and the putty foot of the pencil gate.
                let mut p = wide(0., 10.67 * side);
                let cue = if side < 0. { Tape::Right } else { Tape::Left };
                for _ in 0..43 {
                    p.pedals(1., 0.);
                    assert_eq!(p.tape_hint(w, k), None);
                }
                for _ in 0..6 {
                    p.pedals(1., 0.);
                }
                assert_eq!(p.tape_hint(w, k), Some(cue), "{toy} {side}");
                let mut leaving = p;
                leaving.dx = -side * 8.;
                assert_eq!(leaving.tape_hint(w, k), None);
                leaving.dx = 0.;
                leaving.contact.back = 0.7;
                assert_eq!(leaving.tape_hint(w, k), None);
                leaving.contact.back = 0.;
                leaving.height = 1.;
                assert_eq!(leaving.tape_hint(w, k), None);
                p.floor = None;
                p.x = 2.;
                p.pedals(1., 0.);
                assert_eq!(p.contact.away, 0.);
                assert_eq!(p.tape_hint(w, k), None);
            }
        }
    }

    #[test]
    fn the_blue_tape_hint_cannot_point_through_the_cardboard_den() {
        let w = &TRACKS[0];
        let mut p = wide(34., 50.);
        p.contact.away = 1.;
        p.yaw = -0.162;
        assert_eq!(p.tape_hint(w, crate::race::Kit::new(0)), None);
    }

    #[test]
    fn rejoining_the_clock_bend_must_not_erase_the_distance_still_ahead() {
        let w = &TRACKS[0];
        let station = 166.2;
        let s = w.section(station);
        // Replay the end of a deep cut. The driver's estimate of progress
        // is still 4 m behind the front axle as the car crosses the tape.
        let at = s.origin + s.forward * 4. + s.right * 6.81;
        let x = (at - s.origin).length();
        let mut p = Driver {
            d: station,
            x,
            speed: 21.,
            floor: Some(Floor {
                frame: Frame3::new(at, s.forward),
                station,
                lane: x,
            }),
            ..Default::default()
        };
        let direction = (s.forward - s.right * 0.387).normalize();
        for n in 1..=64 {
            let from = p;
            let frame = from.frame(w);
            let step = direction * 0.173;
            p.x += frame.right.dot(step);
            p.travel(w, &from, frame.forward.dot(step));
            let to = p.frame(w);
            let expected = at + step * n as f32;
            assert!(
                to.at.distance(expected) < 0.0025,
                "frame {n}, expected {expected:?}, found {:?}",
                to.at
            );
            assert!(
                (to.forward * p.yaw.cos() - to.right * p.yaw.sin()).distance(s.forward) < 0.00015
            );
        }
        assert!(p.floor.is_none());
    }
}
