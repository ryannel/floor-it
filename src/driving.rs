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
    pub angle: f32,
    pub earned: f32,
    pub caught: u32,
    pub flash: f32,
    trail: f32,
    flick: f32,
    release: f32,
    poised: f32,
    previous_brake: f32,
}
pub struct Steering {
    pub force: f32,
    pub rack: f32,
    pub curvature: f32,
    pub brake: f32,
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
            31. + (1. - self.front) * 4.5 + (21. - self.yaw) * 0.54 - (self.settle - 10.) * 0.24;
        degrees.clamp(26., 42.).to_radians()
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
        PathVelocity::from_cross(self.speed, self.dx)
    }
    pub fn slip_angle(&self) -> f32 {
        -self.yaw - self.velocity().angle
    }
    fn breakaway(&mut self, car: Setup, raw: f32, brake: f32, bend: f32) -> f32 {
        let v = self.speed;
        let leaning = self.steer;
        let ground = self.grounded();
        let angle = self.slip_angle();
        let clean = self.stun <= 0.
            && self.wall <= 0.
            && self.finish.is_none()
            && !self.rubbing
            && self.clean > 0.04;
        let d = &mut self.drift;
        d.flash = (d.flash - STEP).max(0.);
        d.flick = (d.flick - STEP).max(0.);
        if brake >= 0.21 && d.previous_brake < 0.21 && ground && v > 10. && clean {
            d.flick = 0.194;
        }
        d.previous_brake = brake;
        let much = raw.abs() > 0.72 && leaning * bend > 0.011 && v > 16.;
        d.poised = if much && clean && ground {
            d.poised + STEP
        } else {
            0.
        };
        let flick = d.flick > 0. && raw.abs() > 0.32;
        if d.side == 0. && ground && clean && v > 10. && (flick || d.poised > 0.38) {
            d.side = raw.signum();
            d.release = 0.;
            d.trail = 0.;
            d.earned = 0.;
            d.poised = 0.;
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
                d.poised = 0.;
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
            6.1 + car.steer * 0.044
        };
        let gain = 1. - (-response * STEP).exp();
        d.angle += (intended - d.angle) * gain;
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
        let active = smooth(speed / 5.8);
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
        let circling = curve * track_speed / (1. - curve * self.x).clamp(0.65, 1.56);
        // Apply turning effort, then share it between the four contact patches.
        // Centre stick follows the arc underfoot. With the wheel held over,
        // responsibility for following that arc passes to the driver.
        let steer = self.steer;
        let turn_rate = car.authority(speed, stop);
        let ordinary = steer * turn_rate - circling * free;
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
        let stabilise = vel.angle * heading_drag;
        // A broad soft shoulder leads back toward clear ground. It changes
        // the steering torque progressively and never edits position.
        let margin = smooth((self.x.abs() - 8.29) / 5.18);
        let inward = -self.x.signum();
        let recovery = inward * (0.62 + speed * 0.027) - vel.angle * 3.1;
        let relative = if self.stun > 0. {
            -vel.angle * 1.98
        } else {
            (driver - stabilise + guide) * (1. - margin) + recovery * margin
        };
        let relative = self.glance(relative, vel.angle);
        let yaw_rate = (circling + relative).clamp(-2.12, 2.12);
        let force = speed * yaw_rate * active;
        let s = k.spec();
        let lock = car.authority(speed.max(4.), stop).max(0.1);
        let desired = -(circling + driver + guide + margin * (recovery - driver - guide)) / lock;
        let counter = d.angle / s.steer.max(0.1) * 0.86;
        let rack = (desired * (0.86 - 0.48 * d.loose) + counter).clamp(-1., 1.);
        Steering {
            force,
            rack,
            curvature: curve,
            brake: stop,
        }
    }
    pub fn throttle(&self, car: Setup, nominal: f32, gas: f32, brake: f32, rough: f32) -> f32 {
        let v = self.speed;
        let traction = car.pull(v) * 0.466;
        let pedal = gas * (1. - smooth(brake / 0.32));
        let coast = (0.65 + car.coast * 0.295) * smooth(v / 3.5) + v * v * 0.0026;
        let mut cruise = nominal.max(1.);
        if self.stun > 0. {
            cruise *= 0.53;
        }
        let ratio = v / cruise;
        let load = self.tyres.drag * 1.42 + rough;
        let braking = car.brake * brake;
        let resistance = load * smooth(v / 8.) + (ratio - 1.).max(0.) * 4.8;
        let thrust = if self.burn {
            // Taper into the boost instead of entering a second speed band.
            car.jet * 0.695 * (1. - ratio).clamp(0., 1.)
        } else if self.magnet > 0. {
            22. * (1. - ratio.powi(3)).clamp(0., 1.)
        } else {
            traction * (1. - ratio.powi(3)).clamp(-1.3, 1.)
        };
        // Steering a rolling wheel is free here. The real cost is calculated
        // at its loaded contact in traction(), using the direction of travel.
        let drive = pedal * thrust - (1. - pedal) * coast - braking - resistance;
        if self.finish.is_some() {
            ((1.28 - v) * 8.).clamp(-15.21, 3.)
        } else {
            drive.max(-v / STEP)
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
