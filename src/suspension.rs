//! Four tyre contacts under one sprung body. The ground is sampled in the track
//! tangent frame. The body can pitch, roll, heave, land on a single wheel and
//! lift the opposite corner. No input from the render clock enters this solver.
use std::f32::consts::TAU;
#[path = "links.rs"]
mod links;

#[derive(Clone, Copy, Debug)]
pub struct Turn {
    pub axis: [f32; 3],
    pub travel: f32,
    pub start: f32,
    pub end: f32,
}
#[derive(Clone, Copy, Debug)]
pub struct Joint {
    pub name: &'static str,
    pub pivot: [f32; 3],
    pub turns: &'static [Turn],
    pub ratio: f32,
    pub glass: (usize, usize),
}
#[derive(Clone, Copy, Debug)]
pub struct Spec {
    pub id: usize,
    pub f: f32,
    pub b: f32,
    pub x: f32,
    pub r: f32,
    pub rear_ratio: f32,
    pub camber: f32,
    pub h: f32,
    pub up: f32,
    pub drop: f32,
    pub axle: f32,
    pub top: f32,
    pub pin: f32,
    pub steer: f32,
    pub tray: [f32; 4],
    pub steering: [f32; 3],
    pub dials: &'static [[f32; 3]],
    pub grip: f32,
    pub head: [f32; 3],
    pub stop: [f32; 3],
    pub exhaust: &'static [[f32; 3]],
    pub glass: (usize, usize),
    pub bench_glass: (usize, usize),
    pub joints: &'static [Joint],
}
#[path = "garage.rs"]
mod garage;
pub use garage::*;
impl Spec {
    pub fn tandem(self) -> bool {
        self.id == 12
    }
    pub const SPACING: f32 = 0.638;
    pub const PITCH_STOP: f32 = 0.232;
    pub fn bogie(h: [f32; 2]) -> thrum::ride::WalkingBeam {
        thrum::ride::WalkingBeam::fit(Self::SPACING, Self::PITCH_STOP, h)
    }
    pub fn radius(self, i: usize) -> f32 {
        if i < 2 {
            self.r
        } else {
            self.rear_ratio * self.r
        }
    }
    pub fn location(self, corner: usize) -> (f32, f32) {
        (
            if corner % 2 == 0 { -self.x } else { self.x },
            if corner < 2 { self.f } else { self.b },
        )
    }
    pub fn lock(self) -> f32 {
        self.steer.max(0.397)
    }
    pub fn steering_angle(self, i: usize, rack: f32) -> f32 {
        // A skate deck counter-steers both trucks as the deck leans.
        if self.id == 15 {
            return rack.clamp(-1., 1.) * self.lock() * if i < 2 { 1. } else { -1. };
        }
        if i >= 2 {
            return 0.;
        }
        let (x, _) = self.location(i);
        let turn = (rack.clamp(-1., 1.) * self.lock()).tan();
        turn.atan2(1. + x * turn / (self.b - self.f))
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Springs {
    ride: thrum::ride::Ride,
    pub spin: [f32; 4],
    pub rolling: [f32; 4],
    pub piston: [f32; 4],
    /// Spindle tilt before steering, one per axle. Positive = higher right hub.
    pub tilt: [f32; 2],
    /// Left and right walking-beam angles for a tandem rear axle.
    pub rocker: [f32; 2],
    pub rack: f32,
    pub lift: f32,
    pub brake: f32,
    last_speed: f32,
    started: bool,
}
impl std::ops::Deref for Springs {
    type Target = thrum::ride::Ride;
    fn deref(&self) -> &Self::Target {
        &self.ride
    }
}
impl std::ops::DerefMut for Springs {
    fn deref_mut(&mut self) -> &mut Self::Target {
        &mut self.ride
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Road {
    pub heights: [f32; 4],
    pub speed: f32,
    pub rack: f32,
    pub lateral_accel: f32,
    /// Body-axis drive, including thrust, in course lengths per second squared.
    pub longitudinal: Option<f32>,
    pub turn_rate: f32,
    pub braking: f32,
    pub lights: bool,
    pub flying: bool,
    pub touchdown: f32,
    pub firm: bool,
    // A roller stand imposes road speed. On track the tyre solver supplies tread speed.
    pub tread: Option<[f32; 4]>,
    pub tuning: RigScale,
}

pub const GRAVITY: f32 = 44.38;
pub const CADENCE_SCALE: f32 = 0.60;
pub const CG_ARM_SCALE: f32 = 1.26;
pub const DIRECT_TRANSFER: f32 = 0.22;
pub const DIGRESSIVE_KNEE: f32 = 6.2;
pub const DIGRESSIVE_RATIO: f32 = 0.52;

#[derive(Clone, Copy, Debug)]
pub struct RigScale {
    pub cadence: f32,
    pub cg_arm_scale: f32,
    pub direct_transfer: f32,
    pub digressive_knee: f32,
    pub digressive_ratio: f32,
}
impl Default for RigScale {
    fn default() -> Self {
        Self {
            cadence: CADENCE_SCALE,
            cg_arm_scale: CG_ARM_SCALE,
            direct_transfer: DIRECT_TRANSFER,
            digressive_knee: DIGRESSIVE_KNEE,
            digressive_ratio: DIGRESSIVE_RATIO,
        }
    }
}

impl Spec {
    pub fn rig(self, firm: bool) -> thrum::ride::Suspension {
        self.rig_with(firm, RigScale::default())
    }
    pub fn rig_with(self, firm: bool, scale: RigScale) -> thrum::ride::Suspension {
        // Ride frequency, compression and rebound damping ratios, effective mass
        // height, unsprung ratio and front / rear anti-roll stiffness. Die-cast
        // hatches have short stiff springs. The stepside needs axle articulation.
        let [hz, comp, ext, arm, unsprung, front, rear] = [
            [3.68, 0.51, 0.73, 0.265, 0.133, 0.154, 0.104],
            [3.56, 0.54, 0.75, 0.302, 0.163, 0.126, 0.112],
            [3.21, 0.48, 0.65, 0.203, 0.151, 0.078, 0.107],
            [2.40, 0.455, 0.655, 0.392, 0.256, 0.052, 0.033],
            [4.67, 0.62, 0.78, 0.177, 0.118, 0.254, 0.198],
            [2.87, 0.49, 0.695, 0.274, 0.197, 0.104, 0.121],
            // Skipper, Scoops, Orbit, Chomp, Cabbie, Whistle.
            [2.77, 0.469, 0.612, 0.317, 0.234, 0.065, 0.044],
            [2.92, 0.557, 0.717, 0.369, 0.171, 0.144, 0.103],
            [4.51, 0.638, 0.787, 0.154, 0.119, 0.201, 0.175],
            [2.29, 0.427, 0.676, 0.396, 0.247, 0.043, 0.039],
            [3.23, 0.54, 0.732, 0.249, 0.157, 0.181, 0.113],
            [3.34, 0.514, 0.711, 0.336, 0.226, 0.143, 0.144],
            // Five Alarm, Static, Matchstick, Kickflip, Suds, Sunset.
            [3.18, 0.586, 0.749, 0.351, 0.246, 0.123, 0.119],
            [2.95, 0.447, 0.657, 0.281, 0.191, 0.084, 0.049],
            [3.83, 0.483, 0.666, 0.251, 0.173, 0.136, 0.092],
            [4.32, 0.481, 0.617, 0.338, 0.117, 0.037, 0.033],
            [2.89, 0.434, 0.59, 0.274, 0.189, 0.067, 0.059],
            [2.81, 0.517, 0.681, 0.348, 0.171, 0.116, 0.087],
            [3.83, 0.43, 0.604, 0.293, 0.139, 0.112, 0.123],
            [3.49, 0.55, 0.757, 0.22, 0.161, 0.209, 0.161],
        ][self.id];
        let k = if firm { 1.28 } else { 0.87 };
        thrum::ride::Suspension::new(-self.f, self.b, 2. * self.x)
            .travel(self.up, self.drop)
            .weight(GRAVITY, arm * scale.cg_arm_scale, unsprung)
            .springs(hz * k, comp + 0.31 * (k - 1.), ext + 0.16 * (k - 1.))
            .anti_roll(front * k, rear * k)
            .geometry(scale.direct_transfer)
            .digressive(scale.digressive_knee, scale.digressive_ratio)
            .cadence(scale.cadence)
    }
}
impl Springs {
    /// Running lights share the red lenses with the brakes. Releasing
    /// the pedal while the headlights are on leaves a steady red glow.
    pub fn rear_lamp(&self) -> f32 {
        let running = 0.26 * self.lift.clamp(0., 1.);
        running + (1. - running) * self.brake.clamp(0., 1.)
    }

    pub fn height(&self, s: Spec, i: usize) -> f32 {
        let (x, z) = s.location(i);
        self.heave + self.roll * x - self.pitch * z
    }
    pub fn wheel(&self, s: Spec, i: usize) -> f32 {
        s.radius(i) + self.height(s, i) + self.travel[i]
    }
    /// A beam axle follows both hubs. Independent arms keep part of the
    /// body's angle, with less camber gain on the low-slung Tangerine.
    pub fn articulation(&self, d: Spec) -> [f32; 2] {
        let gain = d.camber;
        std::array::from_fn(|a| {
            let slope = self.roll + (self.travel[a * 2 + 1] - self.travel[a * 2]) / (2. * d.x);
            (self.roll + (slope.atan() - self.roll) * gain).clamp(-0.49, 0.49)
        })
    }
    pub fn grip(&self) -> f32 {
        (0.25 * self.load.iter().map(|n| n.sqrt().min(1.34)).sum::<f32>()).min(1.)
    }
    pub fn steer_next(&self, request: f32, dt: f32) -> f32 {
        let delta = request.clamp(-1., 1.) - self.rack;
        let rate = 36.4 - 18.1 * (delta.abs() * 2.).min(1.);
        self.rack + delta * (1. - (-rate * dt).exp())
    }
    pub fn advance(&mut self, s: Spec, r: Road, dt: f32) {
        let accel = if let Some(a) = r.longitudinal {
            a.clamp(-64., 64.)
        } else if self.started {
            ((r.speed - self.last_speed) / dt).clamp(-39., 39.)
        } else {
            0.
        };
        self.rack = self.steer_next(r.rack, dt);
        self.brake += (r.braking.clamp(0., 1.) - self.brake) * (1. - (-32. * dt).exp());
        self.lift = (self.lift + dt * if r.lights { 5.5 } else { -4.1 }).clamp(0., 1.);
        let rig = s.rig_with(r.firm, r.tuning);
        let before = self.travel;
        // Hold the knuckle angle fixed during the contact solve so the
        // rendered tyre and the swept cylinder share the same orientation.
        self.tilt = self.articulation(s);
        if r.flying {
            self.fly(rig, dt)
        } else {
            if r.touchdown > 0. {
                // The ballistic reference frame absorbs the rest of the impact.
                self.land((r.touchdown * 0.39).min(6.7));
            }
            self.step(
                rig,
                r.heights,
                [accel, r.lateral_accel.clamp(-53., 53.)],
                dt,
            );
        }
        if r.tread.is_none() {
            // The roller stand prescribes travel, with no tyre sweep.
            self.tilt = self.articulation(s);
        }
        for (i, was) in before.into_iter().enumerate() {
            let (x, _) = s.location(i);
            self.piston[i] = (self.travel[i] - was) / dt;
            self.rolling[i] = if let Some(tread) = r.tread {
                tread[i]
            } else if r.flying {
                self.rolling[i] * (1. - dt * 0.15)
            } else {
                (r.speed + x * r.turn_rate) / s.steering_angle(i, self.rack).cos().max(0.7)
            };
            self.spin[i] = (self.spin[i] + self.rolling[i] * dt / s.radius(i)).rem_euclid(TAU);
        }
        self.started = true;
        self.last_speed = r.speed;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const DT: f32 = 1. / 120.;
    #[test]
    fn red_lenses_follow_the_lamps_and_brighten_when_braking() {
        for car in TOYS {
            let mut s = Springs::default();
            assert_eq!(s.rear_lamp(), 0.);
            let mut step = |lights, braking| {
                for _ in 0..60 {
                    s.advance(car, Road { lights, braking, ..Road::default() }, DT);
                }
                s.rear_lamp()
            };
            let running = step(true, 0.);
            assert!((0.2..0.35).contains(&running));
            assert!(step(true, 1.) > 0.99);
            assert!((step(true, 0.) - running).abs() < 0.0001);
            assert!(step(false, 1.) > 0.99);
            assert!(step(false, 0.) < 0.0001);
        }
    }

    #[test]
    fn neutral_sits_on_all_four_and_parts_point_the_right_way() {
        for d in TOYS {
            let mut s = Springs::default();
            for _ in 0..480 {
                s.advance(d, Road::default(), DT)
            }
            assert_eq!(s.contacts, 15);
            assert!(s.heave.abs() + s.pitch.abs() + s.roll.abs() < 1e-4);
            assert!(s.grip() > 0.999);
            assert!(d.steering_angle(0, 1.) > d.steering_angle(1, 1.));
            assert_eq!(d.steering_angle(2, 1.), 0.);
        }
    }
    #[test]
    fn a_single_wheel_strike_recovers_then_all_four_extend_and_land() {
        for d in TOYS {
            let mut s = Springs::default();
            for t in 0..720 {
                let flying = (300..358).contains(&t);
                let mut r = Road {
                    speed: 17.,
                    rack: 0.71,
                    turn_rate: 1.,
                    lights: t < 120,
                    flying,
                    touchdown: if t == 358 { 17. } else { 0. },
                    ..Road::default()
                };
                if (30..45).contains(&t) {
                    r.heights[0] = 0.146
                }
                s.advance(d, r, DT);
                for i in 0..4 {
                    assert!((-d.drop..=d.up).contains(&s.travel[i]));
                    if !flying {
                        assert!(s.wheel(d, i) >= r.heights[i] + d.radius(i) - 0.0001);
                    }
                    assert!(s.spin[i].is_finite());
                }
                if t == 36 {
                    assert!(s.roll < -0.007 && s.pitch > 0.003);
                }
                if t == 220 {
                    assert!(s.heave.abs() + s.pitch.abs() + s.roll.abs() < 0.002);
                }
                if t == 353 {
                    assert_eq!(s.contacts, 0);
                    assert_eq!(s.travel, [-d.drop; 4]);
                }
                if t == 360 {
                    assert!(s.heave < -0.01);
                }
            }
            assert_eq!(s.contacts, 15);
            assert!(s.heave.abs() + s.pitch.abs() + s.roll.abs() < 0.001);
            assert_ne!(s.spin[0], s.spin[1]);
            assert_eq!(s.lift, 0.);
        }
    }
}
