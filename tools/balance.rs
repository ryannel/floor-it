//! Gentle-start balance checks. Race each pair on every course from both controller positions.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;
fn main() {
    println!(
        "Input | firsts / races | human podiums | average 1st human gap | typical winning margin between people"
    );
    for play in 0..4 {
        let mut count = 0;
        let mut win = 0;
        let mut podium = 0;
        let mut delay = 0.;
        let mut gaps = vec![];
        for course in 0..5 {
            for t in 0..6 {
                for v in 0..6 {
                    if v == t {
                        continue;
                    }
                    let mut r = Race {
                        course,
                        extras: true,
                        ..Race::default()
                    };
                    r.kit[0] = Kit::new(t);
                    r.kit[1] = Kit::new(v);
                    r.start(true);
                    for _ in 0..120 * 115 {
                        let keys = std::array::from_fn(|i| {
                            let p = r.players[i];
                            let mut a = Input::default();
                            let phase = r.elapsed + i as f32 * 1.1;
                            if r.stage != Phase::Run {
                                return a;
                            }
                            match play {
                                0 => {}
                                1 => a.a = phase % 6.8 < 0.23,
                                2 => a.a = true,
                                _ => {
                                    a.a = p.charged() && phase > 1.1;
                                    a.b = p.trick_cd <= 0. && r.elapsed > 3.5 + i as f32;
                                    let bot = r.bot(i);
                                    a.x = bot.x;
                                    a.y = bot.y;
                                }
                            }
                            a
                        });
                        r.tick(keys);
                        if r.stage == Phase::Results {
                            break;
                        }
                    }
                    assert_eq!(r.stage, Phase::Results);
                    count += 1;
                    let order = r.sorted();
                    if order[0] < 2 {
                        win += 1;
                    }
                    if order[..3].iter().any(|&i| i < 2) {
                        podium += 1;
                    }
                    let times = r.players.map(|p| p.finish.unwrap_or(100.));
                    let first = times[order[0]];
                    delay += times[0].min(times[1]) - first;
                    gaps.push((times[0] - times[1]).abs());
                }
            }
        }
        gaps.sort_by(|a, b| a.total_cmp(b));
        println!(
            "{:17} {:>3}/{count} ({:>4.1}%)    {podium:3}      {:.3} s     {:.3} s",
            ["coast", "occasional boost", "hold A", "active"][play],
            win,
            win as f32 * 100. / count as f32,
            delay / count as f32,
            gaps[gaps.len() / 2]
        );
    }
}
