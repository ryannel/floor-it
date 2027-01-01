//! A sliding car has two directions, where its wheels are carrying it and where its
//! nose is pointing. The difference drives rear grip, opposite lock and tyre marks.
//! Everything here is driven from the pad, even in a race with computer opponents.
use super::{Driver, Kit, STEP, handling::Setup};
use crate::track::{MOON, Track, smooth};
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
pub fn stick(raw: f32) -> f32 {
    let t = ((raw.abs() - 0.11) / 0.89).clamp(0., 1.);
    raw.signum() * t * (0.48 + 0.52 * t)
}
pub fn thumb(wheel: f32) -> f32 {
    let t = ((0.48f32.powi(2) + 2.08 * wheel.abs().min(1.)).sqrt() - 0.48) / 1.04;
    if t < 0.01 {
        0.
    } else {
        wheel.signum() * (0.11 + 0.89 * t)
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
        0.068 + 0.062 * ((32. - self.steer) / 22.).clamp(0., 1.)
    }
    fn authority(self, speed: f32, brake: f32) -> f32 {
        let lock = (self.turn / 12.49) * self.swing(speed, brake);
        // Cap the yaw rate on a fast straight. Full lock still has a smaller
        // turning circle at low speed. Pedal kick on a brake tap is separate.
        speed * lock * 0.116 / (1. + (speed / 18.4).powi(2)).sqrt()
    }
}

impl Driver {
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
        let d = &mut self.drift;
        d.flash = (d.flash - STEP).max(0.);
        d.flick = (d.flick - STEP).max(0.);
        if brake >= 0.36 && d.previous_brake < 0.36 && ground && v > 10. && clean {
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
            if turn < -0.16
                || d.release > 0.083
                || v < 8.
                || !clean
                || self.air > 0.22
                || (d.trail > 1.1 && bend * d.side < -0.011)
            {
                if clean && ground && v > 10. && d.earned > 0.60 {
                    d.caught += 1;
                    d.flash = 0.51;
                    prize = 0.056 + 0.172 * smooth((d.earned - 0.60) / 1.68);
                }
                d.side = 0.;
                d.flick = 0.;
            }
        }
        let intended = if d.side != 0. {
            d.side * car.slide() * (0.85 + 0.22 * raw.abs())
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
            16.8 * (1. - smooth((d.trail - 0.071) / 0.121))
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
    pub fn steer_car(&mut self, w: &Track, k: Kit, raw: f32, brake: f32, bend: f32) -> Steering {
        let car = k.setup();
        let speed = self.speed;
        let active = smooth((speed - 1.) / 5.8);
        let turn = stick(raw);
        let unwind = if turn * self.steer < 0. || turn.abs() < self.steer.abs() {
            1.38
        } else {
            1.
        };
        let input = (turn - self.steer) * (1. - (-unwind * STEP / car.steering_time()).exp());
        self.steer += input.clamp(-6.48 * STEP, 6.48 * STEP);
        let stop = self.breakaway(*car, raw, brake, bend);
        let vel = self.velocity();
        let damp = (car.settle * 0.132 + 1.23).clamp(2.07, 3.54);
        let free = smooth((self.steer.abs() - 0.021) / 0.58);
        let release = 1. - smooth((self.steer.abs() - 0.012) / 0.26);
        let d = self.drift;
        let track_speed = vel.components()[0];
        let curve = if self.shortcut { 0. } else { bend };
        let ahead = if self.shortcut {
            0.
        } else {
            w.bend(self.d + speed * 0.128)
        };
        let anticipation = curve + (ahead - curve) * 0.855;
        let circling = anticipation * track_speed / (1. - curve * self.x).clamp(0.65, 1.56);
        // The assist has exactly one actuator, the steering rack.
        let steer = self.steer;
        let turn_rate = car.authority(speed, stop);
        let ordinary = steer * turn_rate * (0.96 - 0.23 * smooth((speed - 19.) / 17.))
            - circling * free * 0.32;
        let along = d.side * curve;
        // During a slide you can modulate the turn without chasing the tail
        // with opposite lock. A little over half travel follows the bend.
        let follow = smooth((along - 0.003) / 0.014);
        let slide = (steer - d.side * 0.434 * follow) * turn_rate * 0.68;
        let driver = ordinary + (slide - ordinary) * d.loose;
        let heading_drag = (damp + 1.87 * release) * (1. - 0.23 * d.loose);
        let mut target = if self.route != 0 {
            self.route as f32 * 3.64
        } else {
            0.
        };
        let s = w.wrap(self.d);
        // Look along the next second of travel. Splitters and the two
        // physical lips of a ramp are the only places to bias a neutral
        // rack. It never takes a route away from a deliberate turn.
        let mut attention = if self.route != 0 { 1. } else { 0. };
        let predicted = self.x + self.dx * 0.20;
        if self.route == 0 {
            let time = |gate: f32| (gate - s) / speed.max(9.);
            for gate in [w.fork, if w.id == 0 { MOON[0] } else { w.fork }] {
                let t = time(gate);
                if (0.0..1.37).contains(&t) {
                    attention = smooth((1.37 - t) / 0.8);
                    let side = if predicted.abs() < 0.08 && raw.abs() > 0.14 {
                        raw.signum()
                    } else {
                        predicted.signum()
                    };
                    target = 3.44 * side;
                }
            }
            for jump in w.jumps {
                let t = time(jump.lip - jump.ramp);
                if (-0.17..1.03).contains(&t) {
                    let dist = predicted - jump.x;
                    attention = smooth((1.03 - t) / 0.72);
                    target = if dist.abs() < jump.half {
                        0.85 * jump.x
                    } else {
                        jump.x + dist.signum() * (jump.half + 2.18)
                    };
                }
            }
        }
        let error = target - self.x;
        let on_line = 2.23 - 1.91 * attention;
        let recover = error.signum() * (error.abs() - on_line).clamp(0., 6.44);
        let guide =
            recover * (if k.auto { 0.259 } else { 0.194 }) * (1. + attention * 0.54) * release;
        let push = if self.steer * vel.angle > 0. {
            free
        } else {
            0.
        };
        let stabilise = vel.angle * heading_drag * (1. - 0.38 * push * (1. - d.loose));
        // A broad soft shoulder leads back toward clear ground. It changes
        // the steering torque progressively and never edits position.
        let outward = (self.dx * self.x.signum()).max(0.);
        let margin = smooth((self.x.abs() + outward * 0.36 - 8.55) / 4.59);
        let inward = -self.x.signum();
        let recovery = inward * (0.62 + speed * 0.027) - vel.angle * 3.1;
        let relative = if self.stun > 0. {
            -vel.angle * 1.98
        } else {
            (driver - stabilise + guide) * (1. - margin) + recovery * margin
        };
        let relative = self.glance(relative, vel.angle);
        let spec = k.spec();
        let kinematic = (spec.b - spec.f) / speed.max(5.4);
        let limit = (2.25f32).min(43.6 / speed.max(4.));
        let want = (circling + relative).clamp(-limit, limit);
        let yaw = -self.tyres.yaw_rate;
        let slip = self.slip_angle();
        let right = self.tyres.side_force;
        let target = want * speed;
        // Front/rear slip compliances for a small steering input. At speed
        // the front tyres need a little more angle as load transfers.
        let stiffness = crate::suspension::GRAVITY * 0.714 * car.grip;
        let rear = target / (10.64 * stiffness) - want * spec.b / speed.max(5.4);
        let front = target / (8.26 * stiffness);
        let steady = (kinematic * want).atan() + front - target / (10.64 * stiffness);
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
        let baseline = (-spec.b * at_rear / spec.f + 0.258 * at_front * d.side) / (load * 8.26);
        let expected = baseline
            + (angle - slip) * 0.733
            + error * (0.098 + 0.023 * inertial)
            + (0.049 - 0.023 * d.loose) * (right / speed.max(4.) - yaw);
        let opposite = entering + expected;
        let help = d.loose.max(smooth((slip.abs() - 0.047) / 0.125));
        let delta = ordinary + (opposite - ordinary) * help;
        let through = if spec.id == 15 {
            0.51 + 0.49 * help
        } else {
            1.
        };
        let moving = -delta * through / lock.max(0.01);
        let slow = -steer * car.swing(speed, brake);
        let rack = (slow + (moving - slow) * active).clamp(-1., 1.);
        Steering {
            rack,
            curvature: curve,
            brake: stop,
        }
    }
}
/// A springy chase mount in the track frame. High frequency impulses still
/// reach the suspension and controller. The horizon follows the corner.
#[derive(Clone, Copy, Debug, Default)]
pub struct Follow {
    pub speed: f32,
    pub thrust: f32,
    pub side: f32,
    pub arc: f32,
    pub loose: f32,
    pub offset: f32,
    pub ready: bool,
}
impl Driver {
    pub fn follow(&mut self, old: &Driver, curve: f32) {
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
