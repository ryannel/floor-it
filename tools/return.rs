//! Two-pad recovery and pacing. All 36 pairs (including twins), both seats,
//! each room. Only controls change. Runs use the real 120 Hz race state.
//! This is a measurement of repeatable inputs, not a model of human enjoyment.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
mod test_drive;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn percentile(xs: &[f32], p: f32) -> f32 {
    xs[((xs.len() - 1) as f32 * p).round() as usize]
}
fn main() {
    for course in 0..3 {
        let mut at = vec![];
        let mut speed_limit = 0.0_f32;
        for k in 0..6 {
            for second in 0..6 {
                for seat in 0..2 {
                    let mut r = Race {
                        course,
                        extras: false,
                        ..Race::two_players()
                    };
                    r.kit[seat] = Kit::new(k);
                    r.kit[1 - seat] = Kit::new(second);
                    r.start(true);
                    while r.stage != Phase::Run {
                        r.tick([Input::default(); 2]);
                    }
                    for tick in 0..2600 {
                        let gap = r.players[1 - seat].d - r.players[seat].d;
                        let mut keys = std::array::from_fn(|i| test_drive::pedals(&r, i));
                        if tick < 210 {
                            keys[seat] = Input {
                                brake: 1.,
                                ..Default::default()
                            };
                        } else if gap <= 5. {
                            at.push(tick as f32 * STEP);
                            break;
                        }
                        speed_limit = speed_limit.max(r.players[seat].speed);
                        r.tick(keys)
                    }
                }
            }
        }
        at.sort_by(f32::total_cmp);
        println!(
            "room {course}, under 12s {} / {} after 1.75s brake. p50 {:.3} p95 {:.3} max {:.3}, peak speed {:.3}",
            at.iter().filter(|v| **v <= 12.).count(),
            at.len(),
            percentile(&at, 0.5),
            percentile(&at, 0.95),
            percentile(&at, 1.),
            speed_limit
        )
    }
}
