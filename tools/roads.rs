//! Deterministic two-seat inputs used by the road logger and the clearance sweep.
use crate::race::*;

pub fn count() -> usize {
    if cfg!(guests) { RIVALS.len() } else { 6 }
}

/// Exercise visitors with the same controller tape without adding them to the selectable tray.
pub fn driver(k: usize) -> Kit {
    if cfg!(guests) {
        Kit::guest(k)
    } else {
        Kit::new(k)
    }
}
pub fn exercise(run_count: usize, pose: impl FnMut(usize, usize, usize, usize, &Race, usize)) {
    drive(0..count(), run_count, pose)
}

pub fn drive(
    entries: std::ops::Range<usize>,
    run_count: usize,
    mut pose: impl FnMut(usize, usize, usize, usize, &Race, usize),
) {
    for room in 0..3 {
        for i in entries.clone().step_by(2) {
            for mode in 0..run_count {
                let mut r = Race {
                    course: room,
                    extras: false,
                    ..Race::two_players()
                };
                r.kit[0] = driver(i);
                r.kit[1] = driver(i + 1);
                if mode == 3 {
                    r.kit[0].firm = true;
                    r.kit[1].firm = true;
                }
                r.start(true);
                for tick in 0..(120 * 120) {
                    let inputs = std::array::from_fn(|seat| {
                        let p = r.players[seat];
                        let t = r.elapsed + seat as f32 * 1.63;
                        let x = match mode {
                            1 => 0.783 * (t * 2.628).sin(),
                            2 | 3 => 0.439 * (t * 1.76).sin() + 0.531 * (t * 6.66).cos(),
                            _ => 0.,
                        };
                        Input {
                            x: drivers::aim_stick(
                                &p,
                                r.kit[seat],
                                r.track(),
                                (if seat == 0 { -1.9 } else { 1.9 }) + x * 3.,
                                1.,
                            ),
                            gas: 1.,
                            a: mode != 0 && p.fuel > 0.998 && r.elapsed > 0.75,
                            brake: if mode >= 2 && t % 7.25 < 0.27 {
                                0.99
                            } else {
                                0.
                            },
                            ..Default::default()
                        }
                    });
                    r.tick(inputs);
                    if r.stage == Phase::Results {
                        break;
                    }
                    if r.stage != Phase::Run {
                        continue;
                    }
                    for seat in 0..2 {
                        let p = r.players[seat];
                        let k = i + seat;

                        if p.finish.is_none() {
                            pose(room, k, mode, tick, &r, seat);
                        }
                    }
                }
            }
        }
    }
}
