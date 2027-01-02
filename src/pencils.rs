//! Loose coloured pencils. A toy and a pencil exchange momentum through
//! the same rounded body contacts as two cars. Plane coordinates use X,Z.
//! Prop motion is shared by the two cameras, including the lap-two mess.
use super::{Driver, Form, METRE, SLOTS, STEP, V};
use crate::track::Track;
use std::f32::consts::FRAC_PI_3;
use thrum::ride::{Barriers, Chassis, Footprint, PlanarMotion};

include!("rules/pencils.rs");

#[derive(Clone, Copy, Debug, Default)]
pub struct Pencil {
    pub centre: V,
    pub angle: f32,
    pub roll: f32,
    pub hits: u32,
    pub hit_by: usize,
    pub energy: f32,
    pub eraser: bool,
    pub rolls: u32,
    velocity: V,
    spin: f32,
    wait: f32,
    awake: bool,
    sampled: bool,
    pub ground: [f32; 3],
}

#[derive(Clone, Copy, Debug)]
pub struct Pencils(pub [Pencil; PENCILS.len()]);

impl Default for Pencils {
    fn default() -> Self {
        Self(PENCILS.map(|[x, z, angle, _]| Pencil {
            centre: V::new(x, z),
            angle,
            ..Default::default()
        }))
    }
}

impl Pencil {
    // Once resting on the wood or a throw, only moving this pencil can
    // change its support. Both cameras share the same three readings.
    fn support(&mut self, w: &Track, length: f32) {
        let Some(mesh) = super::super::road::mesh(w) else {
            return;
        };
        let axis = self.axis();
        let ahead = [axis.y, 0., -axis.x];
        self.ground = [-0.5, 0., 0.5].map(|u| {
            let p = self.centre + axis * (u * length);
            mesh.contact(
                [p.x, 0.735, p.y],
                [0., 1., 0.],
                ahead,
                0.735,
                0.413,
                -0.07..=0.37,
                |_| true,
            )
            .map_or(0., |h| h.height)
        });
        self.sampled = true;
    }
    pub fn pitch(self, length: f32) -> f32 {
        ((self.ground[0] - self.ground[2]) / length).atan()
    }
    pub fn height(self) -> f32 {
        // The flats alternate with the six raised corners. The tin rim
        // supports the eraser end a little above a perfectly flat face.
        let flat = (self.roll / FRAC_PI_3).round() * FRAC_PI_3;
        let tilt = (self.roll - flat).abs();
        let base = self.ground[1].max(0.5 * (self.ground[0] + self.ground[2]));
        base + (0.812 * (0.5 * FRAC_PI_3 - tilt).cos()).max(0.747) + 0.018
    }
    fn axis(self) -> V {
        let (s, c) = self.angle.sin_cos();
        V::new(s, c)
    }

    fn set_down(&mut self, field: &Barriers, length: f32, offset: V, angle: f32) {
        let axis = self.axis();
        let turned = V::from_angle(-angle).rotate(axis);
        let half = 0.5 * length;
        let end = half + 1.04;
        // The pencil can slide out of reach but should not vanish through
        // a skirting board or the foot of the desk. Sweep the shaft too.
        let count = (end * 2. / 1.36).ceil() as i32;
        let mut depth = 0.;
        let mut normal = V::ZERO;
        let mut lever = V::ZERO;
        for i in 0..=count {
            let from = -end + 2. * end * i as f32 / count as f32;
            let a = self.centre + from * axis;
            let b = self.centre + offset + from * turned;
            if let Some(h) = field.sweep(a.to_array(), b.to_array(), 0.717, |tag| {
                tag <= 5 || (9..=10).contains(&tag)
            }) {
                let n = V::from_array(h.normal);
                let d = h.depth + (1. - h.time) * (b - a).dot(n);
                if d > depth {
                    depth = d;
                    normal = n;
                    lever = axis * from;
                }
            }
        }
        self.centre += offset - normal * depth.min(0.52);
        self.angle += angle;
        if depth > 0. {
            let r = lever.perp().dot(normal);
            let k = 12. / (length + 3.46).powi(2);
            let approach = self.velocity.dot(normal) - self.spin * r;
            let kick = 1.27 * approach.max(0.) / (1. + r * r * k);
            self.velocity -= kick * normal;
            self.spin += kick * k * r;
        }
    }

    fn tick(&mut self, field: &Barriers, length: f32) {
        self.wait = (self.wait - STEP).max(0.);
        if !self.awake {
            return;
        }
        let across = self.axis().perp();
        let before = self.velocity.dot(across);
        let roll = self.roll + before * STEP / 0.773;
        if before.abs() > 1.9 && (roll / FRAC_PI_3).round() != (self.roll / FRAC_PI_3).round() {
            self.rolls += 1;
        }
        self.roll = roll;
        // Flat-sided wood clatters to rest much sooner than a rubber tyre.
        // Sliding along the grain stops faster than rolling across it.
        let mut axial = self.velocity - across * before;
        axial *= 1. - (STEP * 11.3 / axial.length().max(0.001)).min(1.);
        let lateral =
            (before.abs() - STEP * (5.83 + before.abs() * 0.69)).max(0.) * before.signum();
        self.velocity = axial + across * lateral;
        self.spin =
            (self.spin.abs() - STEP * (1.3 + self.spin.abs() * 1.97)).max(0.) * self.spin.signum();
        self.set_down(field, length, self.velocity * STEP, self.spin * STEP);
        if lateral.abs() < 1.47 {
            let flat = (self.roll / FRAC_PI_3).round() * FRAC_PI_3;
            self.roll += (flat - self.roll) * 0.15;
            self.awake = self.spin.abs() > 0.002
                || self.velocity.length_squared() > 0.001
                || (flat - self.roll).abs() > 0.001;
        }
    }
    fn meet(&mut self, field: &Barriers, length: f32, car: &mut Form, p: &mut Driver, seat: usize) {
        if car.foot > self.height() + 0.64 || car.top < 0.24 {
            return;
        }
        let diff = self.centre - car.at / METRE;
        let end = length * 0.5 + 1.71;
        if diff.length_squared() > (end + 3.).powi(2) {
            return;
        }
        let axis = self.axis();
        let at = (self.centre * METRE).to_array();
        let prop = Footprint::new(
            at,
            axis.to_array(),
            [end * METRE, (end + 0.25) * METRE, 0.735 * METRE],
            0.7 * METRE,
        );
        let Some(hit) = car.shape.contact(prop) else {
            return;
        };
        let mass = 0.084 + length * 0.004;
        let mut motion = PlanarMotion {
            at,
            velocity: (self.velocity * METRE).to_array(),
            spin: -self.spin,
            body: Chassis {
                mass,
                yaw_inertia: mass * (2. * end * METRE).powi(2) / 12.,
            },
        };
        let eraser = (V::from_array(hit.at) / METRE - self.centre).dot(axis) > length * 0.5;
        let v0 = car.velocity();
        let mut impact = car.motion;
        let closing = hit.resolve(
            &mut impact,
            &mut motion,
            if eraser { 0.37 } else { 0.212 },
            0.15,
        ) / METRE;
        let normal = V::from_array(hit.normal);
        let free = self.wait <= 0.;
        if closing > 0. {
            // A jam against a heavy wall lets the pencil ride under the
            // bumper. Do not apply a fresh impact every simulation step.
            if free {
                car.motion = impact;
                car.touched = true;
                let delta = car.velocity() - v0;
                let shock = V::new(delta.dot(car.nose), delta.dot(car.nose.perp()));
                p.rub.load = (p.rub.load + shock * 10.1).clamp_length_max(53.);
                if closing > 1.3 {
                    self.hits += 1;
                    self.rolls = 0;
                    self.energy = (closing / 21.).clamp(0.05, 1.);
                    self.hit_by = seat;
                    self.eraser = eraser;
                }
                self.wait = 0.153;
            }
            self.velocity = (V::from_array(motion.velocity) / METRE).clamp_length_max(46.);
            self.spin = (-motion.spin).clamp(-8.1, 8.1);
        }
        self.awake = true;
        // BodyContact.normal points from B (the pencil) toward A (the car).
        // Separate the lighter body *away* from the chassis.
        self.set_down(field, length, -normal * (hit.depth / METRE).min(0.47), 0.);
    }
}

impl Pencils {
    pub(super) fn interact(
        &mut self,
        w: &Track,
        forms: &mut [Option<Form>],
        drivers: &mut [Driver; SLOTS],
    ) {
        let field = super::super::scenery::map(w);
        for (piece, [_, _, _, length]) in self.0.iter_mut().zip(PENCILS) {
            let moved = piece.awake || !piece.sampled;
            piece.tick(field, length);
            for (i, candidate) in forms.iter_mut().enumerate() {
                if let Some(car) = candidate {
                    piece.meet(field, length, car, &mut drivers[i], i);
                }
            }
            if moved || piece.awake {
                piece.support(w, length);
            }
        }
    }
}
