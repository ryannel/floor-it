//! The wind-up train runs once each lap. The first toy winds it;
//! everyone sees the same crossing, even in separate cameras.
use super::{Driver, Kit, Race, STEP};
use crate::track::{RAIL, Track};

// Last useful steering cue before the train ramp.
pub fn commit(w: &Track) -> f32 {
    let jump = w
        .jumps
        .iter()
        .find(|j| j.lip < RAIL && j.lip > RAIL - 12.)
        .expect("crossing ramp");
    // Give the driver the length of a car to line up before the low side rails.
    jump.lip - jump.ramp - 3.85
}

pub const WIND: f32 = 55.;
const STEP_OUT: f32 = 15.81;
pub const SIGNS: f32 = 71.;
const RUN: f32 = 8.33;
const PITCH: f32 = 5.36;
pub const DEPOT: f32 = 19.5;
// The faces of the two rubber stops are 22.541 m from the crossing.
// Hide a car inside the depot before the outermost coupler reaches them.
pub const SPAN: f32 = DEPOT + 0.25;

#[derive(Clone, Copy, Debug)]
pub struct Railway {
    pub lap: i32,
    pub time: f32,
}
impl Default for Railway {
    fn default() -> Self {
        Self { lap: -1, time: -1. }
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Passage {
    pub snoozed: bool,
    pub rewinds: u8,
    pub choice: i8, // -1 loft, +1 express
    pub checked: bool,
    pub vaulted: bool,
    pub express: u8,
    pub jumps: u8,
    pub knocks: u8,
}
impl Railway {
    pub fn tick(&mut self, lead: f32, w: &Track) {
        if w.id != 0 {
            return;
        }
        if self.lap >= 0 {
            self.time = (self.time + STEP).min(8.)
        }
        let lap = (lead / w.length).floor() as i32;
        if lap > self.lap && lead > 0. && w.wrap(lead) >= RAIL - WIND {
            self.lap = lap;
            self.time = 0.;
        }
    }
    pub fn sign(self) -> f32 {
        if self.lap % 2 == 0 { 1. } else { -1. }
    }
    pub fn along(self, index: usize, look: f32) -> f32 {
        (-STEP_OUT + (self.time + look) * RUN - index as f32 * PITCH) * self.sign()
    }
    pub fn visible(self, index: usize) -> bool {
        self.lap >= 0 && self.along(index, 0.).abs() < SPAN
    }
    pub fn warning(self) -> bool {
        self.lap >= 0 && self.along(1, 0.) * self.sign() < 10.8
    }
    pub fn speed(self) -> f32 {
        RUN
    }
    pub fn near(self, look: f32, x: f32, clearance: f32) -> bool {
        (0..2).any(|j| {
            (x - self.along(j, look)).abs() < (if j == 0 { 2.52 } else { 2.24 }) + clearance
        })
    }
    pub fn alert(self, p: &Driver, w: &Track) -> bool {
        if w.id != 0 || p.finish.is_some() || p.d < 0. {
            return false;
        }
        let lap = (p.d / w.length).floor() as i32;
        let s = w.wrap(p.d);
        s > RAIL - SIGNS && s < RAIL - 4. && (self.lap < lap || self.lap == lap && self.warning())
    }
    pub fn interact(self, p: &mut Driver, k: Kit, w: &Track) {
        if w.id != 0
            || p.trip.checked
            || self.lap < 0
            || self.lap != (p.d / w.length).floor() as i32
        {
            return;
        }
        let d = w.wrap(p.d) - RAIL;
        // A wheelset reaches the crossing just before its centre. Check the
        // engine and wagon separately so the collision follows the wood.
        if !(-2.01..2.63).contains(&d) {
            return;
        }
        let shoulder = if k.setup().style == super::handling::Style::Red {
            0.56
        } else {
            0.74
        };
        let over = |j, r: f32| self.visible(j) && (self.along(j, 0.) - p.x).abs() < r + shoulder;
        let engine = over(0, 2.52);
        if engine || over(1, 2.24) {
            let roof = if engine { 2.98 } else { 2.38 };
            if p.height >= roof && !p.climbing {
                p.trip.vaulted = true
            } else {
                p.trip.checked = true;
                if p.bump(self.sign() * 8.9, 0.69 * k.setup().armour()) {
                    p.trip.knocks += 1;
                    p.struck = super::Impact::Rail;
                    p.message("Toot toot!");
                }
                return;
            }
        }
        if d >= 2.05 {
            p.trip.checked = true;
            if p.trip.vaulted {
                p.trip.jumps += 1;
                p.charge(0.083);
                p.pad_flash = 0.49;
                p.message("Over the train!");
            } else if self.warning() && p.grounded() && self.near(0., p.x, 2.38) {
                p.charge(0.104);
                p.pad_flash = 0.49;
                p.message("Just made it!");
            }
        }
    }
}

impl Race {
    pub fn station_warning(&self, p: &Driver) -> bool {
        self.train.alert(p, self.track())
    }
}
