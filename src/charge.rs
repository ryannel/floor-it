//! A single tank follows the driver's thumb, including on the grid.
//! Charge and burn are metered in simulation time, independent of frame rate.
use super::{Driver, Kit, STEP};

pub const REST: f32 = 8.0;
const COOL: f32 = 0.16;
const MIN_START: f32 = 0.045;

impl Kit {
    pub fn burn_time(self) -> f32 {
        self.setup().duration * 1.56
    }
}

impl Driver {
    pub fn charged(self) -> bool {
        !self.burn && self.fuel >= 1. && self.finish.is_none()
    }
    pub fn can_boost(self) -> bool {
        self.finish.is_none()
            && !self.burn
            && !self.boost_lock
            && self.cool <= 0.
            && self.fuel >= MIN_START
            && self.stun <= 0.
    }
    pub fn meter(self, _: Kit) -> f32 {
        self.fuel
    }
    pub fn charge(&mut self, amount: f32) {
        self.fuel = (self.fuel + amount).clamp(0., 1.);
    }
    pub fn powering(&mut self, kit: Kit, held: bool, brake: f32) {
        if !held {
            self.boost_lock = false;
        }
        let was = self.burn;
        self.cool = (self.cool - STEP).max(0.);
        let request = held && brake <= 0.3 && self.finish.is_none() && self.stun <= 0.;
        self.burn = request
            && if was {
                self.fuel > 0.
            } else {
                self.can_boost()
            };
        if self.burn {
            if !was {
                self.bursts += 1;
                self.boost_age = 0.;
            }
            self.boost_age += STEP;
            self.fuel = (self.fuel - STEP / kit.burn_time()).max(0.);
            // An empty tank must not machine-gun tiny bursts under a held thumb.
            self.boost_lock = self.fuel == 0.;
        } else {
            if was {
                self.cool = COOL;
            }
            if self.cool <= 0. && self.finish.is_none() {
                let gain = 1. / REST + 0.037 * self.tow + 0.022 * self.draft;
                self.charge(STEP * gain);
            }
        }
        self.surge = (self.surge + if self.burn { STEP * 7. } else { -STEP * 4.7 }).clamp(0., 1.);
    }
}
