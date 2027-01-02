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
    for mode in 0..3 {
        println!(
            "{} • 1.75 s held brake on the grid, then both pads steer under throttle",
            [
                "Coast after release",
                "Tap when charged",
                "Tap when charged vs active rival"
            ][mode]
        );
        println!(
            "Room | back within 5 units | by 12 s | wins | release gap | finish p50 / p95 | typical bursts | shortest quiet interval"
        );
        for course in 0..5 {
            let mut wins = 0;
            let mut near = 0;
            let mut early = 0;
            let mut gaps = vec![];
            let mut first = vec![];
            let mut burns = vec![];
            let mut quiet = 100_f32;
            for k in 0..6 {
                for other in 0..6 {
                    for seat in 0..2 {
                        let mut r = Race {
                            course,
                            extras: false,
                            ..Race::two_players()
                        };
                        r.kit[seat] = Kit::new(k);
                        r.kit[1 - seat] = Kit::new(other);
                        r.start(true);
                        while r.stage != Phase::Run {
                            r.tick([Input::default(); 2]);
                        }
                        let mut regained = None;
                        let mut charged_at = [None; 2];
                        let mut cooldown = [None; 2];
                        let mut keys = [Input::default(); 2];
                        let release = 210;
                        for frame in 0..(120 * 119) {
                            let gap = r.players[1 - seat].d - r.players[seat].d;
                            if frame == release {
                                assert!(gap > 16. && r.players[seat].speed < 0.01);
                                first.push(gap);
                            }
                            if frame >= release
                                && gap <= 5.
                                && regained.is_none()
                                && r.players[1 - seat].finish.is_none()
                            {
                                regained = Some(frame);
                            }
                            if frame % 4 == 0 || frame == release {
                                for i in 0..2 {
                                    let p = r.players[i];
                                    let active = mode == 2 && seat != i;
                                    let wait = seat == i && frame < release;
                                    keys[i] = if wait {
                                        Input {
                                            brake: 1.,
                                            ..Default::default()
                                        }
                                    } else if active {
                                        r.bot(i)
                                    } else {
                                        test_drive::pedals(&r, i)
                                    };
                                    keys[i].a = false;
                                    // Allow 0.23 to 0.57 s to notice a full meter. The
                                    // other driver picks a racing line and manages boost.
                                    if mode > 0 && p.charged() && !wait {
                                        let reaction = 28
                                            + ((r.kit[i].toy * 7 + frame / 41 + course * 3) % 41);
                                        let tap = charged_at[i].get_or_insert(frame + reaction);
                                        if frame >= *tap {
                                            keys[i].a = true;
                                            charged_at[i] = None;
                                        }
                                    } else {
                                        charged_at[i] = None;
                                    }
                                }
                            }
                            let prior = r.players;
                            r.tick(keys);
                            for i in 0..2 {
                                let p = r.players[i];
                                if !p.burn && prior[i].burn {
                                    cooldown[i] = Some(frame);
                                }
                                if p.burn
                                    && !prior[i].burn
                                    && let Some(s) = cooldown[i]
                                {
                                    quiet = quiet.min((frame - s) as f32 * STEP);
                                }
                            }
                            if r.players[..2].iter().all(|p| p.finish.is_some()) {
                                break;
                            }
                        }
                        let a = r.players[seat].finish.expect("trailer DNF");
                        let b = r.players[1 - seat].finish.expect("other DNF");
                        gaps.push((a - b).abs());
                        burns.push(r.players[seat].bursts as f32);
                        wins += usize::from(a < b);
                        near += usize::from(regained.is_some());
                        early += usize::from(regained.is_some_and(|f| f <= 12 * 120));
                    }
                }
            }
            for data in [&mut gaps, &mut burns, &mut first] {
                data.sort_by(f32::total_cmp);
            }
            println!(
                "{:<18} {near:02}/72 {early:02}/72 {wins:02}/72    {:5.2}   {:.3}s / {:.3}s    {:.0}    {}",
                track::TRACKS[course].name,
                percentile(&first, 0.5),
                percentile(&gaps, 0.5),
                percentile(&gaps, 0.95),
                percentile(&burns, 0.5),
                if quiet < 99. {
                    format!("{quiet:.2}s")
                } else {
                    "--".into()
                }
            );
        }
    }
}
