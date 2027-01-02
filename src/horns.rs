//! A car can answer back, but the sound system has no access to the racing controls.
use crate::race::{Phase, Race};

#[derive(Default)]
pub struct Horns {
    down: [bool; 2],
    next: [f32; 2],
    next_rival: f32,
    reply: Option<(usize, f32)>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Beep {
    pub listener: usize,
    pub source: usize,
    pub toy: usize,
    pub pan: f32,
}

fn close(r: &Race, seat: usize, j: usize) -> Option<(f32, f32)> {
    let a = r.players[seat];
    let b = r.players[j];
    if a.finish.is_some()
        || b.finish.is_some()
        || a.route != b.route
        || a.shortcut != b.shortcut
        || (a.rise(r.track()) - b.rise(r.track())).abs() > 2.1
    {
        return None;
    }
    let dx = b.x - a.x;
    Some(((b.d - a.d).hypot(dx), (dx * 0.192).clamp(-0.74, 0.74)))
}

impl Horns {
    /// Sample at presentation time. Even a one-frame tap between two physics steps is audible.
    pub fn listen(&mut self, r: &Race, before: &Race, down: [bool; 2]) -> [Option<Beep>; 3] {
        let mut events = [None; 3];
        let held = std::mem::replace(&mut self.down, down);
        let stage = r.stage;
        if stage != Phase::Run && stage != Phase::Pause {
            self.reply = None;
            self.next_rival = 5.2;
        }
        // Never carry a trigger held in a previous screen, or a pause-menu key, into a race.
        if r.radio.open || before.radio.open || stage != before.stage {
            return events;
        }
        for i in 0..2 {
            let enabled = match stage {
                Phase::Box => i < r.humans(),
                Phase::Bench => r.bench.owner == i,
                Phase::Grid | Phase::Run => i < r.humans(),
                _ => false,
            };
            if !enabled || !down[i] || held[i] || r.clock < self.next[i] {
                continue;
            }
            self.next[i] = r.clock + 0.425;
            events[i] = Some(Beep {
                listener: i,
                source: i,
                toy: r.kit[i].model(),
                pan: 0.,
            });
            if stage == Phase::Run {
                // Both players have priority. Only one nearby car can answer a call.
                if r.elapsed >= self.next_rival && self.reply.is_none() {
                    self.reply = Some((i, r.elapsed + 1.07));
                } else if let Some((_, due)) = self.reply.as_mut() {
                    *due = r.elapsed + 1.07;
                }
                self.next_rival = self.next_rival.max(r.elapsed + 3.);
            }
        }
        if stage != Phase::Run || r.course != 0 {
            return events;
        }
        let answering = if let Some((i, at)) = self.reply {
            if r.elapsed < at {
                return events;
            }
            self.reply = None;
            Some(i)
        } else if r.elapsed < self.next_rival {
            return events;
        } else {
            None
        };

        let mut nearest = if answering.is_some() { 7.4 } else { 3.8 };
        for i in 0..r.humans() {
            if answering.is_some_and(|seat| seat != i) {
                continue;
            }
            for j in r.humans()..r.active() {
                let other = r.players[j];
                if answering.is_none() {
                    // A cheeky toot when a faster toy actually draws level, once for the room.
                    if before.players[j].d >= before.players[i].d
                        || other.d < r.players[i].d
                        || other.speed < r.players[i].speed + 3.35
                    {
                        continue;
                    }
                }
                if let Some((distance, pan)) = close(r, i, j)
                    && distance < nearest
                {
                    nearest = distance;
                    events[2] = Some(Beep {
                        listener: i,
                        source: j,
                        toy: r.kit[j].model(),
                        pan,
                    });
                }
            }
        }
        if let Some(beep) = events[2] {
            self.next_rival = r.elapsed + 8.5 + (beep.toy % 5) as f32 * 0.78;
        }
        events
    }
}

/// A pair can stay touching through many solver passes. Play only a new approach.
/// The contact is kept on the car with the skirt, so that two listeners hear one thump.
pub fn rubber(r: &Race, before: &Race) -> Option<Beep> {
    let mut best = 8.6;
    let mut out = None;
    for j in 0..r.active() {
        let now = r.players[j].skirt;
        if now.count == before.players[j].skirt.count {
            continue;
        }
        for i in 0..r.humans() {
            if let Some((distance, pan)) = close(r, i, j)
                && distance < best
            {
                best = distance;
                out = Some(Beep {
                    listener: i,
                    source: j,
                    toy: r.kit[j].model(),
                    pan,
                });
            }
        }
    }
    out
}
