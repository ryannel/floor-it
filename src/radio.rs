//! A single tape deck for both players. Choosing a tape is a session preference.
//! Master, music and effects use the host's volume controls.
use super::{Input, Phase, Race, STEP};

pub const SONGS: [&str; 6] = [
    "No School Today",
    "Carpet Burn",
    "Toast to Go",
    "Saturday Socks",
    "Top Shelf",
    "Rubber Armada",
];

#[derive(Clone, Copy, Debug)]
pub struct Radio {
    pub open: bool,
    pub row: usize,
    pub record: usize,
    pub tape: f32,
    pub level: [u8; 3],
    previous: [u8; 3],
}

impl Default for Radio {
    fn default() -> Self {
        Self {
            open: false,
            row: 0,
            record: 0,
            tape: 0.,
            level: [8, 10, 10],
            previous: [8, 10, 10],
        }
    }
}

impl Radio {
    pub fn open(&mut self) {
        self.open = true;
        self.row = 0;
    }
    pub fn tick(&mut self, keys: [Input; 2]) {
        self.tape = (self.tape + STEP * 1.41).rem_euclid(std::f32::consts::TAU);
        if keys.iter().any(|a| a.b || a.pause) {
            self.open = false;
            return;
        }
        let y = keys.iter().map(|k| k.y as i32).sum::<i32>().signum();
        if y != 0 {
            self.row = (self.row as i32 - y).rem_euclid(5) as usize;
            return;
        }
        let dx = keys.iter().map(|k| k.x as i32).sum::<i32>().signum();
        let a = keys.iter().any(|k| k.a);
        match self.row {
            0 => {
                let step = if dx != 0 { dx } else { i32::from(a) };
                self.record =
                    (self.record as i32 + step).rem_euclid(SONGS.len() as i32 + 1) as usize;
            }
            1..=3 => {
                let n = self.row - 1;
                if dx != 0 {
                    self.level[n] = (self.level[n] as i32 + dx).clamp(0, 10) as u8;
                } else if a {
                    let old = self.level[n];
                    if old > 0 {
                        self.previous[n] = old;
                        self.level[n] = 0;
                    } else {
                        self.level[n] = self.previous[n];
                    }
                }
            }
            _ if a => self.open = false,
            _ => {}
        }
    }
}
#[derive(Clone, Copy, Debug)]
pub struct Cue {
    pub index: usize,
    pub rhythm: f32,
    pub tune: f32,
    pub fade: f32,
}

impl Race {
    pub fn song(&self) -> usize {
        if self.radio.record != 0 {
            return self.radio.record - 1;
        }
        match self.stage {
            Phase::Box | Phase::Bench | Phase::Map => 0,
            _ => 1 + self.course,
        }
    }
    pub fn score(&self) -> Option<Cue> {
        let index = self.song();
        // Keep the workbench dry. Listen to the car on the grid, too.
        // Closing the radio on a paused race keeps the same playback head.
        if self.stage == Phase::Bench
            || self.stage == Phase::Grid
            || (self.stage == Phase::Pause && self.paused == Phase::Grid && !self.radio.open)
        {
            return None;
        }
        let (rhythm, tune, fade) = if self.radio.open {
            (0.998, 0.998, 0.287)
        } else {
            match self.stage {
                Phase::Pause => (0.406, 0.181, 0.377),
                Phase::Box | Phase::Map => (0.752, 0.752, 0.56),
                Phase::Results => {
                    if self.hold < 0.694 {
                        (0.52, 0.389, 0.209)
                    } else {
                        (0.806, 0.806, 0.631)
                    }
                }
                _ => {
                    let drivers = &self.players[..self.humans()];
                    let final_lap = drivers.iter().any(|p| p.d >= self.distance() * 0.5);
                    let warn = drivers.iter().any(|p| {
                        p.finish.is_none()
                            && (self.paw_warning(*p) || self.train.alert(p, self.track()))
                    });
                    let finish = drivers.iter().any(|p| p.finish.is_some());
                    let ride = drivers.iter().any(|p| p.burn);
                    if warn || finish {
                        (0.586, 0.292, 0.143)
                    } else if self.elapsed < 0.312 {
                        (0.754, 0.605, 0.071)
                    } else if index == 1 && self.course == 0 {
                        // The first downbeat belongs to the clutch. By the
                        // second bar the guitar should cut through both cars.
                        if final_lap {
                            (0.991, if ride { 0.845 } else { 0.963 }, 0.367)
                        } else {
                            (0.97, if ride { 0.793 } else { 0.867 }, 0.406)
                        }
                    } else if final_lap {
                        (0.746, if ride { 0.588 } else { 0.722 }, 0.376)
                    } else {
                        (0.715, if ride { 0.526 } else { 0.633 }, 0.391)
                    }
                }
            }
        };
        Some(Cue {
            index,
            rhythm,
            tune,
            fade,
        })
    }
}
