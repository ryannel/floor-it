//! Re-run the same short button presses and the same five races, at 120 Hz.
//! The pad replay additionally goes through the native input and renderer.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
mod test_drive;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn go(course: usize) -> Race {
    let mut r = Race {
        course,
        extras: false,
        ..Race::two_players()
    };
    r.kit[0] = Kit::new(0);
    r.kit[1] = Kit::new(0);
    r.start(true);
    while r.stage != Phase::Run {
        r.tick([Input::default(); 2]);
    }
    r.players[0].d = 74.;
    r.players[0].x = -1.;
    r.players[0].speed = 23.;
    r.players[1].d = 28.;
    r.players[1].x = 3.;
    r.players[0].fuel = 1.;
    r
}
fn tick(r: &mut Race, a: Input) {
    r.tick([Input { gas: 1., ..a }, Input::default()]);
}
fn timings() {
    println!(
        "X on a level stretch with Button. Second tap in milliseconds | first change (tick) | repeated | peak | air time"
    );
    for delay in [0, 5, 12, 18, 24, 36, 48, 60, 78, 87, 93] {
        let mut r = go(0);
        let mut peak = 0f32;
        let mut reps = 0;
        let mut first = 0;
        let mut air = 0;
        for t in 0..192 {
            let b = r.players[0];
            tick(
                &mut r,
                Input {
                    setup: t == 0 || t == delay,
                    ..Input::default()
                },
            );
            let p = r.players[0];
            peak = peak.max(p.height);
            if first == 0 && p.height > 0. {
                first = t + 1;
            }
            if p.launches > b.launches {
                reps += 1;
            }
            if p.air > 0. {
                air += 1;
            }
        }
        println!(
            "{:5.0} ms   {first:3}   {reps}    {peak:5.2}   {:.3}s",
            delay as f32 * 1000. * STEP,
            air as f32 * STEP
        );
    }
    for duration in [1, 8, 24, 120, 240] {
        let mut r = go(0);
        let mut ctrl = r.clone();
        let mut burn = 0;
        let mut max = 0f32;
        let mut n = 0;
        for t in 0..240 {
            let prev = r.players[0].burn;
            tick(&mut ctrl, Input::default());
            tick(
                &mut r,
                Input {
                    a: t < duration,
                    ..Input::default()
                },
            );
            let p = r.players[0];
            let other = ctrl.players[0];
            if p.burn {
                burn += 1;
                if !prev {
                    n += 1;
                }
            }
            max = max.max(p.speed - other.speed);
        }
        println!(
            "A held {:4.0} ms | {n} burns, active {:.3} s | peak gain +{max:.2} | distance gained at 2s +{:.2}",
            duration as f32 * STEP * 1000.,
            burn as f32 * STEP,
            r.players[0].d - ctrl.players[0].d
        );
    }
}
fn laps() {
    println!(
        "Mirror Button, two laps, no guests. Both pads use the same button timings, apply throttle and steer their own line."
    );
    for style in ["plain", "hold", "mash", "pick", "tap", "ready"] {
        for course in 0..5 {
            let mut r = Race {
                course,
                extras: false,
                ..Race::two_players()
            };
            r.kit[0] = Kit::new(0);
            r.kit[1] = Kit::new(0);
            r.start(true);
            while r.stage != Phase::Run {
                r.tick([Input::default(); 2]);
            }
            let mut burns = 0;
            let mut active = 0;
            let mut flares = 0;
            let mut interval = 0;
            let mut last_side = 0;
            let mut swaps = 0;
            let mut near = 0;
            let mut last_len = 0;
            let mut m = Vec::<f32>::new();
            for frame in 0..120 * 116 {
                let b = r.players[0];
                let old = r.players[1];
                let key = match style {
                    "ready" => b.charged() && old.charged(),
                    "hold" => true,
                    "tap" => frame % 930 < 9,
                    "mash" => frame % 36 < 9,
                    "pick" => frame % 942 < 140,
                    _ => false,
                };
                let pad = std::array::from_fn(|i| Input {
                    a: key,
                    ..test_drive::pedals(&r, i)
                });
                r.tick(pad);
                let p = r.players[0];
                let q = r.players[1];
                if p.finish.is_some() && q.finish.is_some() {
                    break;
                }
                if p.finish.is_none() {
                    interval += 1;
                    if p.burn && !b.burn {
                        burns += 1;
                    }
                    if p.launches > b.launches {
                        flares += 1;
                    }
                    if p.burn {
                        active += 1;
                        last_len += 1;
                    } else if last_len > 0 {
                        m.push(last_len as f32 * STEP);
                        last_len = 0;
                    }
                }
                let delta = p.d - q.d;
                if delta.abs() < 5. {
                    near += 1;
                }
                if delta.abs() > 1.4 && b.finish.is_none() && old.finish.is_none() {
                    let side = if delta > 0. { 1 } else { -1 };
                    if last_side != 0 && side != last_side {
                        swaps += 1;
                    }
                    last_side = side;
                }
            }
            if last_len > 0 {
                m.push(last_len as f32 * STEP);
            }
            let p = r.players[0];
            let other = r.players[1];
            m.sort_by(f32::total_cmp);
            println!(
                "{style:>5}  {course} | {:>5.1}s | {burns:>2} manual {flares:>2} ramps {:>3.0}% lit | {:>5.2}s median | {:>2}/{:>2} pickups {:>2}/{:>2} hits | {swaps:>2} swaps {:>2.0}% close | gap {:+.3}s",
                p.finish.unwrap_or(200.),
                100. * active as f32 / interval as f32,
                m.get(m.len() / 2).unwrap_or(&0.),
                p.pads,
                other.pads,
                p.hits,
                other.hits,
                100. * near as f32 / interval as f32,
                p.finish.unwrap() - other.finish.unwrap()
            );
        }
    }
}
fn main() {
    timings();
    laps();
}
