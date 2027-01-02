//! A sliding car has two directions, where its wheels are carrying it and where its
//! nose is pointing. The difference drives rear grip, opposite lock and tyre marks.
//! Everything here is driven from the pad, even in a race with computer opponents.
use super::{Driver, Kit, STEP, handling::{self, Setup}};
use crate::track::smooth;
use thrum::ride::PathVelocity;

#[derive(Clone, Copy, Debug, Default)]
pub struct Drift {
    /// Signed side of the current slide, positive right.
    pub side: f32,
    /// Rear breakaway (zero to one), retained while the tyres hook up.
    pub loose: f32,
    pub pull: f32,
    pub angle: f32,
    pub earned: f32,
    pub caught: u32,
    pub flash: f32,
    trail: f32,
    flick: f32,
    release: f32,
    previous_brake: f32,
}
pub struct Steering {
    pub rack: f32,
    pub curvature: f32,
    pub brake: f32,
}
pub(super) fn wrap_angle(x: f32) -> f32 {
    use std::f32::consts::{PI, TAU};
    if x.abs() <= PI {
        x
    } else {
        (x + PI).rem_euclid(TAU) - PI
    }
}
const CENTRE: f32 = 0.11;
impl super::Race {
    /// Thrum has already filtered stick drift. Roll gently into the
    /// existing rack curve without asking for another push at centre.
    /// The two curves meet with the same slope at twice CENTRE.
    pub fn pad_x(&self, x: f32) -> f32 {
        if self.course < 3 && matches!(self.stage, super::Phase::Grid | super::Phase::Run) {
            if x.abs() < 2. * CENTRE && x != 0. {
                return x.signum() * (CENTRE + x * x / (4. * CENTRE));
            }
        } else if x.abs() <= 0.05 {
            return 0.;
        }
        x.clamp(-1., 1.)
    }
}

pub fn stick(raw: f32) -> f32 {
    let t = ((raw.abs() - CENTRE) / (1. - CENTRE)).clamp(0., 1.);
    raw.signum() * t * (0.48 + 0.52 * t)
}
pub fn thumb(wheel: f32) -> f32 {
    let t = ((0.48f32.powi(2) + 2.08 * wheel.abs().min(1.)).sqrt() - 0.48) / 1.04;
    if t < 0.01 {
        0.
    } else {
        wheel.signum() * (CENTRE + (1. - CENTRE) * t)
    }
}
impl Setup {
    // Tall, short and lightly damped toys will hang farther out. Driven front
    // wheels pull themselves straight when the driver goes back on the gas.
    fn slide(self) -> f32 {
        let degrees =
            25. + (1. - self.front) * 1.8 + (21. - self.yaw) * 0.24 - (self.settle - 10.) * 0.16;
        degrees.clamp(23., 28.).to_radians()
    }
    fn steering_time(self) -> f32 {
        0.042 + 0.038 * ((32. - self.steer) / 22.).clamp(0., 1.)
    }
    pub fn authority(self, speed: f32, brake: f32) -> f32 {
        let lock = (self.turn / 12.49) * self.swing(speed, brake);
        // Cap the yaw rate on a fast straight. Full lock still has a smaller
        // turning circle at low speed. Pedal kick on a brake tap is separate.
        speed * lock * 0.116 / (1. + (speed / 18.4).powi(2)).sqrt()
    }
}

impl Driver {
    // On/off keys need a useful interval between a lane correction and
    // full lock. The rack still governs return, so changing direction is
    // responsive without reversing a digital velocity.
    pub fn steering_input(&mut self, raw: f32, digital: bool) -> f32 {
        if !digital || raw.abs() < 0.5 {
            self.key_time = 0.;
            return raw.clamp(-1., 1.);
        }
        let dir = raw.signum();
        self.key_time = dir * ((self.key_time * dir).max(0.) + STEP).min(1.);
        let precision = smooth((self.speed - 6.) / 14.);
        let start = 0.75 - 0.226 * precision;
        let lock = smooth(self.key_time.abs() / (0.25 + 0.485 * precision));
        dir * (start + (1. - start) * lock)
    }
    pub fn velocity(&self) -> PathVelocity {
        let mut v = PathVelocity::from_cross(self.speed, self.dx);
        if self.tyres.reversed && self.speed > 0.01 {
            v.angle = std::f32::consts::PI.copysign(self.dx) - v.angle;
        }
        v
    }
    pub fn slip_angle(&self) -> f32 {
        wrap_angle(-self.yaw - self.velocity().angle)
    }
    fn breakaway(&mut self, car: Setup, raw: f32, brake: f32, bend: f32) -> f32 {
        let v = self.speed;
        let ground = self.grounded();
        let angle = self.slip_angle();
        let clean = self.stun <= 0.
            && self.wall <= 0.
            && self.finish.is_none()
            && !self.rubbing
            // Skimming the dusty edge on the way out of a bend costs
            // grip, but doesn't void a slide. A collision still does.
            && (self.clean > 0.04 || (self.drift.side != 0. && self.x.abs() < 10.1));
        let dyn_cfg = handling::dynamics();
        let d = &mut self.drift;
        d.flash = (d.flash - STEP).max(0.);
        d.flick = (d.flick - STEP).max(0.);
        if brake >= dyn_cfg.brake.drift_tap_threshold
            && d.previous_brake < dyn_cfg.brake.drift_tap_threshold
            && ground
            && v > 10.
            && clean
        {
            d.flick = 0.194;
        }
        d.previous_brake = brake;
        // A held steering input is an ordinary corner. Break the rear
        // away only on a deliberate brake-and-turn, not a lane change.
        let flick = d.flick > 0. && raw.abs() > 0.32;
        if d.side == 0. && ground && clean && v > 10. && flick {
            d.side = raw.signum();
            d.release = 0.;
            d.trail = 0.;
            d.earned = 0.;
        }
        let mut prize = 0.;
        if d.side != 0. {
            d.trail += STEP;
            let turn = raw * d.side;
            d.release = if turn > 0.23 { 0. } else { d.release + STEP };
            if ground && clean && angle * d.side > 0.255 && self.tyres.side_force * d.side > 3.5 {
                // A drift earns its refill from the portion of the arc actually
                // driven sideways. Swerving on a straight cannot farm charge.
                d.earned += STEP * smooth((bend * d.side - 0.006) / 0.013);
            }
            if turn < -0.16 || d.release > 0.123 || v < 8. || !clean || self.air > 0.22 {
                if clean && ground && v > 10. && d.earned > 0.60 {
                    d.caught += 1;
                    d.flash = 0.51;
                    prize = 0.117 + 0.249 * smooth((d.earned - 0.60) / 1.68);
                }
                d.side = 0.;
                d.flick = 0.;
            }
        }
        let intended = if d.side != 0. {
            d.side * car.slide() * (0.867 + 0.138 * raw.abs())
        } else {
            0.
        };
        let response = if d.side == 0. {
            7.8 + car.front * 2.7
        } else {
            6.45 + car.steer * 0.044
        };
        let gain = 1. - (-response * STEP).exp();
        d.angle += (intended - d.angle) * gain;
        // A short parking-brake pull takes load off the rear contact
        // patches. Countersteer below can only act through the front tyres.
        d.pull = if d.side != 0. {
            dyn_cfg.brake.drift_handbrake_pull * (1. - smooth((d.trail - 0.071) / 0.121))
        } else {
            0.
        };
        d.loose += ((d.side.abs()) - d.loose) * gain;
        // A brief tap lets the rear go. A sustained squeeze always stops.
        let brake_scale = if d.side == 0. {
            1.
        } else {
            0.26 + 0.74 * smooth((d.trail - 0.14) / 0.20)
        };
        if prize > 0. {
            self.charge(prize);
        }
        brake * brake_scale
    }
    pub fn steer_car(&mut self, k: Kit, raw: f32, brake: f32, bend: f32) -> Steering {
        let dyn_cfg = handling::dynamics();
        let car = k.setup();
        let speed = self.speed;
        let active = smooth((speed - 1.) / 5.8);
        let turn = stick(raw);
        let centring = turn * self.steer <= 0. || turn.abs() < self.steer.abs();
        let speed_load =
            1. + (dyn_cfg.scale.steering_weight_scale - 1.) * smooth((speed - 7.) / 19.);
        let unwind = if centring { 2.1 * speed_load } else { 1. };
        let tau = car.steering_time() * if centring { 1. } else { speed_load };
        let input = (turn - self.steer) * (1. - (-unwind * STEP / tau).exp());
        let rate = if centring { 14.5 } else { 7.1 / speed_load.sqrt() };
        self.steer += input.clamp(-rate * STEP, rate * STEP);
        let stop = self.breakaway(*car, raw, brake, bend);
        let d = self.drift;
        let curve = if self.shortcut { 0. } else { bend };
        // The stick commands the car's rate of turn in the room. A
        // released wheel asks for straight travel, even on a bend. Neither
        // the route, the distance to an edge nor the next gate can turn it.
        let steer = self.steer;
        let mut front_mu = 0.;
        let mut front_count = 0.;
        for patch in &self.ground[..2] {
            if patch.material != super::road::Surface::Air {
                front_mu += patch.material.tyre(k).0;
                front_count += 1.;
            }
        }
        let surface_mu = if front_count > 0. {
            (front_mu / front_count).clamp(0.45, 1.08)
        } else {
            1.
        };
        let mu_scale = (1. - dyn_cfg.steer.surface_grip_influence)
            + dyn_cfg.steer.surface_grip_influence * surface_mu;
        let front_transfer =
            (-self.tyres.forward_force / crate::suspension::GRAVITY).clamp(0., 0.55);
        let tuck = 1. + dyn_cfg.steer.lift_tuck_gain * front_transfer;
        let slew = car.authority(speed, stop) * mu_scale * tuck;
        let ordinary = steer * slew * (1. - 0.162 * smooth((speed - 19.) / 17.));
        // Once the rear steps out, steering describes a radius instead of
        // asking for a fixed spin rate while speed bleeds off. The tyres
        // still have to supply every degree of that turn. A held key can
        // trace a long bend. Pulling harder on the brake tightens it.
        let reach = steer.signum() * (1. - (1. - steer.abs()).powf(2.4));
        // Front drive pulls through the front patch. Rear drive already
        // has the turning moment of throttle through the rear tyres.
        let curvature =
            (0.0186 + 0.0136 * car.front + 0.024 * stop + 0.0105 * smooth((speed - 21.) / 10.))
                * (car.turn / 12.49).sqrt();
        let slide = reach * speed * curvature;
        let raw_rate = ordinary + (slide - ordinary) * d.loose;
        let request = if self.stun > 0. { 0. } else { raw_rate };
        // Contact normals can deflect the steering as a tyre rubs a real rail.
        let request = self.glance(request, self.velocity().angle);
        let spec = k.spec();
        let kinematic = (spec.b - spec.f) / speed.max(5.4);
        let limit = (2.25f32).min(43.6 / speed.max(4.));
        let want = request.clamp(-limit, limit);
        let yaw = -self.tyres.yaw_rate;
        let slip = self.slip_angle();
        let right = self.tyres.side_force;
        let target = want * speed;
        // Front/rear slip compliances for a small steering input. At speed
        // the front tyres need a little more angle as load transfers.
        let stiffness = crate::suspension::GRAVITY * dyn_cfg.tyre.grip_scale * car.grip;
        let rear = target / (dyn_cfg.tyre.rear_stiffness * stiffness) - want * spec.b / speed.max(5.4);
        let front = target / (dyn_cfg.tyre.front_stiffness * stiffness);
        let steady = (kinematic * want).atan() + front - target / (dyn_cfg.tyre.rear_stiffness * stiffness);
        let error = want - yaw;
        let catch = (rear - slip) * (0.28 + 0.155 * smooth(slip.abs() / 0.24));
        let lock = spec.lock();
        let ordinary = steady + 0.045 * error + catch + (target - right) * 0.00057;
        // Work from the velocity of the front contact. A driver unwinding
        // the wheel asks the countersteer assist to settle the car. Aiming
        // the rack never imposes a chassis or travel angle.
        let entering = (-slip + yaw * (-spec.f) / speed.max(5.4)).clamp(-0.81, 0.81);
        let angle = (d.angle * 1.068).clamp(-lock - 0.18, lock + 0.18);
        let inertial = (spec.b - spec.f) * 0.28;
        let outer = self.tyres.wheel;
        let at_front = outer[0].forward + outer[1].forward;
        let at_rear = outer[2].lateral + outer[3].lateral;
        let load = (outer[0].capacity + outer[1].capacity).max(17.);
        let baseline =
            (-spec.b * at_rear / spec.f + 0.258 * at_front * d.side) / (load * dyn_cfg.tyre.front_stiffness);
        let align_damp = dyn_cfg.steer.self_align_gain * (1. - self.tyres.front_bite) * d.loose;
        let expected = baseline
            + (angle - slip) * 0.733
            + error * (0.098 + 0.023 * inertial)
            + (0.049 - 0.023 * d.loose + 0.03 * align_damp) * (right / speed.max(4.) - yaw);
        let opposite = entering + expected;
        let help = (d.loose.max(smooth((slip.abs() - 0.047) / 0.125))
            * dyn_cfg.assist.countersteer_blend)
            .clamp(0., 1.);
        let delta = ordinary + (opposite - ordinary) * help;
        let through = if spec.id == 15 {
            0.51 + 0.49 * help
        } else {
            1.
        };
        let moving = -delta * through / lock.max(0.01);
        // At walking speed a tyre pressed into a real kerb cannot take
        // full inward lock. Let the steering stop at the contact tangent.
        // Pulling away from the contact always gets the full rack back.
        let mut slow = -steer * car.swing(speed, brake);
        let c = self.contact;
        if active < 1. && c.side > 0. && (self.climbing || self.shortcut) {
            let at_rail = -(c.tangent + self.yaw).clamp(-lock, lock) / lock;
            if (at_rail - slow) * c.normal > 0. {
                slow += (at_rail - slow) * smooth(c.side / 0.18);
            }
        }
        let rack = if c.back > 0. {
            -steer
        } else {
            (slow + (moving - slow) * active).clamp(-1., 1.)
        };
        Steering {
            rack,
            curvature: curve,
            brake: stop,
        }
    }
}
/// Filter the powertrain and body motion at the same rate as the tyres.
#[derive(Clone, Copy, Debug, Default)]
pub struct Follow {
    pub rig: super::chase::Boom,
    pub speed: f32,
    pub thrust: f32,
    pub side: f32,
    pub arc: f32,
    pub loose: f32,
    pub offset: f32,
    pub ready: bool,
}
impl Driver {
    pub fn follow(&mut self, old: &Driver, w: &crate::track::Track) {
        if w.id == 0 {
            let mut rig = old.follow.rig;
            rig.advance(w, old, self);
            self.follow.rig = rig;
        }
        let curve = w.bend(self.d + 5.);
        let response = |hz: f32| 1. - (-hz * STEP).exp();
        let delta = ((self.speed - old.speed) / STEP).clamp(-25., 21.);
        let mount = &mut self.follow;
        if !mount.ready {
            mount.speed = old.speed;
            mount.ready = true;
        }
        mount.speed += (self.speed - mount.speed) * response(6.7);
        mount.thrust += (delta - mount.thrust) * response(7.5);
        mount.side += (self.dx.clamp(-11., 11.) - mount.side) * response(6.4);
        mount.arc += ((curve * self.speed).clamp(-1.35, 1.35) - mount.arc) * response(6.5);
        mount.loose += (self.drift.angle - mount.loose) * response(8.7);
        // Keep the car on screen when the rubber skirts meet.
        mount.offset = ((mount.offset + old.x - self.x) * (-14. * STEP).exp()).clamp(-1.1, 1.1);
    }
}
