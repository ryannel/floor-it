//! Scale the room into SI once. Wheel speeds, shaft speeds, inertia and
//! gearing all refer to the same rolling radii as the authored tires.
use super::{Driver, Kit, STEP, handling};
use crate::{suspension::GRAVITY, track::smooth};
use std::f32::consts::TAU;
use thrum::ride::{Chassis, Drivetrain, Engine, Pedals, RollingWheel, Transmission};

pub const METRE: f32 = 9.80665 / GRAVITY;
pub const STEPS: usize = 4;
pub const SUB: f32 = STEP / STEPS as f32;

/// Powertrain and chassis parameters in SI units, derived once per driver step.
#[derive(Clone, Copy, Debug)]
pub struct Motor {
    pub body: Chassis,
    pub wheel: [RollingWheel; 4],
    pub engine: Engine,
    pub gears: Transmission,
    pub resistance: f32,
    pub rolling: f32,
}

// kg, idle, redline, base pull, first gear redline speed, flywheel run-up,
// shift time, low rev torque fraction, high rev torque fraction, yaw radius.
#[rustfmt::skip]
const TUNE:[[f32;10];20]=[
    [2.41,1250.,7470.,25.7,11.28,0.208,0.113,0.67,0.769,0.489], // Button
    [3.18, 990.,6120.,24.6,10.31,0.248,0.135,0.76,0.799,0.507], // Special Delivery
    [1.73,1480.,8890.,24.2,11.85,0.185,0.102,0.52,0.861,0.479], // Comet
    [3.65, 877.,5820.,26.1,10.93,0.276,0.149,0.81,0.725,0.537], // Grape
    [2.16,1325.,8240.,24.5,12.41,0.181,0.085,0.53,0.899,0.47], // Tangerine
    [2.48,1150.,6890.,24.6,11.3,0.214,0.119,0.69,0.777,0.496], // Top Dog
    [2.93,1025.,6750.,24.9,11.42,0.235,0.141,0.71,0.765,0.528],
    [3.4,1060.,6120.,23.7,10.84,0.249,0.15,0.78,0.797,0.52],
    [1.64,1580.,9620.,22.9,12.6,0.176,0.085,0.49,0.89,0.456],
    [3.93, 824.,5490.,26.8,10.76,0.282,0.15,0.8,0.754,0.557],
    [2.89,1060.,6510.,24.6,10.99,0.209,0.122,0.69,0.77,0.491],
    [3.93, 770.,5420.,24.2,10.3,0.267,0.158,0.77,0.82,0.549],
    [4.23, 740.,5130.,24.5,10.85,0.297,0.149,0.79,0.769,0.57],
    [1.51,1850.,11540.,26.9,11.6,0.137,0.072,0.77,0.781,0.478],
    [2.22,1040.,7190.,27.3,11.1,0.207,0.12,0.58,0.761,0.518],
    [1.44,1420.,8630.,24.6,11.12,0.154,0.086,0.61,0.812,0.454],
    [3.68,1050.,6350.,24.9,10.86,0.224,0.117,0.75,0.739,0.522],
    [3.25, 995.,6350.,24.7,11.3,0.261,0.137,0.716,0.781,0.523],
    [1.64,1150.,6930.,22.8,11.69,0.195,0.111,0.68,0.801,0.514],
    [2.48,1320.,7980.,25.8,11.46,0.17,0.078,0.592,0.853,0.483],
];

impl Kit {
    pub fn motor(self) -> Motor {
        self.geared_for(true)
    }
    // Pillow Fort's floor lets the engine pull longer between changes.
    // Leave room above cruising speed for a pass on the booster.
    pub(super) fn geared_for(self, bedroom: bool) -> Motor {
        let [kg, idle, redline, pull, low, rise, time, bottom, top, yaw] = TUNE[self.model()];
        // Gear speeds at the limiter, in track units per second. Keep
        // the launch character of each toy in the first two ratios.
        let step = (low - 11.) * 0.511;
        let (gearing, terminal, pull) = if bedroom {
            (
                [low + 1.86, 21.97 + step, 31.34, 41.47, 50.9],
                26.9,
                pull * 0.934,
            )
        } else {
            ([low, 17.42 + step, 23.36, 29.8, 42.68], 24.34, pull)
        };
        let dyn_cfg = handling::dynamics();
        let setup = self.setup();
        let spec = self.spec();
        let red = redline * TAU / 60.;
        let radius = spec.r * METRE;
        let width = (spec.b - spec.f) * yaw;
        let body = Chassis {
            mass: kg,
            yaw_inertia: kg
                * METRE
                * METRE
                * (width * width + (0.41 * spec.x).powi(2))
                * dyn_cfg.scale.yaw_inertia_scale,
        };
        let wheel = std::array::from_fn(|i| {
            let (x, z) = spec.location(i);
            let r = spec.radius(i) * METRE;
            let mut w = RollingWheel::new([-z * METRE, x * METRE], r, kg * setup.inertia * r * r);
            w.shoulder = dyn_cfg.tyre.shoulder;
            w.relaxation = dyn_cfg.tyre.relaxation_m;
            w
        });
        let ratio = red * radius / (METRE * gearing[0]);
        let max = kg * (pull * METRE) * radius / ratio;
        let curve = if top > 0.84 {
            // High-revving screamer: builds progressively toward redline.
            [0.30, bottom, 0.80, 0.95, 1.02, top * 1.02]
        } else if bottom >= 0.77 {
            // Torquey low-end bruiser: fat shove off the line and out of tight bends.
            [0.38, bottom * 1.02, 0.91, 1.0, 0.955, top]
        } else {
            // Balanced sport/roadster: punchy mid-range swell.
            [0.34, bottom, 0.885, 1.0, 0.96, top]
        };
        let engine = Engine {
            idle,
            redline,
            inertia: (max * rise / red) * dyn_cfg.scale.flywheel_inertia_scale,
            torque: curve.map(|p| p * max),
            drag: max * (0.106 + setup.coast * 0.012),
            response: (rise * 0.21).clamp(0.025, 0.076),
        };
        // One reduction per driven circumference. A rear wheel can be
        // larger than a front one. Equal ground speed must give a common
        // propshaft speed even on staggered wheels.
        let parts: [f32; 4] = std::array::from_fn(|i| self.powered(i) * spec.radius(i) / spec.r);
        let total = parts.iter().sum::<f32>();
        let pt = dyn_cfg.powertrain;
        let (power_lock, coast_lock) = if setup.front >= 0.99 {
            (pt.fwd_power_lock, pt.fwd_coast_lock)
        } else if setup.front <= 0.01 {
            (pt.rwd_power_lock, pt.rwd_coast_lock)
        } else {
            (pt.awd_power_lock, pt.awd_coast_lock)
        };
        let gears = Transmission {
            ratios: gearing.map(|v| ratio * total * gearing[0] / v),
            driven: parts.map(|p| p / total),
            capacity: max * (1.59 + setup.front * 0.22) * pt.upshift_bite_kick,
            shift_time: time * dyn_cfg.scale.shift_time_scale,
            differential: kg
                * radius
                * radius
                * (if setup.front > 0. && setup.front < 1. {
                    0.36
                } else {
                    0.194
                }),
            power_lock,
            coast_lock,
        };
        let rolling = 0.0111 + 0.00124 * setup.coast;
        // Match the straight-line drag at the design point in fourth.
        // On the road terminal speed is the balance of drag and wheel force.
        let design = (terminal + setup.trim) * METRE;
        let pull =
            engine.at(redline * design / (METRE * gearing[3])) * gears.ratios[3] / (total * radius);
        let resistance = (pull - kg * 9.80665 * rolling) / (design * design);
        Motor {
            body,
            wheel,
            engine,
            gears,
            resistance,
            rolling,
        }
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Power {
    pub shaft: Drivetrain,
    pub pedal: f32,
    pub intervention: f32,
    pub wheel_torque: f32,
    pub rev: f32,
    pub thrust: f32,
    pub bite: f32,
    pub pull: f32,
    pub timing: f32,
}

impl Driver {
    /// Rivals blip and hold their own revs. A player's trigger controls
    /// that engine from idle to the limiter, with the clutch open.
    pub fn stage_motor(&mut self, kit: Kit, seat: usize, seed: u32, left: f32, gas: Option<f32>) {
        let motor = kit.motor();
        let p = &mut self.power;
        let index = (seat * 7 + kit.model() * 3 + (seed as usize % 19) * 11) as f32;
        let phase = 0.5 + 0.5 * (index * 1.79).sin();
        let t = (3.12 - left).max(0.);
        let first = t - 0.16 - 0.66 * phase;
        let second = t - 1.42 - 0.49 * (1. - phase);
        let pulse = |x: f32, len: f32| smooth(x / 0.045) * smooth((len - x) / 0.071);
        let stage = smooth((0.775 + 0.337 * phase - left) / 0.36);
        // Opponents supply a pedal trace, never a shortcut into the
        // engine. Replaying a rival's pedal on a controller is identical.
        let blip = (0.71 + 0.26 * phase) * pulse(first, 0.234 + 0.103 * phase)
            + (0.926 - 0.164 * phase) * pulse(second, 0.29 + 0.103 * phase);
        let aim = (0.812 + 0.151 * phase + 0.034 * (17.18 * t + index).sin()) * stage;
        let foot = gas.unwrap_or_else(|| blip.max(aim)).clamp(0., 1.);
        // A two-step launch limiter. The clutch is open, so a held
        // key would otherwise pin the crank against redline for the
        // entire count. Build boost-independent launch RPM under the
        // driver's foot, with a higher limit at the last light.
        let idle = motor.engine.idle / motor.engine.redline;
        let load = smooth((2.61 - left) / 1.89);
        let ceiling = 0.433
            + 0.202 * load
            + 0.032 * phase
            + 0.034 * (t * (13.72 + phase * 2.08) + index).sin();
        let desired = idle + (ceiling - idle) * foot.powf(0.82);
        let margin = desired - p.rev.max(idle);
        let limit = (0.095 + 5.4 * margin).clamp(0., 1.);
        p.pedal = foot;
        let opening = foot.min(limit);
        for _ in 0..STEPS {
            p.shaft.step(
                &motor.engine,
                &motor.gears,
                &motor.wheel,
                [0.; 4],
                Pedals {
                    throttle: opening,
                    engage: 0.,
                },
                SUB,
            );
        }
        p.rev = p.shaft.rpm / motor.engine.redline;
        p.timing = (p.timing + TAU * p.shaft.rpm / 60. * STEP).rem_euclid(TAU * 2.);
    }
}
