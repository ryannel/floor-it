//! One deliberate burst per squeeze. Refill and propulsion share no trigger.
//! The ten segments show stored charge at rest and remaining burn while lit.
use super::{Driver, Kit, STEP};

// Roughly two chances per lap for a leader who misses every line.
// A held draft, a clean drift and the room's toys create the extra ones.
pub const REST: f32 = 17.4;

impl Kit {
    pub fn burn_time(self) -> f32 {
        self.setup().duration + if self.gear == 2 { 0.21 } else { 0. }
    }
}

impl Driver {
    pub fn charged(self) -> bool {
        !self.burn && self.fuel >= 1. && self.finish.is_none()
    }
    pub fn meter(self, kit: Kit) -> f32 {
        if self.burn {
            (1. - self.boost_age / kit.burn_time()).clamp(0., 1.)
        } else {
            self.fuel
        }
    }
    pub fn charge(&mut self, amount: f32) {
        // A skill reward can start the next charge. It cannot
        // prolong the current burn or chain a second activation.
        self.fuel = (self.fuel + amount).min(if self.burn { 0.24 } else { 1. });
    }
    pub fn powering(&mut self, kit: Kit, pressed: bool, brake: f32) {
        let finished = self.finish.is_some();
        let blocked = brake > 0.3 || finished;
        if self.burn {
            self.boost_age += STEP;
            if self.boost_age >= kit.burn_time() || blocked {
                self.burn = false;
                self.boost_age = 0.;
            }
        } else if !finished {
            let gain = 1. / REST + 0.037 * self.tow + 0.022 * self.draft;
            self.charge(STEP * gain);
        }
        // Remember a slightly early press near the end of recharge. Holding
        // the accelerator or a menu confirm never spends future charges.
        self.ask_timer = (self.ask_timer - STEP).max(0.);
        if pressed && !self.burn {
            // A charged press during a short knock waits for steering to return.
            self.ask_timer = if self.charged() {
                0.25_f32.max(self.stun + 0.03)
            } else if self.fuel >= 0.98 {
                // Both the last sliver of the meter and a quick tap
                // just before it fills read as ready on the couch.
                0.02 * REST + STEP
            } else {
                0.25
            };
        }
        if blocked {
            self.ask_timer = 0.;
        }
        if self.ask_timer > 0. && self.charged() && self.stun <= 0. {
            self.burn = true;
            self.fuel = 0.;
            self.ask_timer = 0.;
            self.boost_age = 0.;
            self.bursts += 1;
        }
        // Ease the camera back rather than snapping it on release.
        self.surge = (self.surge + if self.burn { STEP * 6.5 } else { -STEP * 3.1 }).clamp(0., 1.);
    }
}
