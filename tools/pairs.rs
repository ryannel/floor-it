//! Two different driving styles. Each combination swaps starting sides with
//! the same cars. The active driver uses public track cues and a timed boost.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
mod test_drive;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn racing(r: &Race, i: usize) -> Input {
    let p = r.players[i];
    let w = r.track();
    let s = w.wrap(p.d);
    let mut aim = p.x.signum() * 1.8;
    if w.id < 3 {
        aim = (w.bend(s + 9.) * 84.).clamp(-3.9, 3.9);
    }
    if (w.fork - 23.0..w.merge).contains(&s) {
        aim = if p.d < w.length { -3.71 } else { 3.71 };
    }
    if w.id == 0 && (w.bridge - 15.0..w.bridge + 47.).contains(&s) {
        aim = if r.crossing(p) || p.d < r.players[1 - i].d - 2. || p.shortcut {
            3.69
        } else {
            -2.95
        };
    }
    if r.paw_warning(p) {
        aim = 1.42;
    }
    let piece = r.obstacle_ahead(p);
    if let Some(a) = piece {
        aim = a.clean_x();
    }
    Input {
        x: test_drive::lane(r, i, aim),
        y: if w.id == 3 {
            piece.map_or((r.elapsed * 1.12).sin() * 0.32, |gate| gate.y / 3.97)
        } else {
            0.
        },
        gas: 1.,
        a: p.charged()
            && r.elapsed > 1.
            && (w
                .frame(p.d, p.x)
                .forward
                .dot(w.frame(p.d + 10., p.x).forward)
                > 0.937
                || p.tow > 0.16
                || p.d > r.distance() - 49.),
        ..Input::default()
    }
}
fn main() {
    println!("Two-player mixed practice runs. Both pads apply throttle and steer. No guests.");
    println!(
        "All 30 assignments of different cars, each from both starting positions. Finishing gaps are absolute seconds."
    );
    for style in 0..4 {
        println!(
            "{} against an active driver",
            ["No boost", "Occasional A", "Hold A", "A on the straight"][style]
        );
        let mut total = vec![];
        let mut wins = 0;
        let mut sides = [0; 2];
        for course in 0..5 {
            let mut gaps = vec![];
            let mut novice = 0;
            for k in 0..6 {
                for other in 0..6 {
                    if k == other {
                        continue;
                    }
                    for seat in 0..2 {
                        let mut r = Race {
                            course,
                            extras: false,
                            ..Race::two_players()
                        };
                        r.kit[seat] = Kit::new(k);
                        r.kit[1 - seat] = Kit::new(other);
                        r.start(true);
                        let mut keys = [Input::default(); 2];
                        for frame in 0..115 * 120 {
                            if frame % 4 == 0 {
                                let p = r.players[seat];
                                keys[seat] = test_drive::pedals(&r, seat);
                                keys[seat].a =
                                    r.stage == Phase::Run
                                        && match style {
                                            0 => false,
                                            1 => r.elapsed % 6.8 < 0.23,
                                            2 => true,
                                            _ => {
                                                p.charged()
                                                    && r.elapsed > 1.3
                                                    && (r.track().frame(p.d, p.x).forward.dot(
                                                        r.track().frame(p.d + 10., p.x).forward,
                                                    ) > 0.956
                                                        || p.d > r.distance() - 48.)
                                            }
                                        };
                                keys[1 - seat] = if r.stage == Phase::Run {
                                    racing(&r, 1 - seat)
                                } else {
                                    Input::default()
                                };
                            }
                            r.tick(keys);
                            if r.stage == Phase::Results {
                                break;
                            }
                        }
                        assert_eq!(r.stage, Phase::Results);
                        let margin =
                            r.players[seat].finish.unwrap() - r.players[1 - seat].finish.unwrap();
                        if margin < 0. {
                            novice += 1;
                            sides[seat] += 1;
                        }
                        gaps.push(margin.abs());
                    }
                }
            }
            gaps.sort_by(f32::total_cmp);
            wins += novice;
            println!(
                "  {:<17} simple wins {:>2}/60   gap p50 {:.3}   p95 {:.3}",
                track::TRACKS[course].name,
                novice,
                gaps[29],
                gaps[56]
            );
            total.extend(gaps);
        }
        total.sort_by(f32::total_cmp);
        println!(
            "  All                simple wins {wins}/300    p50 {:.3}   p95 {:.3}    P1/P2 {}/{}",
            total[149], total[284], sides[0], sides[1]
        );
    }
}
