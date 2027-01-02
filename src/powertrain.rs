//! What the driver hears. The car's motion is the input, never a side effect of the mixer.
//! Envelopes, clutch and virtual tachometer advance at the same 120 Hz as the axles.
use crate::{
    race::{Phase, Race, STEP},
    track::smooth,
};

#[path = "horns.rs"]
pub mod horns;
#[path = "listener.rs"]
mod listener;

const RATIOS: [[f32; 5]; 6] = [
    [7.6, 13.6, 19.65, 28.6, 40.5],
    [8.6, 14.8, 20.7, 30.7, 42.],
    [8.5, 15.1, 21.4, 31.3, 42.],
    [10.5, 18.3, 28.2, 38.9, 45.],
    [7.7, 13.4, 19.25, 27.8, 39.2],
    [9.5, 17.4, 26.8, 36.3, 43.],
];
// Seconds from disengagement to the next bite, or one catch of Top Dog's ratchet.
// See tools/motors.py. Every car is sampled at four shaft speeds
// starting at its own idle, each at 1.8 times the previous RPM.
const BAND_STEP: f32 = 1.8;
pub const ANCHORS: [f32; 4] = [1., BAND_STEP, 3.24, 5.832];
const SHIFT: [f32; 6] = [0.122, 0.18, 0.151, 0.208, 0.089, 0.123];

#[derive(Default, Clone, Copy, Debug, PartialEq)]
pub struct Voice {
    pub active: bool,
    pub toy: usize,
    pub gear: usize,
    pub speed: f32,
    pub load: f32,
    pub rpm: f32,
    pub drive: f32,
    pub inlet: f32,
    pub roll: f32,
    pub corner: f32,
    pub braking: f32,
    pub spin: f32,
    pub scrape: f32,
    pub panel: f32,
    pub wind: f32,
    pub flight: f32,
    pub boost: f32,
    pub pressure: f32,
    pub rough: f32,
    pub mesh: f32,
    pub shifts: u32,
    pub blips: u32,
    pub releases: u32,
    pub catches: u32,
    pub strikes: u32,
    pub starter: u32,
    pub force: f32,
    pub road: listener::RoadSound,
    pub traffic: listener::Traffic,
    pub bench: bool,
    pub cabin: f32,
    pub age: f32,
    coupling: f32,
    held: f32,
    fall: f32,
    silence: f32,
    bitten: bool,
    scrape_time: f32,
    free: f32,
    edge: bool,
    coast: f32,
}

// A short attack for texture, a longer relaxation as the load returns.
fn follow(x: &mut f32, to: f32, attack: f32, release: f32) {
    let dt = if to > *x { attack } else { release };
    *x += (to - *x) * (STEP / dt).min(1.);
    if to == 0. && x.abs() < 0.0001 {
        *x = 0.;
    }
}

impl Voice {
    pub fn tick(&mut self, r: &Race, seat: usize) {
        if r.stage == Phase::Pause {
            return;
        }
        let bench = r.stage == Phase::Bench;
        let grid = r.stage == Phase::Grid;
        let p = r.players[seat];
        let k = r.kit[seat];
        let enabled = if bench {
            r.bench.owner == seat
        } else {
            matches!(r.stage, Phase::Grid | Phase::Run) && seat < r.humans() && p.finish.is_none()
        };
        if !enabled {
            *self = Self::default();
            return;
        }
        let car = bench || r.course < 3;
        let hooked = car && !bench && !grid && p.tyres.ready;
        let contact = bench || p.grounded() && (!hooked || p.springs.contacts != 0);
        let toy = k.toy;
        if !self.active || self.toy != toy || self.bench != bench {
            *self = Self {
                active: true,
                bench,
                toy,
                starter: u32::from(!bench),
                ..Self::default()
            };
        }
        self.age += STEP;
        let a = r.prev[seat];
        let speed = if bench {
            r.bench.speed * (32. / 3.296)
        } else {
            p.speed
        };
        let acceleration = (speed - self.speed) / STEP;
        self.speed = speed;
        let s = speed / 32.;
        let brake = if !bench && !grid {
            a.brake.clamp(0., 1.)
        } else {
            0.
        };
        let boosted = !bench && !grid && p.burn;
        let throttle = if bench {
            if r.bench.running { 1. } else { 0. }
        } else if grid {
            // The driver can rev the engine against the starting clutch.
            a.gas.clamp(0., 1.)
        } else if !car && boosted {
            1.
        } else {
            a.gas.clamp(0., 1.)
        };
        let physical = car && !bench && p.power.shaft.rpm > 0.;
        let throttle = if physical {
            if grid {
                p.power.pedal
            } else {
                p.power.shaft.throttle.max(throttle * 0.52)
            }
        } else {
            throttle
        };
        let demand = throttle * (1. - brake) * if !bench && p.stun > 0. { 0.32 } else { 1. };
        self.silence = (self.silence - STEP).max(0.);
        self.coast = (self.coast - STEP).max(0.);
        if demand > 0.4 {
            if bench && self.silence <= 0. {
                self.starter += 1;
            }
            self.silence = 3.1;
            self.held += STEP;
        } else if demand < 0.16 {
            if self.held > 0.197 && self.rpm > 1.3 && !self.edge && self.coast == 0. {
                self.releases += 1;
                self.fall = 0.41;
                self.coast = 0.715;
            }
            self.held = 0.;
        }
        self.edge = demand < 0.16;
        self.fall = (self.fall - STEP).max(0.);
        follow(&mut self.load, demand, 0.041, 0.087);
        follow(
            &mut self.cabin,
            if r.cockpit(if bench { 0 } else { seat }) && !matches!(toy, 2 | 5) {
                1.
            } else {
                0.
            },
            0.058,
            0.061,
        );
        let ratios = RATIOS[toy];
        self.coupling = (self.coupling - STEP).max(0.);
        if physical {
            let crank = p.power.shaft;
            self.gear = crank.gear;
            self.shifts = crank.up;
            self.blips = crank.down;
            self.coupling = crank.shift * SHIFT[toy];
        } else if car && !bench && !grid && self.coupling == 0. && contact {
            if self.gear < 4 && speed > ratios[self.gear] && self.load > 0.31 {
                self.gear += 1;
                self.shifts += 1;
                self.coupling = SHIFT[toy];
            } else if self.gear > 0 && speed < 0.765 * ratios[self.gear - 1] {
                self.gear -= 1;
                if self.coast <= 0.18 && speed > 3.9 {
                    self.blips += 1;
                    self.coast = 0.311;
                }
                self.coupling = SHIFT[toy] * 0.798;
            }
        }
        // A spinning driven wheel raises the engine note. The freewheel
        // and idle stop the motor being dragged to rest under hard braking.
        let shaft = if hooked {
            let tread = p
                .tyres
                .wheel
                .iter()
                .enumerate()
                .map(|(i, patch)| k.powered(i) * patch.tread)
                .sum::<f32>();
            tread.clamp(0.693 * speed, 1.17 * speed + 7.3)
        } else {
            speed
        };
        let prop = shaft / ratios[self.gear];
        let loaded = if bench {
            (s + 0.10 * self.load).min(1.071)
        } else if grid {
            self.load * 0.824
        } else if !car {
            (0.76 * s + 0.22 * self.load).min(1.091)
        } else if !contact {
            prop.max(0.944 * self.load)
        } else {
            prop.max(if self.gear == 0 {
                self.load * 0.291
            } else {
                0.
            })
        };
        let multiplier = if physical {
            p.power.shaft.rpm / k.motor().engine.idle
        } else {
            1. + (loaded * (BAND_STEP.powi(3) - 1.)).max(0.)
        };
        let target = (multiplier.max(1.).ln() / BAND_STEP.ln()).min(3.315);
        let lag = if physical {
            0.031
        } else if bench {
            0.146
        } else if grid {
            0.103
        } else {
            0.054
        };
        follow(
            &mut self.rpm,
            target,
            lag,
            if self.coupling > 0. { 0.028 } else { 0.088 },
        );
        let dip = smooth((self.coupling / SHIFT[toy]) * 1.47);
        let burden = if acceleration < -2. && !grid {
            0.78
        } else {
            1.
        };
        let rev = 0.534 + 0.254 * self.load + 0.21 * smooth(self.rpm / 2.57);
        let playing = if bench {
            smooth(self.silence / 0.89)
        } else {
            0.47 + 0.53 * smooth(self.age / 0.91)
        };
        let return_gain = (1. - 0.49 * dip) * (1. - 0.46 * smooth(self.fall / 0.30));
        self.drive = rev * playing * return_gain * burden;
        if physical {
            self.drive *= if grid {
                // Lifting the fuel as the standstill limiter catches
                // should be audible beneath a held pedal too.
                0.81 + 0.18 * p.power.rev + 0.50 * p.power.shaft.throttle
            } else {
                1. + (p.power.pull * 0.022).clamp(0., 0.33)
            };
        }
        // A raised front going over a ramp still has crank speed but
        // does not load the intake like tyres pulling hard on the floor.
        let torque = if grid || bench {
            0.45 * self.load
        } else if physical {
            (0.157 + p.power.pull * 0.049).clamp(0., 1.)
        } else {
            0.314 * self.load
        };
        let bite = (1. - 0.89 * dip) * (1. - 0.66 * self.flight);
        let full = if boosted { 0.192 } else { 0. };
        let flow = if car {
            (0.08 + 0.345 * torque + full) * self.load.powi(2) * bite
        } else {
            0.
        };
        follow(&mut self.inlet, flow, 0.038, 0.054);
        let can_roll = contact && !grid && car && !bench;
        self.road.tick(&p, can_roll);
        if !bench {
            self.traffic.tick(r, seat);
        }
        let wheel = &p.tyres;
        let braking = if can_roll {
            (0.18 * brake + 0.82 * wheel.locking) * smooth((speed - 1.11) / 9.6)
        } else {
            0.
        };
        let loose = if can_roll {
            smooth((speed - 3.8) / 8.6) * wheel.scrub * (1. - braking)
        } else {
            0.
        };
        let spin = if can_roll {
            wheel.spin * (1. - braking)
        } else {
            0.
        };
        if can_roll && (loose > 0.57 || spin > 0.41 || braking > 0.52) {
            self.bitten = true;
        }
        if !can_roll {
            self.bitten = false;
        }
        if self.bitten && loose.max(spin).max(braking) < 0.13 {
            self.bitten = false;
            if self.free == 0. {
                self.catches += 1;
                self.free = 0.793;
            }
        }
        self.free = (self.free - STEP).max(0.);
        let release = if can_roll { 0.081 } else { 0.021 };
        follow(
            &mut self.roll,
            if can_roll {
                smooth(speed / 5.6) * (0.32 + 0.68 * s.min(1.))
            } else {
                0.
            },
            0.03,
            release,
        );
        follow(&mut self.spin, spin, 0.038, release);
        follow(&mut self.corner, loose, 0.061, release);
        follow(
            &mut self.braking,
            if can_roll { braking } else { 0. },
            0.041,
            release,
        );
        follow(
            &mut self.rough,
            self.road.cloth.max(self.road.mud).max(self.road.spill),
            0.061,
            0.132,
        );
        follow(&mut self.mesh, if bench { s } else { 0. }, 0.04, 0.061);
        // Two doors travelling at almost the same speed may touch for
        // a whole corner. Their relative slip makes the rubbing sound.
        // Only a fixed barrier sees the full speed of the car.
        let moving = !bench && !grid;
        let slip = if moving {
            p.rub.sliding * (0.32 + 0.68 * p.rub.sliding)
        } else {
            0.
        };
        follow(&mut self.panel, slip, 0.026, 0.047);
        if moving && p.rubbing && !p.contact.padded() && speed > 1.9 {
            if self.scrape_time == 0. && p.wall > 0.31 {
                self.strikes += 1;
                self.force = (s + 0.21).min(1.);
            }
            self.scrape_time = 0.13;
        }
        self.scrape_time = (self.scrape_time - STEP).max(0.);
        follow(
            &mut self.scrape,
            if self.scrape_time > 0. {
                smooth(speed / 13.) * (1. + 0.29 * p.contact.flare)
            } else {
                0.
            },
            0.041,
            0.083,
        );
        follow(&mut self.boost, if boosted { 1. } else { 0. }, 0.053, 0.079);
        // A feathered boost keeps the pressure in the pipes. Restarting
        // mid-vent should not fire another full ignition transient.
        self.pressure = if boosted {
            1.
        } else {
            (self.pressure - STEP / 0.738).max(0.)
        };
        follow(
            &mut self.flight,
            if moving && (!contact || r.course == 3) {
                1.
            } else {
                0.
            },
            0.082,
            0.071,
        );
        follow(
            &mut self.wind,
            if moving {
                smooth((speed - 7.) / 30.)
            } else {
                0.
            },
            0.089,
            0.103,
        );
    }

    /// Shaft speed relative to idle. The top anchor leaves a little room for overrun.
    pub fn turns(&self) -> f32 {
        BAND_STEP.powf(self.rpm)
    }

    pub fn breath(&self, seat: usize) -> f32 {
        let turn = self.age * (5.17 + seat as f32 * 0.91) + 1.71 * seat as f32;
        1. + 0.009 * turn.sin() + 0.004 * (2.92 * turn).cos() + 0.006 * seat as f32
    }
}
