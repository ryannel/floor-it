//! Resolve four rolling patches in body axes and express the result on the course.
//! Observations are divided by mass and scaled back to track units for effects.
use super::motor::{METRE, STEPS, SUB};
use super::{Driver, Kit, MAX_SPEED, STEP, handling, road::Surface};
use crate::track::{Track, smooth};
use glam::Vec3 as V;
use thrum::ride::{ChassisMotion, Pedals};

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
    /// Angular velocity in world space. Positive turns left around +Y.
    pub yaw_rate: f32,
    pub forward_force: f32,
    pub reversed: bool,
    pub spin: f32,
    pub scrub: f32,
    pub locking: f32,
    pub side_force: f32,
    pub slide_drag: f32,
    pub drag: f32,
    /// Smoothed front-axle pneumatic-trail self-aligning bite fraction (`0..=1`).
    pub front_bite: f32,
    pub lateral_slip: [f32; 4],
    pub ready: bool,
}

impl Surface {
    /// Resistance from bending the tufts ahead of the tyre. Wide treads
    /// bridge the pile. At walking pace the driver can simply roll out.
    fn brush(self, k: Kit, speed: f32) -> f32 {
        if !self.pile() {
            return 0.;
        }
        let car = k.setup();
        let tread = if car.chunky() {
            0.82
        } else if car.style == super::handling::Style::Rally {
            0.90
        } else {
            1.
        };
        // At walking pace the tufts part around the tread. At speed the
        // tyre has to flatten a patch of them at once. Set the shoulder
        // of that curve below cruising speed so a careful driver has the
        // same reason to take the wood as a driver on full throttle.
        let press = crate::track::smooth((speed - 4.8) / (14.5 - 4.8));
        tread * (1.45 + 16. * press + 3.35 * (speed / 24.).powi(2).min(1.7))
    }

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
            Self::Shag | Self::Quilt | Self::Fleece => (0.945, 0.),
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
        (grip, loss)
    }
}

impl Kit {
    /// Fraction of wheel torque delivered through each axle.
    pub fn powered(self, i: usize) -> f32 {
        let front = self.setup().front;
        0.5 * if i < 2 { front } else { 1. - front }
    }
}

use super::driving::wrap_angle;
use std::f32::consts::TAU;
pub struct Demand {
    pub gas: f32,
    pub brake: f32,
    pub rough: f32,
    pub tempo: f32,
    pub bend: f32,
    pub rack: f32,
}

impl Driver {
    pub fn traction(&mut self, w: &Track, k: Kit, ask: Demand) -> f32 {
        if !self.tyres.ready
            && self.grounded()
            && self.ground.iter().all(|f| f.material == Surface::Air)
        {
            self.repose(w, k);
        }
        let dyn_cfg = handling::dynamics();
        let motor = k.geared_for(w.id == 0);
        let s = k.spec();
        let car = k.setup();
        let mass = motor.body.mass;
        let mut wheels = motor.wheel;
        let rolling = self.grounded();
        let ground_speed = self.speed;
        let (_, q) = self.chassis(w, 0.);
        let forward = q * (-V::Z);
        let right = q * V::X;
        let rack = self.springs.steer_next(ask.rack, STEP);
        let warm = &mut self.tyres;
        let d = self.drift;
        let (sn, cs) = self.yaw.sin_cos();
        let sign = if warm.reversed && self.dx.abs() < ground_speed {
            -1.
        } else {
            1.
        };
        let along = (ground_speed * ground_speed - self.dx * self.dx)
            .max(0.)
            .sqrt()
            * sign;
        let across = self.dx.clamp(-ground_speed, ground_speed);
        let mut motion = ChassisMotion {
            velocity: [
                METRE * (cs * along - sn * across),
                METRE * (sn * along + cs * across),
            ],
            yaw_rate: -warm.yaw_rate,
            spin: [0.; 4],
            lateral_slip: if warm.ready { warm.lateral_slip } else { [0.; 4] },
        };
        let slip = self.drift.side * (-self.yaw - across.atan2(along));
        let axis = (-warm.yaw_rate - warm.side_force / ground_speed.max(10.)) * self.drift.side;
        let recovery = smooth((slip + axis * 0.132 - 0.393) / 0.136);
        // A stability brake catches a spin when there's no more opposite
        // lock. Stay completely out of the driver's way through normal
        // slip angles and drifts, only intervening past `spin_catch_angle`.
        let beta = wrap_angle(-self.yaw - across.atan2(along));
        let direction = beta.signum();
        let outside = if direction > 0. { 0 } else { 1 };
        let rotation = -warm.yaw_rate
            - (beta.cos() * warm.side_force + beta.sin() * warm.forward_force)
                / ground_speed.max(7.);
        let danger = beta.abs() + 0.088 * (direction * rotation).clamp(-1.5, 1.8);
        let limit = dyn_cfg.assist.spin_catch_angle + 0.12 * d.loose;
        let esc = dyn_cfg.assist.esc_strength
            * smooth((danger - limit) / 0.12)
            * smooth((beta.abs() - (0.25 + 0.18 * d.loose)) / 0.13)
            * smooth((ground_speed - 4.5) / 7.);
        let trail_transfer = if (ask.brake > 0.02 || ask.gas < 0.25) && ground_speed > 8. {
            (-warm.forward_force / crate::suspension::GRAVITY).clamp(0., 0.55)
                * smooth(rack.abs() / 0.28)
        } else {
            0.
        };
        let mut hill = [0.; 2];
        let mut drag = 0.;
        let mut weight = 0.;
        for (i, t) in wheels.iter_mut().enumerate() {
            t.steer = -s.steering_angle(i, rack);
            t.relaxation = dyn_cfg.tyre.relaxation_m * smooth((ground_speed - 5.5) / 8.5);
            let patch = self.ground[i];
            let tread = &mut warm.wheel[i];
            if !warm.ready {
                tread.tread = t.velocity(motion.velocity, motion.yaw_rate)[0] / METRE;
                tread.rolling = tread.tread;
                tread.load = self.springs.load[i];
            }
            motion.spin[i] = tread.tread * METRE / t.radius;
            let on =
                rolling && self.springs.contacts & (1 << i) != 0 && patch.material != Surface::Air;
            let actual = if on {
                self.springs.load[i].min(2.84)
            } else {
                0.
            };
            tread.load += (actual - tread.load) * dyn_cfg.suspension.load_filter;
            if !on {
                continue;
            }
            let (mut mu, mut loss) = patch.material.tyre(k);
            let mut brush = patch.material.brush(k, ground_speed);
            if let Some(other) = patch.partner {
                let (m, l) = other.tyre(k);
                mu = (mu + m) * 0.5;
                loss = (loss + l) * 0.5;
                brush = (brush + other.brush(k, ground_speed)) * 0.5;
            }
            let front = i < 2;
            let static_load = 0.5 * (if front { s.b } else { -s.f }) / (s.b - s.f);
            let share = static_load * tread.load;
            weight += share;
            // Downforce grows with the square of airspeed. It increases
            // the supported tyre load on a straight, not in midair.
            let aero = dyn_cfg.tyre.aero_downforce * (ground_speed / 36.).powi(2) * beta.cos().powi(2);
            t.normal = mass * 9.80665 * share * (1. + aero);
            let slick = if front {
                0.
            } else {
                (d.loose * 1.236).min(1.) * (1. - recovery)
            };
            let grip = car.grip * dyn_cfg.tyre.grip_scale;
            let sensitivity = tread
                .load
                .max(0.25)
                .powf(-dyn_cfg.tyre.load_sensitivity)
                .clamp(0.78, 1.20);
            let slide_drop = dyn_cfg.tyre.slide_rear_grip_drop + 0.243 * car.front
                - (0.34 + 0.227 * car.front) * smooth((ground_speed - 25.4) / 16.6);
            t.friction = mu * grip * sensitivity * (1. - slide_drop * slick);
            t.sliding = if front { 0.805 } else { 0.825 - 0.042 * slick };
            // Lateral force responds smoothly to carcass slip. A drifting
            // rear tyre retains less side bite than a freely rolling one.
            t.stiffness = [
                dyn_cfg.tyre.long_stiffness,
                if front {
                    dyn_cfg.tyre.front_stiffness
                } else {
                    (dyn_cfg.tyre.rear_stiffness
                        - (dyn_cfg.tyre.slide_rear_stiffness_drop - 1.15 * car.front) * slick)
                        * (1. - dyn_cfg.brake.trail_rotation_gain * trail_transfer).clamp(0.84, 1.)
                },
            ];
            drag += static_load * loss + share.min(0.37) * brush;
            hill[0] += share * 9.80665 * forward.dot(patch.normal);
            hill[1] += share * 9.80665 * right.dot(patch.normal);
        }
        warm.drag += (drag - warm.drag) * 0.17;
        let power = &mut self.power;
        let finished = self.finish.is_some();
        // A reverse idler changes the sign at the differential. The clutch,
        // tyre load and friction limits still apply to every driven wheel.
        let reverse = self.contact.back > 0. && !finished;
        let direction = if reverse { -1. } else { 1. };
        let gas = if finished {
            0.
        } else if reverse {
            self.contact.back * 0.53 * (1. - smooth((ground_speed - 4.1) / 2.2))
        } else {
            // Allow subtle left-foot trail-braking overlap before cutting drive cleanly.
            ask.gas
                * (1. - smooth((ask.brake - 0.08) / dyn_cfg.brake.left_foot_window))
                * if self.stun > 0. { 0.21 } else { 1. }
        };
        let mut brake = if reverse { 0. } else { ask.brake };
        if finished {
            brake = smooth((self.speed - 1.1) / 3.) * 0.52;
        }
        let mut engine = motor.engine;
        // An electrical reserve helps drivers who are behind. Drafting
        // changes the drag force, never the car's speed or position.
        // Give a separated driver more pulling power even on the
        // ordinary pedal. Leave steering and the tyre limits alone.
        let (pedal, jet) = if w.id == 0 {
            (0.626, 1.78)
        } else {
            (0.553, 2.4)
        };
        let reserve = self.tow * pedal;
        let tune = (1. + ask.tempo * 0.091).clamp(0.65, 1.31);
        let output = tune * (1. + reserve);
        engine.torque = engine.torque.map(|q| q * output);
        let mut gears = motor.gears;
        gears.capacity *= output;
        let wake = (1.
            - self.draft * car.slipstream() * if w.id == 0 { 0.047 } else { 0.078 }
            - self.tow * 0.201)
            .max(0.49);
        let mut acceleration = [0.; 2];
        let mut turn = 0.;
        let mut heat = 0.;
        let mut front_align = 0.;
        let mut effects = [0.0_f32; 3];
        // At speed the bluff little bodies shed considerably more
        // energy broadside. The velocity component across the body also
        // exposes the outside wheels to the air.
        let slip_loss = smooth((beta.abs() - 0.15) / 0.31);
        let airspeed = smooth((ground_speed - 26.) / 11.);
        let wind = motor.resistance
            * if self.burn {
                1. + airspeed * (0.283 + 0.49 * slip_loss)
            } else {
                wake * if w.id == 0 { 1. + 0.24 * slip_loss } else { 1. }
            };
        // The extra thrust is a force along the body. Ignition has a fast
        // attack, a sustained chamber pressure and a short tail. It also
        // works in the air. No velocity is awarded for pressing a button.
        let burst = if self.burn {
            let time = self.boost_age;
            (car.jet * 0.271 + car.kick * 0.67 + jet * self.tow) * smooth((time + 0.023) / 0.062)
        } else {
            0.
        };
        // Progressively close the boost valve at the top of fifth.
        // Leave the punch intact up to 132 km/h, then let air resistance
        // and wheel force find a balance below the solver's safety limit.
        let burst = if w.id == 0 {
            burst * (1. - 0.666 * smooth((ground_speed - 36.8) / 5.3))
        } else {
            burst
        };
        power.thrust += (burst - power.thrust) * if burst > power.thrust { 0.452 } else { 0.18 };
        let mut torque = 0.;
        for _ in 0..STEPS {
            let [u, v] = motion.velocity;
            let speed = u.hypot(v);
            let contact_loss = if rolling {
                (warm.drag + ask.rough) * METRE
            } else {
                0.
            } + motor.rolling * 9.80665 * weight.min(1.37);
            let drag = wind * speed + mass * contact_loss / speed.max(0.146);
            // The body sees crosswind at its centre of pressure, behind
            // the mass centre. This weathercocks the car in flight without
            // asking an airborne wheel to change its flight path.
            let arm = s.b * METRE * 0.75;
            let cross = v - motion.yaw_rate * arm;
            let fin = wind
                * speed
                * (0.084
                    + 2.35 * smooth((cross.abs() - u.abs() * 0.44) / 1.41)
                    + if rolling { 0. } else { 2.7 });
            let side = -fin * cross;
            // When drive is pressing a front bumper into a solid and the driver
            // winds on lock, the reaction at the stopped nose lets the
            // powered axle scrub sideways. Allow the driver to pivot out
            // without a three-point turn. Never choose a direction for them.
            let pivot = if w.id == 0 && rolling && !reverse && self.contact.recent > 0. {
                let pressure = gas
                    * smooth((2.9 - ground_speed) / 2.2)
                    * smooth(self.contact.recent / 0.145)
                    * smooth((self.steer.abs() - 0.15) / 0.38);
                let motion_wanted = 3.27 * self.steer;
                motor.body.yaw_inertia
                    * ((motion_wanted - motion.yaw_rate) * 64.).clamp(-68., 68.)
                    * pressure
            } else {
                0.
            };
            let moment = pivot
                - side * arm
                - wind * speed * arm * arm * motion.yaw_rate * (if rolling { 0.55 } else { 6.5 });
            let applied = [
                mass * (hill[0] + METRE * power.thrust) - u * drag,
                mass * hill[1] - v * drag + side,
            ];
            let mut lost = 0_f32;
            let mut locks = [1.; 4];
            for (i, t) in wheels.iter().enumerate() {
                if t.normal <= 0. {
                    continue;
                }
                let rolling = t.velocity(motion.velocity, motion.yaw_rate)[0];
                let slip = (motion.spin[i] * t.radius - rolling) / (rolling.abs() + 0.61);
                if k.powered(i) > 0.04 {
                    lost = lost.max(slip * direction);
                }
                locks[i] = 1.
                    - (1. - dyn_cfg.assist.abs_min_torque)
                        * smooth(
                            (-slip - dyn_cfg.assist.abs_slip_start)
                                / dyn_cfg.assist.abs_slip_span,
                        );
            }
            let cornering_front = car.front * smooth((beta.abs() - 0.15) / 0.18);
            let slip_start = dyn_cfg.assist.tc_slip_start * (1. - 0.52 * cornering_front)
                + d.loose * (1. - car.front) * 0.35;
            let slip_span = dyn_cfg.assist.tc_slip_span * (1. - 0.35 * cornering_front);
            let max_cut = dyn_cfg.assist.tc_max_cut
                + (dyn_cfg.assist.tc_corner_cut - dyn_cfg.assist.tc_max_cut) * cornering_front;
            let cut = smooth((lost - slip_start) / slip_span.max(0.15));
            power.intervention += (cut - power.intervention)
                * if cut > power.intervention {
                    0.28
                } else {
                    0.09
                };
            power.pedal = gas
                * (1. - 0.947 * if reverse { 0. } else { esc })
                * (1. - max_cut * power.intervention);
            let drive = power.shaft.step(
                &engine,
                &gears,
                &wheels,
                motion.spin.map(|spin| spin * direction),
                Pedals {
                    throttle: power.pedal,
                    // Release the clutch as the engine settles into idle.
                    engage: if gas <= 0.001 {
                        smooth((ground_speed - 0.35) / 1.15)
                    } else {
                        1.
                    },
                },
                SUB,
            );
            torque += power.shaft.transmitted * gears.ratios[power.shaft.gear];
            for (i, wheel) in wheels.iter_mut().enumerate() {
                let share = 0.5 * if i < 2 { car.bias } else { 1. - car.bias };
                let stop = mass * car.brake * METRE * share * brake * locks[i];
                let hand = if i >= 2 && rolling {
                    mass * METRE * d.pull
                } else {
                    0.
                };
                let control = if i == outside && !reverse {
                    esc * wheel.normal * wheel.friction * 1.14
                } else {
                    0.
                };
                wheel.torque = [direction * drive[i], wheel.radius * (stop + hand + control)];
            }
            let result = motion.step(motor.body, &wheels, applied, moment, SUB);
            turn += result.turn;
            for (a, value) in acceleration.iter_mut().zip(result.acceleration) {
                *a += value;
            }
            for (i, read) in result.wheels.iter().enumerate() {
                if i < 2 && read.limit > 0. {
                    front_align += (read.aligning.abs() / read.limit).min(1.);
                }
                let t = &mut warm.wheel[i];
                let force = read.force;
                t.forward = force.forward / (mass * METRE);
                t.lateral = force.lateral / (mass * METRE);
                t.capacity = read.limit / (mass * METRE);
                t.used = force.used;
                t.rolling = read.velocity[0] / METRE;
                t.side = read.velocity[1] / METRE;
                t.tread = motion.spin[i] * wheels[i].radius / METRE;
                t.heat = read.heat / (mass * METRE * METRE);
                t.slide = 0.;
                if read.limit > 0. {
                    let slip = t.slip();
                    effects[0] = effects[0].max(smooth((slip - 0.068) / 0.221));
                    effects[1] = effects[1].max(smooth((-slip - 0.063) / 0.24) * brake);
                    t.slide = (1. - force.scale) * smooth((t.side.abs() - 0.42) / 3.48);
                    let lateral = t.used * smooth((t.side.abs() - 0.79) / 4.3);
                    effects[2] = effects[2].max(t.slide.max(lateral));
                    // Loss is already present in the projected force. Record
                    // only the heat lost to transverse slip for assessment.
                    heat += (-t.lateral * t.side).max(0.);
                }
            }
        }
        power.wheel_torque = torque / STEPS as f32;
        power.rev = power.shaft.rpm / engine.redline;
        power.timing = (power.timing + TAU * power.shaft.rpm / 60. * STEP).rem_euclid(TAU * 2.);
        let factor = 1. / (STEPS as f32 * METRE);
        warm.forward_force = acceleration[0] * factor;
        warm.side_force = acceleration[1] * factor;
        warm.yaw_rate = -motion.yaw_rate;
        warm.lateral_slip = motion.lateral_slip;
        warm.slide_drag = heat / (STEPS as f32 * ground_speed.max(2.5));
        let bite_now = (front_align / (2. * STEPS as f32)).clamp(0., 1.);
        warm.front_bite += (bite_now - warm.front_bite) * 0.25;
        power.pull += (warm.forward_force - power.pull) * 0.192;
        power.bite = power
            .bite
            .max((warm.spin - effects[0]).max(0.) * 4.8)
            .min(1.)
            * 0.89;
        warm.ready = true;
        warm.spin += (effects[0] - warm.spin) * 0.24;
        warm.locking += (effects[1] - warm.locking) * 0.29;
        warm.scrub += (effects[2] - warm.scrub) * 0.183;
        if warm.scrub > 0.25 && ground_speed > 6. {
            self.skid = 0.135;
        }
        // Static friction supports a parked toy. The rolling model is
        // dynamic and would otherwise chatter on a near-level tile seam.
        // Leave impacts, downhill rolls and deliberate propulsion intact.
        if rolling
            && weight > 0.19
            && ground_speed < 0.18
            && gas <= 0.001
            && power.thrust < 0.025
            && hill[0].hypot(hill[1]) < 3.1 * weight
        {
            self.speed = 0.;
            self.dx = 0.;
            warm.yaw_rate = 0.;
            warm.lateral_slip = [0.; 4];
            warm.reversed = false;
            for t in &mut warm.wheel {
                t.tread = 0.;
                t.rolling = 0.;
                t.side = 0.;
            }
            return 0.;
        }
        let [u, v] = motion.velocity.map(|x| x / METRE);
        let heading = turn - self.yaw;
        let (sn, cs) = heading.sin_cos();
        let next_along = u * cs - v * sn;
        let next_across = u * sn + v * cs;
        // Integrate in an inertial plane, then rotate both the nose and
        // the momentum into the new road frame. A turn costs nothing by
        // itself. Slip, hill climbing, brakes and drag all cost energy.
        let dx = STEP * 0.5 * (across + next_across);
        let scale = (1. - ask.bend * (self.x + dx * 0.5)).max(0.427);
        let ds = STEP * 0.5 * (along + next_along) / scale;
        let arc = ask.bend * ds;
        let (sin, cos) = arc.sin_cos();
        self.yaw = wrap_angle(arc - heading);
        self.speed = u.hypot(v).min(MAX_SPEED);
        self.dx = (next_across * cos - next_along * sin).clamp(-self.speed, self.speed);
        self.x += dx - 0.5 * arc * ds * scale;
        warm.reversed = next_along * cos + next_across * sin < 0.;
        if brake > 0.2 && self.speed < 0.085 {
            self.speed = 0.;
            self.dx = 0.;
            warm.yaw_rate = 0.;
        }
        ds
    }
}
