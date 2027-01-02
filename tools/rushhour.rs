//! Rehearse traffic in a whole room. Keeps the same two external controllers
//! as the two-player tests, visits the normal grid and both crowd sizes.
//! Compile with --cfg test to enable the same overlap measurement as the
//! narrow-ruler test. No diagnostic state is added to the release game.
#![allow(dead_code, unused_imports)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use race::*;

fn field(size: usize, heat: usize, pair: usize, pace: Pace) {
    let mut r = Race {
        pace,
        heat: heat as u32,
        field: size,
        ..Race::two_players()
    };
    r.kit[0] = Kit::new(pair * 2);
    r.kit[1] = Kit::new(pair * 2 + 1);
    r.start(true);
    let mut input: [Brain; 2] = std::array::from_fn(|i| Brain::start(r.heat, i, r.kit[i]));
    let w = r.track();
    let diagnostic = std::env::args()
        .nth(2)
        .and_then(|s| s.parse::<usize>().ok());
    let mut worst = 0_f32;
    let mut hard = 0;
    let mut long = 0;
    let mut pairs = [[0_u32; SLOTS]; SLOTS];
    let mut where_at = 0.;
    let mut slot = 0;
    let mut time = 0.;
    let mut touched = 0;
    let mut below = 0;
    let mut slow = [0; SLOTS];
    let mut gaps = 0_f32;
    let mut last_time = 0.;
    let mut order = 0;
    let mut swings = 0;
    for frame in 0..120 * 138 {
        let keys = std::array::from_fn(|i| input[i].drive(&r, i).0);
        r.tick(keys);
        if r.stage == Phase::Results {
            break;
        }
        if r.stage != Phase::Run {
            continue;
        }
        let mut at = [glam::Vec3::ZERO; SLOTS];
        for i in 0..size {
            let p = &r.players[i];
            if p.finish.is_some() {
                continue;
            }
            let pose = p.frame(w);
            at[i] = pose.at + glam::Vec3::Y * p.rise(w);
            if diagnostic.is_some()
                && (p.d > 12. && p.speed < 3.
                    || frame % 2 == 0 && (w.wrap(p.d) - w.cut_limits().0).abs() < 7.)
            {
                println!(
                    "LANE,{:.3},{i},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{},{},{},{:.2}",
                    r.elapsed,
                    w.wrap(p.d),
                    p.x,
                    p.dx,
                    p.speed,
                    p.yaw,
                    pose.at.x,
                    pose.at.z,
                    at[i].y,
                    p.shortcut,
                    p.contact.tag,
                    r.kit[i].toy,
                    r.kit[i].footprint()[0]
                );
            }
            if p.d > 12. && p.speed < 3. {
                slow[i] += 1;
                below = below.max(slow[i]);
            } else {
                slow[i] = 0;
            }
            for j in 0..i {
                let b = &r.players[j];
                if let Some(code) = diagnostic
                    && code == i * 100 + j
                    && frame % 5 == 0
                {
                    let overlap = bodies::penetration(w, (p, r.kit[i]), (b, r.kit[j]));
                    println!(
                        "OBJ,{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{overlap:.2},{:.2},{:.2},{:.2},{:.2},{:.2},{:.2}",
                        r.elapsed,
                        p.d,
                        b.d,
                        p.x,
                        b.x,
                        p.speed,
                        b.speed,
                        p.vy,
                        b.vy,
                        at[i].y,
                        at[j].y,
                        p.d - b.d,
                        p.dx,
                        b.dx,
                        p.yaw,
                        b.yaw,
                        r.brains[i].aim,
                        r.brains[j].aim
                    );
                }
                if b.finish.is_some()
                    || p.route * b.route < 0
                    || p.shortcut != b.shortcut
                    || at[i].y + 0.001 >= at[j].y + r.kit[j].roof(0)
                    || at[j].y + 0.001 >= at[i].y + r.kit[i].roof(0)
                    || at[i].distance_squared(at[j]) > 19.
                {
                    pairs[i][j] = 0;
                    continue;
                }
                let amount = bodies::penetration(w, (p, r.kit[i]), (b, r.kit[j]));
                if amount > 0.001 {
                    touched += 1
                }
                if amount > 0.18 {
                    hard += 1;
                    pairs[i][j] += 1;
                    long = long.max(pairs[i][j]);
                } else {
                    pairs[i][j] = 0;
                }
                if amount > worst {
                    worst = amount;
                    where_at = w.wrap(p.d);
                    time = r.elapsed;
                    slot = 100 * i + j;
                }
            }
        }
        let a = r.players[0].d - r.players[1].d;
        if r.players[0].finish.is_none() && r.players[1].finish.is_none() {
            if a.abs() < 13. {
                gaps += STEP;
            }
            if a.abs() > 2.01 && order != a.signum() as i32 && r.elapsed - last_time > 0.37 {
                if order != 0 {
                    swings += 1
                }
                order = a.signum() as i32;
                last_time = r.elapsed;
            }
        }
        if frame % 127 == 0 {
            assert!(r.players[..size].iter().all(|p| p.frame(w).at.is_finite()))
        }
    }
    let cars = &r.players[..size];
    let fin = cars.iter().filter(|p| p.finish.is_some()).count();
    let roofs = cars.iter().map(|p| p.rub.roofs).sum::<u32>();
    let hits = cars.iter().map(|p| p.rub.count).sum::<u32>();
    let walls = cars.iter().map(|p| p.contact.count).sum::<u32>();
    let resets = cars.iter().map(|p| p.contact.resets).sum::<u32>();
    let span = r.first_finish;
    println!(
        "{size},{heat},{pair},{},{fin},{span:.2},{:.2},{gaps:.2},{swings},{hits},{walls},{resets},{touched},{hard},{long},{below},{worst:.3},{where_at:.2},{slot},{time:.2},{roofs}",
        pace as u8, r.elapsed
    );
}
fn main() {
    if std::env::args().nth(2).is_some() {
        let event: usize = std::env::args().nth(1).unwrap().parse().unwrap();
        field(
            [8, 12, 20][event % 3],
            event / 27,
            event / 3 % 3,
            [Pace::Easy, Pace::Club, Pace::Quick][event / 9 % 3],
        );
        return;
    }
    let count = std::env::args()
        .nth(1)
        .and_then(|n| n.parse().ok())
        .unwrap_or(1);
    println!(
        "size,heat,pair,pace,fin,first,last,near,passes,hits,walls,resets,overlap,deep,long,below,worst,location,slot,time,roofs"
    );
    let runs: Vec<_> = (0..4)
        .map(|id| {
            std::thread::spawn(move || {
                for event in (id..count * 27).step_by(4) {
                    field(
                        [8, 12, 20][event % 3],
                        event / 27,
                        event / 3 % 3,
                        [Pace::Easy, Pace::Club, Pace::Quick][event / 9 % 3],
                    );
                }
            })
        })
        .collect();
    for job in runs {
        job.join().unwrap()
    }
}
