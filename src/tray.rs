//! Cars that have been pressed into the tray settle on the same springs
//! as the racers. There is one set of wheels per casting, even if both
//! hands are pointing at the same one.
use crate::{
    race::{Phase, Race, STEP},
    suspension::{Road, Springs, TOYS},
};

#[derive(Default)]
pub struct Tray {
    pub wheels: [Springs; 6],
    last: Option<[(usize, bool); 2]>,
    pushed: [f32; 6],
    wink: [f32; 6],
    across: [f32; 6],
}

impl Tray {
    pub fn toot(&mut self, toy: usize, seat: usize) {
        self.press(toy, seat, 0.66);
    }
    fn press(&mut self, toy: usize, seat: usize, power: f32) {
        self.pushed[toy] = self.pushed[toy].max(power);
        self.wink[toy] = 0.22;
        self.across[toy] = if seat == 0 { -1. } else { 1. };
    }
    pub fn tick(&mut self, r: &Race) {
        if r.stage != Phase::Box {
            if self.last.is_some() {
                *self = Self::default();
            }
            return;
        }
        let here = std::array::from_fn(|i| {
            if i < r.humans() {
                (r.kit[i].toy, r.kit[i].ready)
            } else {
                (self.wheels.len(), false)
            }
        });
        if let Some(was) = self.last {
            for (i, &(toy, ready)) in here.iter().enumerate() {
                if toy < self.wheels.len() && was[i] != (toy, ready) {
                    self.press(toy, i, if ready { 1. } else { 0.73 });
                }
            }
        }
        self.last = Some(here);
        for (i, spec) in TOYS.into_iter().enumerate() {
            let ready = here.contains(&(i, true));
            let pointing = here.contains(&(i, false));
            let twinkle = self.wink[i];
            let effort = self.pushed[i];
            // A hand presses down and slightly off centre. Once the finger
            // leaves, all four patches get back to their neutral height.
            let lean = ((twinkle - 0.144) / 0.065).clamp(0., 1.);
            let hand = self.across[i];
            let rack = if pointing && !ready {
                0.23 * (r.clock * 1.31 + i as f32).sin() + hand * 0.49 * (twinkle / 0.22)
            } else {
                0.
            };
            self.wheels[i].advance(
                spec,
                Road {
                    rack,
                    lights: ready || twinkle > 0.066,
                    touchdown: effort * 9.15,
                    longitudinal: Some(-lean * 23.),
                    lateral_accel: hand * lean * 39.,
                    ..Default::default()
                },
                STEP,
            );
            self.pushed[i] = 0.;
            self.wink[i] = (twinkle - STEP).max(0.);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn tap_a_casting_and_its_own_springs_respond_then_settle() {
        let mut r = Race::default();
        for toy in 0..6 {
            let mut tray = Tray::default();
            r.kit[0].toy = toy;
            r.kit[1].toy = toy;
            tray.tick(&r);
            tray.toot(toy, 0);
            let mut low = 0f32;
            let mut bright = 0f32;
            for _ in 0..205 {
                tray.tick(&r);
                let m = tray.wheels[toy];
                low = low.min(m.heave);
                bright = bright.max(m.lift);
                assert!(
                    tray.wheels
                        .iter()
                        .enumerate()
                        .all(|(j, o)| j == toy || o.lift == 0.)
                );
            }
            assert!(
                low < -0.01 && low > -0.24 && bright > 0.74,
                "{toy} low {low} lit {bright}"
            );
            let m = tray.wheels[toy];
            assert_eq!(m.contacts, 15);
            assert!(m.heave.abs() + m.roll.abs() + m.pitch.abs() < 0.001 && m.lift == 0.);
            r.kit[0].ready = true;
            for _ in 0..60 {
                tray.tick(&r);
            }
            assert_eq!(tray.wheels[toy].lift, 1.);
            r.kit[0].ready = false;
            r.stage = Phase::Map;
            tray.tick(&r);
            assert_eq!(tray.wheels[toy].lift, 0.);
            r.stage = Phase::Box;
        }
    }
}
