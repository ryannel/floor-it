//! Physical setup and the racing line a toy likes. Drivers, test rigs and pads all
//! use this path. Nothing here knows whether a human or an opponent is driving.
use super::{Driver, Kit};
use crate::track::smooth;

/// Layer 1: Full-size hero-car mass, inertia, and modal cadence.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct ScaleTuning {
    /// 2-DOF sprung-body modal heave/pitch/roll cadence multiplier (`~1.2–2.4 Hz` band).
    pub cadence: f32,
    /// Full-size polar yaw moment of inertia multiplier.
    pub yaw_inertia_scale: f32,
    /// Engine rotational flywheel inertia multiplier.
    pub flywheel_inertia_scale: f32,
    /// Gearbox shift duration multiplier.
    pub shift_time_scale: f32,
    /// High-speed power-steering rack weight multiplier (`1.0` at parking speeds).
    pub steering_weight_scale: f32,
    /// Chase-camera mass lag multiplier (`> 1.0` lets the heavy body lean/dive/squat in frame).
    pub camera_mass_lag: f32,
}

/// Layer 2: Tunable tyre contact-patch feel shared across all twenty cars.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct TyreTuning {
    /// Global multiplier on each car's base friction coefficient.
    pub grip_scale: f32,
    /// Power-law load sensitivity exponent (`mu ~ load^-exp`).
    pub load_sensitivity: f32,
    /// Rounded Pacejka-style peak shoulder width in `0..=1`.
    pub shoulder: f32,
    /// Lateral carcass relaxation length in SI metres.
    pub relaxation_m: f32,
    /// Longitudinal slip stiffness (normalized by peak force).
    pub long_stiffness: f32,
    /// Front cornering stiffness (per radian, normalized by peak force).
    pub front_stiffness: f32,
    /// Rear cornering stiffness (per radian, normalized by peak force).
    pub rear_stiffness: f32,
    /// Progressive rear grip reduction during deep intentional slides.
    pub slide_rear_grip_drop: f32,
    /// Rear cornering stiffness reduction during deep intentional slides.
    pub slide_rear_stiffness_drop: f32,
    /// Speed-squared aerodynamic downforce fraction at 36 course units/s.
    pub aero_downforce: f32,
}

/// Layer 2: Tunable suspension weight-transfer and road-connection feel.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct SuspensionTuning {
    /// Multiplier on each car's effective CG arm for visible dive, squat, and roll.
    pub cg_arm_scale: f32,
    /// Fraction of load transfer routed instantaneously through links (anti-dive / roll centre).
    pub direct_transfer: f32,
    /// Damper piston velocity knee (course units/s) where high-speed blow-off begins.
    pub digressive_knee: f32,
    /// High-speed damping slope multiplier above `digressive_knee`.
    pub digressive_ratio: f32,
    /// Per-step blend rate tracking `Ride`'s solved wheel loads into the tyre solver.
    pub load_filter: f32,
    /// Amplitude multiplier for spatial surface micro-undulations.
    pub micro_texture_scale: f32,
}

/// Layer 2: Tunable 1.5-way torque-sensing differential and clutch feel.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PowertrainTuning {
    /// 1.5-way torque-sensing LSD locking fraction under power / coast by drive layout.
    pub fwd_power_lock: f32,
    pub fwd_coast_lock: f32,
    pub rwd_power_lock: f32,
    pub rwd_coast_lock: f32,
    pub awd_power_lock: f32,
    pub awd_coast_lock: f32,
    /// Clutch capacity multiplier for crisp upshift torque bite.
    pub upshift_bite_kick: f32,
}

/// Layer 2: Tunable trail-braking and handbrake/drift-initiation balance.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BrakeTuning {
    /// Brake overlap window allowing smooth left-foot trail-braking with light throttle.
    pub left_foot_window: f32,
    /// Extra front bite / rear lightness balance factor under trail braking & lift-off.
    pub trail_rotation_gain: f32,
    /// Brake pedal threshold for initiating a turn-and-tap drift.
    pub drift_tap_threshold: f32,
    /// Rear parking-brake pull (course accel units) during drift initiation.
    pub drift_handbrake_pull: f32,
}

/// Layer 2: Tunable steering surface feedback and lift-off tuck.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct SteerTuning {
    /// How strongly front-axle surface friction scales turn authority (`0..=1`).
    pub surface_grip_influence: f32,
    /// Pneumatic-trail caster self-alignment gain when unwinding out of a slide.
    pub self_align_gain: f32,
    /// Extra turn-in authority under longitudinal forward weight transfer (lift/trail brake).
    pub lift_tuck_gain: f32,
}

/// Layer 3: Couch guardrails decoupled cleanly from mechanical physics.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct AssistTuning {
    /// Driven-wheel slip ratio where soft traction control starts trimming torque.
    pub tc_slip_start: f32,
    /// Slip span over which soft traction control ramps to `tc_max_cut`.
    pub tc_slip_span: f32,
    /// Straight-line / RWD throttle cut ceiling (keeps launch wheelspin & throttle-steer alive).
    pub tc_max_cut: f32,
    /// Cornering FWD throttle cut ceiling preventing front-axle power understeer.
    pub tc_corner_cut: f32,
    /// Negative slip ratio where threshold ABS starts modulating brake pressure.
    pub abs_slip_start: f32,
    /// Slip span over which threshold ABS modulates down to `abs_min_torque`.
    pub abs_slip_span: f32,
    /// Residual brake torque fraction under full ABS modulation (`1.0` disables ABS).
    pub abs_min_torque: f32,
    /// Multiplier (`0.0..=1.2`) on automatic slide countersteer / slip-catch rack blend.
    pub countersteer_blend: f32,
    /// Slip angle (rad) above which gentle spin-catch ESC intervenes.
    pub spin_catch_angle: f32,
    /// Overall strength (`0.0..=1.0`) of spin-catch ESC brake & throttle trim.
    pub esc_strength: f32,
}

/// Three-layer tunable hub for Floor It's full-size hero-car driving dynamics.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Dynamics {
    pub scale: ScaleTuning,
    pub tyre: TyreTuning,
    pub suspension: SuspensionTuning,
    pub powertrain: PowertrainTuning,
    pub brake: BrakeTuning,
    pub steer: SteerTuning,
    pub assist: AssistTuning,
}

/// Default full-size simcade preset (heavy hero-car physics + subtle couch guardrails).
pub const FULL_SIZE_SIMCADE: Dynamics = Dynamics {
    scale: ScaleTuning {
        cadence: crate::suspension::CADENCE_SCALE,
        yaw_inertia_scale: 1.12,
        flywheel_inertia_scale: 1.12,
        shift_time_scale: 1.12,
        steering_weight_scale: 1.24,
        camera_mass_lag: 1.28,
    },
    tyre: TyreTuning {
        grip_scale: 0.725,
        load_sensitivity: 0.13,
        shoulder: 0.18,
        relaxation_m: 0.14,
        long_stiffness: 11.8,
        front_stiffness: 8.35,
        rear_stiffness: 10.64,
        slide_rear_grip_drop: 0.625,
        slide_rear_stiffness_drop: 9.43,
        aero_downforce: 0.19,
    },
    suspension: SuspensionTuning {
        cg_arm_scale: crate::suspension::CG_ARM_SCALE,
        direct_transfer: crate::suspension::DIRECT_TRANSFER,
        digressive_knee: crate::suspension::DIGRESSIVE_KNEE,
        digressive_ratio: crate::suspension::DIGRESSIVE_RATIO,
        load_filter: 0.58,
        micro_texture_scale: 1.0,
    },
    powertrain: PowertrainTuning {
        fwd_power_lock: 0.32,
        fwd_coast_lock: 0.07,
        rwd_power_lock: 0.46,
        rwd_coast_lock: 0.16,
        awd_power_lock: 0.40,
        awd_coast_lock: 0.14,
        upshift_bite_kick: 1.03,
    },
    brake: BrakeTuning {
        left_foot_window: 0.34,
        trail_rotation_gain: 0.12,
        drift_tap_threshold: 0.36,
        drift_handbrake_pull: 16.8,
    },
    steer: SteerTuning {
        surface_grip_influence: 0.35,
        self_align_gain: 0.25,
        lift_tuck_gain: 0.16,
    },
    assist: AssistTuning {
        tc_slip_start: 0.24,
        tc_slip_span: 0.30,
        tc_max_cut: 0.38,
        tc_corner_cut: 0.935,
        abs_slip_start: 0.13,
        abs_slip_span: 0.24,
        abs_min_torque: 0.067,
        countersteer_blend: 1.0,
        spin_catch_angle: 0.43,
        esc_strength: 1.0,
    },
};

/// Unassisted full-size preset sharing identical Layer 1 & Layer 2 physics.
pub const FULL_SIZE_RAW: Dynamics = Dynamics {
    assist: AssistTuning {
        tc_max_cut: 0.0,
        tc_corner_cut: 0.0,
        abs_min_torque: 1.0,
        countersteer_blend: 0.35,
        spin_catch_angle: 1.15,
        esc_strength: 0.0,
        ..FULL_SIZE_SIMCADE.assist
    },
    ..FULL_SIZE_SIMCADE
};

pub static DYNAMICS: Dynamics = FULL_SIZE_SIMCADE;

impl Dynamics {
    pub const fn rig_scale(&self) -> crate::suspension::RigScale {
        crate::suspension::RigScale {
            cadence: self.scale.cadence,
            cg_arm_scale: self.suspension.cg_arm_scale,
            direct_transfer: self.suspension.direct_transfer,
            digressive_knee: self.suspension.digressive_knee,
            digressive_ratio: self.suspension.digressive_ratio,
        }
    }

    pub fn from_cfg(text: &str) -> Result<(Self, usize), String> {
        let mut cfg = DYNAMICS;
        let count = cfg.apply_cfg(text)?;
        Ok((cfg, count))
    }

    pub fn apply_cfg(&mut self, text: &str) -> Result<usize, String> {
        let mut section: Option<&str> = None;
        let mut applied = 0_usize;
        for (idx, raw) in text.lines().enumerate() {
            let no_hash = raw.split('#').next().unwrap_or("");
            let line = no_hash
                .split("//")
                .next()
                .unwrap_or("")
                .trim()
                .trim_end_matches([',', ';'])
                .trim();
            if line.is_empty() {
                continue;
            }
            if let Some(inner) = line.strip_prefix('[').and_then(|s| s.strip_suffix(']')) {
                let name = inner.trim();
                section = match name {
                    "scale" => Some("scale"),
                    "tyre" => Some("tyre"),
                    "suspension" => Some("suspension"),
                    "powertrain" => Some("powertrain"),
                    "brake" => Some("brake"),
                    "steer" => Some("steer"),
                    "assist" => Some("assist"),
                    _ => return Err(format!("line {}: unknown section [{name}]", idx + 1)),
                };
                continue;
            }
            let (key_raw, val_raw) = line
                .split_once('=')
                .ok_or_else(|| format!("line {}: expected key = value", idx + 1))?;
            let key = key_raw.trim();
            let val = val_raw.trim();
            if key == "preset" {
                match val.to_ascii_lowercase().as_str() {
                    "simcade" | "full_size_simcade" => *self = FULL_SIZE_SIMCADE,
                    "raw" | "full_size_raw" => *self = FULL_SIZE_RAW,
                    _ => return Err(format!("line {}: unknown preset '{val}'", idx + 1)),
                }
                applied += 1;
                continue;
            }
            let parsed = val
                .parse::<f32>()
                .ok()
                .filter(|v| v.is_finite())
                .ok_or_else(|| format!("line {}: invalid float '{val}'", idx + 1))?;
            let (sec, field) = if let Some((s, f)) = key.split_once('.') {
                (Some(s.trim()), f.trim())
            } else {
                (section, key)
            };
            if !self.set_field(sec, field, parsed) {
                return Err(format!("line {}: unknown key '{key}'", idx + 1));
            }
            applied += 1;
        }
        Ok(applied)
    }

    fn set_field(&mut self, section: Option<&str>, field: &str, v: f32) -> bool {
        match (section, field) {
            (Some("scale") | None, "cadence") => self.scale.cadence = v,
            (Some("scale") | None, "yaw_inertia_scale") => self.scale.yaw_inertia_scale = v,
            (Some("scale") | None, "flywheel_inertia_scale") => {
                self.scale.flywheel_inertia_scale = v
            }
            (Some("scale") | None, "shift_time_scale") => self.scale.shift_time_scale = v,
            (Some("scale") | None, "steering_weight_scale") => {
                self.scale.steering_weight_scale = v
            }
            (Some("scale") | None, "camera_mass_lag") => self.scale.camera_mass_lag = v,

            (Some("tyre") | None, "grip_scale") => self.tyre.grip_scale = v,
            (Some("tyre") | None, "load_sensitivity") => self.tyre.load_sensitivity = v,
            (Some("tyre") | None, "shoulder") => self.tyre.shoulder = v,
            (Some("tyre") | None, "relaxation_m") => self.tyre.relaxation_m = v,
            (Some("tyre") | None, "long_stiffness") => self.tyre.long_stiffness = v,
            (Some("tyre") | None, "front_stiffness") => self.tyre.front_stiffness = v,
            (Some("tyre") | None, "rear_stiffness") => self.tyre.rear_stiffness = v,
            (Some("tyre") | None, "slide_rear_grip_drop") => self.tyre.slide_rear_grip_drop = v,
            (Some("tyre") | None, "slide_rear_stiffness_drop") => {
                self.tyre.slide_rear_stiffness_drop = v
            }
            (Some("tyre") | None, "aero_downforce") => self.tyre.aero_downforce = v,

            (Some("suspension") | None, "cg_arm_scale") => self.suspension.cg_arm_scale = v,
            (Some("suspension") | None, "direct_transfer") => self.suspension.direct_transfer = v,
            (Some("suspension") | None, "digressive_knee") => self.suspension.digressive_knee = v,
            (Some("suspension") | None, "digressive_ratio") => self.suspension.digressive_ratio = v,
            (Some("suspension") | None, "load_filter") => self.suspension.load_filter = v,
            (Some("suspension") | None, "micro_texture_scale") => {
                self.suspension.micro_texture_scale = v
            }

            (Some("powertrain") | None, "fwd_power_lock") => self.powertrain.fwd_power_lock = v,
            (Some("powertrain") | None, "fwd_coast_lock") => self.powertrain.fwd_coast_lock = v,
            (Some("powertrain") | None, "rwd_power_lock") => self.powertrain.rwd_power_lock = v,
            (Some("powertrain") | None, "rwd_coast_lock") => self.powertrain.rwd_coast_lock = v,
            (Some("powertrain") | None, "awd_power_lock") => self.powertrain.awd_power_lock = v,
            (Some("powertrain") | None, "awd_coast_lock") => self.powertrain.awd_coast_lock = v,
            (Some("powertrain") | None, "upshift_bite_kick") => {
                self.powertrain.upshift_bite_kick = v
            }

            (Some("brake") | None, "left_foot_window") => self.brake.left_foot_window = v,
            (Some("brake") | None, "trail_rotation_gain") => self.brake.trail_rotation_gain = v,
            (Some("brake") | None, "drift_tap_threshold") => self.brake.drift_tap_threshold = v,
            (Some("brake") | None, "drift_handbrake_pull") => self.brake.drift_handbrake_pull = v,

            (Some("steer") | None, "surface_grip_influence") => {
                self.steer.surface_grip_influence = v
            }
            (Some("steer") | None, "self_align_gain") => self.steer.self_align_gain = v,
            (Some("steer") | None, "lift_tuck_gain") => self.steer.lift_tuck_gain = v,

            (Some("assist") | None, "tc_slip_start") => self.assist.tc_slip_start = v,
            (Some("assist") | None, "tc_slip_span") => self.assist.tc_slip_span = v,
            (Some("assist") | None, "tc_max_cut") => self.assist.tc_max_cut = v,
            (Some("assist") | None, "tc_corner_cut") => self.assist.tc_corner_cut = v,
            (Some("assist") | None, "abs_slip_start") => self.assist.abs_slip_start = v,
            (Some("assist") | None, "abs_slip_span") => self.assist.abs_slip_span = v,
            (Some("assist") | None, "abs_min_torque") => self.assist.abs_min_torque = v,
            (Some("assist") | None, "countersteer_blend") => self.assist.countersteer_blend = v,
            (Some("assist") | None, "spin_catch_angle") => self.assist.spin_catch_angle = v,
            (Some("assist") | None, "esc_strength") => self.assist.esc_strength = v,
            _ => return false,
        }
        true
    }
}

struct HotTune {
    path: std::path::PathBuf,
    last_poll: std::time::Instant,
    mtime: Option<std::time::SystemTime>,
    current: &'static Dynamics,
}

impl HotTune {
    fn poll(&mut self, force: bool) {
        let now = std::time::Instant::now();
        if !force && now.duration_since(self.last_poll) < std::time::Duration::from_millis(500) {
            return;
        }
        self.last_poll = now;
        let Ok(meta) = std::fs::metadata(&self.path) else {
            return;
        };
        let Ok(mtime) = meta.modified() else {
            return;
        };
        if self.mtime == Some(mtime) {
            return;
        }
        if let Ok(text) = std::fs::read_to_string(&self.path)
            && let Ok((parsed, _)) = Dynamics::from_cfg(&text)
        {
            self.mtime = Some(mtime);
            self.current = Box::leak(Box::new(parsed));
        }
    }
}

/// Active handling configuration. Returns `&DYNAMICS` with zero overhead unless
/// `FLOOR_IT_TUNE=/path/to/tuning.cfg` is set, in which case mtime is polled every 500 ms.
pub fn dynamics() -> &'static Dynamics {
    use std::sync::{Mutex, OnceLock};
    static WATCHER: OnceLock<Option<Mutex<HotTune>>> = OnceLock::new();
    let Some(lock) = WATCHER.get_or_init(|| {
        let raw = std::env::var_os("FLOOR_IT_TUNE")?;
        if raw.is_empty() {
            return None;
        }
        let mut state = HotTune {
            path: std::path::PathBuf::from(raw),
            last_poll: std::time::Instant::now(),
            mtime: None,
            current: &DYNAMICS,
        };
        state.poll(true);
        Some(Mutex::new(state))
    }) else {
        return &DYNAMICS;
    };
    let Ok(mut state) = lock.lock() else {
        return &DYNAMICS;
    };
    state.poll(false);
    state.current
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Style {
    Button,
    Delivery,
    Red,
    Grape,
    Tangerine,
    Dog,
    Skipper,
    Scoops,
    Orbit,
    Chomp,
    Cabbie,
    Whistle,
    Alarm,
    Static,
    Matchstick,
    Kickflip,
    Dodgem,
    Sunset,
    Splinter,
    Rally,
}
use Style::*;

#[derive(Clone, Copy, Debug)]
pub struct Setup {
    pub style: Style,
    // Front torque and brake fractions, inertia reflected to the tread, coefficient of grip.
    pub front: f32,
    pub bias: f32,
    pub inertia: f32,
    pub grip: f32,
    // Low and high-speed acceleration, brake deceleration, coasting loss.
    pub launch: f32,
    pub run: f32,
    pub brake: f32,
    pub coast: f32,
    // Steering authority, rack response, self-alignment, yaw damping.
    pub turn: f32,
    pub steer: f32,
    pub settle: f32,
    pub yaw: f32,
    // Cruise offset, cornering cost, steering cost, loss at the edge.
    pub trim: f32,
    pub corner: f32,
    pub scrub: f32,
    pub dirt: f32,
    // Boost duration, extra pace, initial kick and jet acceleration.
    pub duration: f32,
    pub thrust: f32,
    pub kick: f32,
    pub jet: f32,
    // Caution, focus. The AI reads these two values only.
    pub caution: f32,
    pub focus: f32,
}

const fn make(
    style: Style,
    wheels: [f32; 4],
    motor: [f32; 4],
    wheel: [f32; 4],
    pace: [f32; 4],
    boost: [f32; 4],
    brain: [f32; 2],
) -> Setup {
    let [front, bias, inertia, grip] = wheels;
    let [launch, run, brake, coast] = motor;
    let [turn, steer, settle, yaw] = wheel;
    let [trim, corner, scrub, dirt] = pace;
    let [duration, thrust, kick, jet] = boost;
    let [caution, focus] = brain;
    Setup {
        style,
        front,
        bias,
        inertia,
        grip,
        launch,
        run,
        brake,
        coast,
        turn,
        steer,
        settle,
        yaw,
        trim,
        corner,
        scrub,
        dirt,
        duration,
        thrust,
        kick,
        jet,
        caution,
        focus,
    }
}

// Each row describes a different machine. Keep wheelbase, suspension and tyre
// radius with the geometry in Spec, including the measured bumper envelopes.
#[rustfmt::skip]
const CASTS:[Setup;20]=[
    //               Front Brake Inertia Grip    Start  Run  Stop Coast    Turn  Rise  Settle  Yaw    Trim  Bend Slip   Edge    Time  Pace Kick  Jet    Risk   Aim
    make(Button,     [1., 0.65, 0.013,1.56],   [27.2,17.1,46.,11.7],   [12.49,24.0,12.4,22.7], [-0.12,66.,0.56,1.0], [1.65,16.9,3.45,72.8], [0.33,0.706]),
    make(Delivery,   [1., 0.67, 0.019,1.52],   [16.4,19.1,42., 9.0],   [11.41,12.1, 8.6,24.0], [-0.04,69.,0.51,0.91], [1.84,16.5,2.58,64.2], [0.84,0.541]),
    make(Red,        [0., 0.59, 0.014,1.63],   [19.9,17.5,49.,10.8],   [13.71,26.8,14.4,19.2], [-0.27,54.,0.41,0.94], [1.64,16.7,3.61,75.2], [0.18,0.890]),
    make(Grape,      [0.5, 0.56, 0.029,1.48],   [23.8,16.0,41.,12.8],   [11.67,13.4, 8.3,18.3], [ 0.18,73.,0.65,0.14], [1.67,16.5,4.52,68.3], [0.21,0.641]),
    make(Tangerine,  [0., 0.64, 0.012,1.54],   [15.8,24.1,51., 8.7],   [11.99,17.6,11.3,23.1], [ 0.06,88.,0.73,1.1], [1.61,17.4,2.85,80.8], [0.53,0.704]),
    make(Dog,        [0., 0.61, 0.018,1.48],   [20.4,16.1,44.,12.1],   [12.72,16.4, 9.5,16.1], [-0.08,69.,0.76,0.96], [1.67,16.6,4.28,71.9], [0.74,0.701]),

    make(Skipper,    [0., 0.59, 0.022,1.51],   [20.8,18.0,43.,10.3],   [13.19,16.6,10.8,17.7], [-0.04,67.,0.62,0.35], [1.61,17.2,3.84,74.9], [0.31,0.642]),
    make(Scoops,     [1., 0.69, 0.020,1.54],   [15.1,18.6,41., 7.3],   [10.82,11.1, 8.4,25.9], [ 0.25,72.,0.83,0.87], [1.87,15.2,2.44,60.9], [0.89,0.632]),
    make(Orbit,      [0., 0.55, 0.013,1.42],   [17.6,22.4,38., 6.7],   [11.85,16.6, 9.6,17.4], [ 0.12,81.,0.98,1.1], [1.55,20.1,5.75,91.0], [0.28,0.841]),
    make(Chomp,      [0.4, 0.58, 0.031,1.46],   [22.2,16.3,39.,13.4],   [12.01,12.1, 7.9,15.8], [ 0.26,77.,0.67,0.26], [1.68,16.5,5.17,70.1], [0.12,0.610]),
    make(Cabbie,     [0., 0.63, 0.018,1.58],   [18.8,19.8,48., 9.3],   [13.48,22.5,13.1,21.5], [-0.15,65.,0.63,0.93], [1.61,16.9,3.61,75.0], [0.43,0.772]),
    make(Whistle,    [0., 0.54, 0.024,1.65],   [14.3,22.3,37., 6.9],   [11.22,13.1,11.1,26.8], [-0.15,60.,0.90,1.0], [1.86,15.0,2.0,60.0],  [0.69,0.681]),

    make(Alarm,      [0.3, 0.51, 0.025,1.69],   [15.1,19.9,56., 9.8],   [11.96,12.5, 9.1,24.8], [ 0.25,71.,0.53,0.81], [1.71,16.3,3.1,68.3],  [0.83,0.725]),
    make(Static,     [0.55,0.59, 0.011,1.55],   [29.3,16.1,47.,14.1],   [13.04,32.1,16.6,22.6], [ 0.06,77.,0.72,0.44], [1.54,17.9,5.8,87.6],  [0.22,0.812]),
    make(Matchstick, [0., 0.53, 0.021,1.41],   [27.3,22.1,42.,10.2],   [12.46,21.3, 9.1,13.9], [ 0.37,81.,0.91,1.1], [1.61,17.8,4.92,76.6], [0.19,0.723]),
    make(Kickflip,   [0.5, 0.51, 0.009,1.49],   [17.7,17.6,39., 5.3],   [14.5, 10.1,10.2,16.5], [-0.19,53.,0.36,1.3], [1.65,16.5,3.45,70.9], [0.36,0.738]),
    make(Dodgem,       [0., 0.59, 0.015,1.34],   [18.4,19.6,38., 6.9],   [13.29,14.4, 6.6,14.4], [ 0.11,57.,0.33,1.1], [1.72,16.0,3.25,69.7], [0.48,0.687]),
    make(Sunset,     [0.6, 0.64, 0.023,1.51],   [16.0,18.9,40., 4.9],   [11.68,10.8, 8.7,20.6], [ 0.02,70.,0.68,0.64], [1.74,16.7,2.74,61.2], [0.76,0.732]),
    make(Splinter,    [0., 0.54, 0.023,1.39],   [14.1,17.4,32., 2.7],   [11.97,15.2, 8.3,17.5], [ 0.33,69.,0.46,1.3], [1.73,16.9,3.38,70.2], [0.30,0.673]),
    make(Rally,       [0.41,0.61, 0.016,1.59],  [21.7,18.3,49.,10.4],   [13.12,21.8,13.4,19.5], [-0.32,61.,0.49,0.4], [1.61,16.7,3.17,81.0], [0.24,0.764]),
];

impl Kit {
    pub fn setup(self) -> &'static Setup {
        &CASTS[self.model()]
    }
}

impl Setup {
    pub fn pull(self, speed: f32) -> f32 {
        let loaded = smooth((speed - 4.) / 16.);
        self.launch + (self.run - self.launch) * loaded
    }

    pub fn chunky(self) -> bool {
        matches!(self.style, Grape | Skipper | Chomp | Static | Rally)
    }
    pub fn armour(self) -> f32 {
        match self.style {
            Grape => 0.51,
            Chomp => 0.43,
            Alarm => 0.78,
            Dodgem => 0.65,
            _ => 1.,
        }
    }
    pub fn slipstream(self) -> f32 {
        match self.style {
            Cabbie => 5.3,
            Scoops => 4.64,
            Sunset => 4.12,
            Orbit => 2.79,
            _ => 3.64,
        }
    }
    // A long shallow steering input shifts less luggage than a sharp flick.
    // The energy state is a bounded response to the driver's last second of
    // motion. No free charge, frame counters, seat IDs or finish-line boosts.
    pub fn rhythm(self, p: &mut Driver, brake: f32, corner: f32) -> f32 {
        let straight = 1. - smooth((corner - 0.007) / 0.027);
        let steady = 1. - smooth((p.steer.abs() - 0.13) / 0.72);
        let planted = p.grounded() && p.wall <= 0. && p.stun <= 0. && p.clean > 0.11;
        let flow = if planted {
            steady * smooth(p.speed / 19.)
        } else {
            0.
        };
        let bank = match self.style {
            Dog if planted && p.speed > 9. => {
                (brake * 1.6 + p.steer.abs() * smooth((corner - 0.009) / 0.038)).min(1.)
            }
            Cabbie if planted => p.draft,
            Whistle | Sunset => flow,
            _ => 0.,
        };
        let tau = match self.style {
            Dog => {
                if bank > p.reserve {
                    5.
                } else {
                    2.83
                }
            }
            Sunset => 1.19,
            Whistle => {
                if bank > p.reserve {
                    0.98
                } else {
                    3.66
                }
            }
            _ => 2.51,
        };
        p.reserve += (bank - p.reserve) * super::STEP * tau;
        match self.style {
            Tangerine if p.clean > 0.39 => 1.94 * straight * steady,
            // A turn winds the spring. Straightening the wheels releases it.
            Dog => p.reserve * flow * 2.7,
            Whistle => p.reserve * 0.96,
            Sunset => p.reserve * (0.27 + 0.62 * (1. - steady)),
            Cabbie => 2.2 * (p.reserve - p.draft).max(0.),
            Skipper => p.land * 3.1,
            Orbit if !p.grounded() => 1.62,
            Scoops => 0.56 * flow * flow,
            Matchstick => 1.27 * straight * flow,
            _ => 0.,
        }
    }

    pub fn brake_force(self, brake: f32, throttle: f32) -> f32 {
        if brake > 0.05 {
            self.brake * (0.48 + 0.52 * brake)
        } else if throttle < 0.01 {
            self.coast
        } else {
            12.2
        }
    }
    pub fn swing(self, speed: f32, brake: f32) -> f32 {
        let moving = smooth((speed - 6.) / 21.);
        match self.style {
            Kickflip => 1. + 0.13 * moving,
            Static => 1.15 - 0.24 * moving,
            Tangerine => 0.81 + 0.22 * moving,
            Alarm => 1. + 0.18 * brake,
            _ => 1.,
        }
    }
}
