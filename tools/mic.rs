//! Measurements for the matching audio audition. The executable receives only
//! the pad presses. Keep a second copy of the input signals to the mixer so
//! a weak landmark can be distinguished from an absent mechanical event.
use crate::{
    powertrain::Voice,
    race::{Phase, Race},
};
use std::fmt::Write;

pub struct Mic {
    voices: [Voice; 2],
    pub log: String,
}

impl Default for Mic {
    fn default() -> Self {
        Self{voices: Default::default(), log: "frame,seat,time,toy,d,kmh,gear,shaft,drive,load,gas,wheel,pull,shift,rpm,spin,corner,brake,roll,air,flame,scrape,flight,cloth,bumps,rival,pan,limit\n".into()}
    }
}
impl Mic {
    pub fn tick(&mut self, r: &Race) {
        for (i, v) in self.voices.iter_mut().enumerate() {
            v.tick(r, i);
        }
    }
    pub fn frame(&mut self, frame: i32, r: &Race) {
        if !matches!(r.stage, Phase::Grid | Phase::Run) {
            return;
        }
        for (i, v) in self.voices[..r.humans()].iter().enumerate() {
            let p = &r.players[i];
            let u = p.power;
            let clock = if r.stage == Phase::Grid {
                -r.countdown
            } else {
                r.elapsed
            };
            let k = r.kit[i];
            let rpm = k.motor().engine.idle * 1.8_f32.powf(v.rpm);
            write!(
                self.log,
                "{frame},{i},{clock:.4},{},{:.1},{:.1},{},{:.0}",
                k.model(),
                p.d,
                p.speed * 3.6,
                v.gear + 1,
                u.shaft.rpm
            )
            .unwrap();
            for a in [
                v.drive,
                v.load,
                u.shaft.throttle,
                u.wheel_torque,
                u.pull,
                u.shaft.shift,
                rpm,
                v.spin,
                v.corner,
                v.braking,
                v.roll,
                v.wind,
                v.boost,
                v.scrape,
                v.flight,
                v.road.cloth,
                v.road.bumps as f32,
                v.traffic.level,
                v.traffic.pan,
                k.motor().engine.redline,
            ] {
                write!(self.log, ",{a:.3}").unwrap();
            }
            self.log.push('\n');
        }
    }
}
