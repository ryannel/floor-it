//! Share acceleration and cornering between the four contact patches.
//! Forces below are per unit of total vehicle mass.
use super::{Driver, Kit, MAX_SPEED, STEP, road::Surface};
use crate::{
    suspension::GRAVITY,
    track::{Track, smooth},
};
use glam::Vec3 as V;
use thrum::ride::TyreForce;

#[derive(Clone, Copy, Debug, Default)]
pub struct Tyre {
    /// Tangential speeds at the tyre and on the surface, in course units / s.
    pub tread: f32,
    pub rolling: f32,
    pub side: f32,
    pub load: f32,
    pub forward: f32,
    pub lateral: f32,
    pub capacity: f32,
    pub used: f32,
    /// Specific power dissipated by lateral slip (watts/kg).
    pub heat: f32,
    pub slide: f32,
}
impl Tyre {
    pub fn slip(self) -> f32 {
        (self.tread - self.rolling) / (self.rolling.abs() + 3.)
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Running {
    pub wheel: [Tyre; 4],
    pub yaw_rate: f32,
    pub spin: f32,
    pub scrub: f32,
    pub locking: f32,
    pub side_force: f32,
    pub slide_drag: f32,
    pub drag: f32,
    pub ready: bool,
}

impl Surface {
    // Friction multiplier and the speed a coating costs at cruise. A deep tread
    // can bite into the molehills, but it doesn't help on glazed kitchen tile.
    pub fn tyre(self, k: Kit) -> (f32, f32) {
        let truck = k.setup().chunky();
        let (grip, loss) = match self {
            Self::Air => (0., 0.),
            Self::Oak => (1., 0.),
            Self::Tile => (0.906, 0.0),
            Self::Turf => {
                if truck {
                    (1.025, 0.032)
                } else {
                    (0.792, 0.41)
                }
            }
            Self::Tape => (1.052, 0.16),
            Self::Ruler | Self::Cut => (0.961, 0.0),
            Self::Card => (1.04, 0.18),
            Self::Cloth => (1.128, if truck { 0.96 } else { 1.86 }),
            Self::Soil => {
                if truck {
                    (0.978, 0.25)
                } else {
                    (0.619, 1.58)
                }
            }
            Self::Milk => (0.376, 0.124),
        };
        // Short rally tread cuts through deep pile. Sticky tape and tile stay slippery.
        let (grip, loss) = if k.setup().style == super::handling::Style::Rally
            && matches!(self, Self::Cloth | Self::Soil | Self::Turf)
        {
            (grip * 1.048, loss * 0.68)
        } else {
            (grip, loss)
        };
        (grip * if k.gear == 0 { 1.083 } else { 1. }, loss)
    }
}

impl Kit {
    /// Fraction of wheel torque delivered through each axle.
    pub fn powered(self, i: usize) -> f32 {
        let front = self.setup().front;
        0.5 * if i < 2 { front } else { 1. - front }
    }
}

/// Free tread speed comes from motor and brake torque. The tangential impulse
/// to match the road shares a single friction circle with the cornering force.
/// The unused impulse remains as wheel rotation, including in the air.
impl Tyre {
    fn push(
        &mut self,
        torque: f32,
        inertia: f32,
        rolling: f32,
        side: f32,
        corner: f32,
        capacity: f32,
    ) {
        // Keep the full brake impulse in the friction request. A stopped
        // rotor still pushes on the road until the car comes to rest.
        let free = self.tread + STEP * torque / inertia;
        let request = (free - rolling) * inertia / STEP;
        let force = TyreForce::combined([request, corner], capacity, 0.836);
        self.forward = force.forward;
        self.lateral = force.lateral;
        self.capacity = capacity;
        self.used = force.used;
        // Tread deflects a little before rubber starts sliding across the floor.
        // Wheel rotation already accounts for longitudinal slip.
        let sliding = (side.abs() - 0.052 * rolling.abs()).max(0.) * side.signum();
        self.heat = force.slip_power([0., sliding]);
        self.tread = (free - self.forward * STEP / inertia).max(0.);
        self.rolling = rolling;
        self.side = side;
        self.slide = if capacity > 0. {
            (1. - force.scale) * smooth((side.abs() + 0.038 * corner.abs() - 0.29) / 3.45)
        } else {
            0.
        };
    }
}

pub struct Demand {
    /// Requested longitudinal and lateral acceleration in the velocity frame.
    pub gas: f32,
    pub brake: f32,
    pub drive: f32,
    pub corner: f32,
    pub bend: f32,
    pub rack: f32,
}

impl Driver {
    pub fn traction(&mut self, w: &Track, k: Kit, ask: Demand) -> f32 {
        let s = k.spec();
        let dt = STEP;
        if !self.tyres.ready
            && self.grounded()
            && self.ground.iter().all(|f| f.material == Surface::Air)
        {
            self.repose(w, k);
        }
        let flying = !self.grounded();
        let (_, q) = self.chassis(w, 0.);
        let side = q * V::X;
        let fwd = q * (-V::Z);
        let speed = self.speed;
        let active = smooth(speed / 5.5);
        let mut velocity = self.velocity();
        let [along_track, across_track] = velocity.components();
        let rack = self.springs.steer_next(ask.rack, dt);
        let car = k.setup();
        let inertia = car.inertia;
        let grip = car.grip
            + match car.style {
                super::handling::Style::Tangerine => 0.199 * smooth((speed - 14.) / 21.),
                super::handling::Style::Static => 0.074 * (1. - smooth(speed / 21.)),
                _ => 0.,
            };
        let turn = -ask.bend * speed + self.tyres.yaw_rate;
        let (sn, cs) = self.yaw.sin_cos();
        let forward = (along_track * cs - across_track * sn).max(0.);
        let across = across_track * cs + along_track * sn;
        let mut alignment = [0.; 4];
        let mut rolling = [0.; 4];
        let mut scrub = [0.; 4];
        let mut available = [0.; 4];
        let mut share = [0.; 4];
        let mut downhill = [0.; 2];
        let mut drag = 0.;
        let mut lateral_speed = 0.;
        for i in 0..4 {
            let (x, z) = s.location(i);
            let theta = s.steering_angle(i, rack);
            let (sin, cos) = theta.sin_cos();
            let a = forward + x * turn;
            let b = across + z * turn;
            alignment[i] = ((forward * cos - across * sin) / speed.max(0.1)).clamp(0., 1.);
            rolling[i] = (a * cos - b * sin).max(0.);
            scrub[i] = a * sin + b * cos;
            share[i] = 0.5 * (if i < 2 { s.b } else { -s.f }) / (s.b - s.f);
            lateral_speed += share[i] * scrub[i];

            let patch = self.ground[i];
            let tread = &mut self.tyres.wheel[i];
            if !self.tyres.ready {
                tread.tread = rolling[i];
                tread.rolling = rolling[i];
                tread.load = self.springs.load[i];
            }
            let on =
                !flying && self.springs.contacts & (1 << i) != 0 && patch.material != Surface::Air;
            // Keep the response to changing load while rejecting isolated impact spikes.
            tread.load += (self.springs.load[i].min(2.6) - tread.load) * 0.316;
            if !on {
                continue;
            }
            let (mut mu, mut loss) = patch.material.tyre(k);
            if let Some(other) = patch.partner {
                let (m, d) = other.tyre(k);
                mu = (mu + m) * 0.5;
                loss = (loss + d) * 0.5;
            }
            let normal = share[i] * tread.load.max(0.035);
            // Decreasing grip per newton as weight piles onto one corner.
            let skating = smooth((scrub[i].abs() - 0.119 * rolling[i]) / (0.32 * speed + 1.));
            let fraction = 1.
                - skating
                    * if i < 2 {
                        0.145
                    } else {
                        0.236 + 0.145 * car.front
                    };
            available[i] = GRAVITY * grip * mu * normal * fraction / (0.87 + 0.13 * tread.load);
            drag += share[i] * loss;
            downhill[0] += normal * GRAVITY * fwd.dot(patch.normal);
            downhill[1] += normal * GRAVITY * side.dot(patch.normal);
        }
        self.tyres.drag += (drag - self.tyres.drag) * 0.17;
        let freewheel = car.style == super::handling::Style::Splinter && ask.brake < 0.015;
        let request = if freewheel {
            ask.drive.max(-car.coast)
        } else {
            ask.drive
        };
        // Jet thrust bypasses the contact patches. It still works off a lip.
        let thrust = if self.burn {
            (request - 26.).max(0.)
        } else if self.magnet > 0. {
            request.max(0.) * 0.532
        } else {
            0.
        };
        let drive = request - thrust;
        // A booster fixed to the chassis points where the car points.
        let thrust = thrust * (1. - active * (1. - self.slip_angle().cos().max(0.)));
        let along = (request * dt).max(-speed);
        let corner = ask.corner;
        let mut total = [0., 0., 0.];
        let mut heat = 0.;
        let mut effects = [0.0_f32; 3];
        // Differential slip consumes extra grip and adds yaw torque at the axles.
        for i in 0..4 {
            let (x, z) = s.location(i);
            let tread = &mut self.tyres.wheel[i];
            let powered = k.powered(i);
            let front = 0.5 * if i < 2 { car.bias } else { 1. - car.bias };
            let split = if drive >= 0. { powered } else { front };
            let mut torque = split * (drive + 4. * inertia * request);
            let slip = tread.slip();
            if flying {
                let free_rev = (speed + ask.gas * 10.4).max(0.);
                torque = if ask.brake > 0.05 {
                    (-ask.brake * 3.31_f32).max(-tread.tread * inertia / dt)
                } else {
                    (free_rev - tread.tread) * inertia * powered * 16.1
                        - 0.184 * inertia * tread.tread
                };
            } else if drive > 0. {
                // A gentle traction cut gives a novice back the steering.
                torque *= 1. - 0.895 * smooth((slip - 0.123) / 0.252);
            } else if drive < 0. && ask.brake > 0.01 {
                torque *= 1. - 0.878 * smooth((-slip - 0.112) / 0.334);
            }
            let rigidity = 5.3 - 3.6 * self.drift.loose;
            let side_force = share[i] * (corner - rigidity * (scrub[i] - lateral_speed));
            tread.push(
                torque,
                inertia,
                (rolling[i] + along).max(0.),
                scrub[i],
                side_force,
                available[i],
            );
            // Near a crest a motor can run free, but only to its mechanical limit.
            tread.tread = tread.tread.min(MAX_SPEED * 1.35);
            // Project propulsion onto the direction of travel. At rest
            // there is no preferred velocity, so we use the car's nose.
            total[0] += tread.forward * (1. - active * (1. - alignment[i]));
            heat += tread.heat;
            total[1] += tread.lateral;
            total[2] += x * tread.forward + z * tread.lateral;
            if available[i] > 0.01 {
                let slide = tread.slip();
                effects[0] = effects[0].max(smooth((slide - 0.041) / 0.242));
                effects[1] = effects[1].max(smooth((-slide - 0.036) / 0.294) * ask.brake);
                let scrub = tread.used * smooth((tread.side.abs() - 1.09) / 5.68);
                let skate = smooth((tread.side.abs() - 2.1) / 5.7) * self.drift.loose;
                effects[2] = effects[2].max(tread.slide.max(0.82 * scrub).max(skate));
            }
        }
        let warm = &mut self.tyres;
        warm.ready = true;
        warm.spin += (effects[0] - warm.spin) * 0.24;
        warm.locking += (effects[1] - warm.locking) * 0.29;
        warm.scrub += (effects[2] - warm.scrub) * 0.183;
        if warm.scrub > 0.25 && speed > 6. {
            self.skid = 0.135;
        }
        let accel = if flying {
            thrust - 0.38 - ask.brake * 1.1
        } else {
            // The component of gravity along the road matters most when
            // coasting. A powered motor has enough reserve to hold its pace.
            total[0]
                + thrust
                + downhill[0]
                    * if freewheel && downhill[0] > 0. {
                        1.
                    } else if ask.gas > 0.1 {
                        0.268
                    } else {
                        0.928
                    }
        };
        let side = if flying {
            0.
        } else {
            (total[1] + downhill[1] * 0.726) * active
        };
        warm.side_force = side;
        // PathVelocity rotates the direction of travel; that alone does
        // no work. Pay for the sliding patches at the measured ground speed.
        // This depends on contact and motion even if no drift was requested.
        warm.slide_drag = heat / speed.max(2.5);
        let loss = warm.slide_drag;
        let [ds, dx] = velocity.advance(ask.bend, self.x, [accel - loss, side], dt);
        self.speed = velocity.speed.min(MAX_SPEED);
        if ask.brake > 0.93 && self.speed < 0.085 {
            self.speed = 0.;
        }
        // Keep a useful forward view even when a toy gets spun by another car.
        // This limits steering angle, never lateral position.
        velocity.angle = velocity.angle.clamp(-0.97, 0.97);
        self.dx = velocity.angle.sin() * self.speed;
        self.x += dx;
        let aim = (-velocity.angle - self.drift.angle + ask.rack * 0.067 * (1. - self.drift.loose))
            * active;
        let torque = if flying {
            0.
        } else {
            total[2].clamp(-17., 17.)
        };
        let pull = 142. + car.settle * 4.8;
        let yaw_push = (aim - self.yaw) * pull - warm.yaw_rate * (car.yaw * 0.66 + 7.6)
            + torque * 1.43 * active;
        warm.yaw_rate = (warm.yaw_rate + dt * yaw_push).clamp(-3.33, 3.33);
        self.yaw = (self.yaw + dt * warm.yaw_rate).clamp(-1.16, 1.16);
        ds.max(0.)
    }
}
