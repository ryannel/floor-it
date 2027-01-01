//! Physical setup and the racing line a toy likes. Drivers, test rigs and pads all
//! use this path. Nothing here knows whether a human or an opponent is driving.
use super::{Driver, Kit};
use crate::track::smooth;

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
