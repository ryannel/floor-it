//! Physical touch pads in the bedroom. One alarm for the room, one rewind
//! per passing toy. Both are contacts in track space, with no new buttons.
use super::{Driver, Race};
use crate::track::{REWIND, SNOOZE, Track};

#[derive(Debug, Copy, Clone, Default)]
pub struct Morning {
    /// Time of the actual press. Both cameras and the sound desk see it.
    pub snoozed: Option<f32>,
    pub by: Option<usize>,
    // Real press times on the left and right cassette keys.
    rewind: [Option<f32>; 2],
}
impl Morning {
    pub fn asleep(&self) -> bool {
        self.snoozed.is_some()
    }

    pub fn rewind_age(&self, side: f32, now: f32) -> Option<f32> {
        let age = now - self.rewind[usize::from(side > 0.)]?;
        (0.0..0.368).contains(&age).then_some(age)
    }

    pub fn press(
        &mut self,
        w: &Track,
        i: usize,
        p: &mut Driver,
        before: f32,
        clock: f32,
        locked: bool,
    ) {
        if w.id != 0 || p.finish.is_some() || !p.grounded() || p.d <= before {
            return;
        }
        let [switch, x] = SNOOZE;
        let s = w.wrap(p.d);
        let lap = (p.d / w.length).floor() as i32;
        // The switch is only powered when the display clicks over to 7.
        if lap == 1
            && !locked
            && !self.asleep()
            && before < w.length + switch
            && s >= switch
            && (p.x - x).abs() <= 1.93
        {
            self.by = Some(i);
            self.snoozed = Some(clock);
            p.trip.snoozed = true;
            p.message("Shhh... Cat asleep!");
            p.charge(0.103);
        }
        // The active key changes from side A to side B. Crossing is edge
        // triggered so a parked or spinning car can't farm a second refund.
        if s >= REWIND && before < REWIND + lap as f32 * w.length && (p.x - key(lap)).abs() < 2.43 {
            self.rewind[usize::from(key(lap) > 0.)] = Some(clock);
            p.trip.rewinds += 1;
            p.charge(0.13);
            p.message("Boost charge!");
        }
    }
}

pub fn key(lap: i32) -> f32 {
    if lap == 0 { -3.51 } else { 3.51 }
}
impl Race {
    pub fn second_side(&self) -> bool {
        self.course == 0
            && self.players[..self.active()]
                .iter()
                .any(|p| p.d >= self.track().length)
    }
    pub fn ringing(&self) -> bool {
        self.second_side() && !self.morning.asleep() && self.paw_lap < 1
    }
}
