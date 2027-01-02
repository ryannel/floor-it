//! Drive the real routes with a field. Look for stuck entrants, step changes
//! at splits, cars far off course, and drift angles that won't settle.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
mod test_drive;
#[path = "../src/track.rs"]
mod track;
use race::*;
use std::io::Write;
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let mut out = std::io::BufWriter::new(std::io::stdout());
    writeln!(out,"room,heat,mode,seat,name,finish,d,peakx,at,slow,paused,stuck,dx,roll,air,walls,sliding,switch,hits,place,speed,x,rest,clock,pin,ground,back,gas,resets").unwrap();
    let which = |s: &str| {
        args.iter()
            .find_map(|a| a.strip_prefix(s)?.parse::<usize>().ok())
    };
    let trace = which("trace=");
    let num = which("n=").unwrap_or(1);
    let cup = args.iter().any(|a| a == "cup");
    for id in 0..5 {
        if which("k=").is_some_and(|k| k != id) {
            continue;
        }
        for mode in 0..6 {
            if which("m=").unwrap_or(0) != mode && !args.iter().any(|a| a == "all") {
                continue;
            }
            for seed in which("seed=").unwrap_or(0)..num {
                let mut r = Race {
                    course: id,
                    cup,
                    heat: seed as u32,
                    extras: mode != 4 && mode != 5,
                    ..Race::two_players()
                };
                r.kit[0] = Kit::new(2 * (seed % 3));
                r.kit[1] = Kit::new(2 * (seed % 3) + 1);
                r.start(true);
                let mut peaks = [[0f32; 17]; SLOTS];
                while r.stage != Phase::Run {
                    r.tick([Input::default(); 2]);
                }
                let w = r.track();
                let mut trace_last = -99.;
                for n in 0..18000 {
                    let t = r.elapsed;
                    let old = r.players;
                    let key = std::array::from_fn(|i| {
                        let mut a = test_drive::pedals(&r, i);
                        let sign = if i == 0 { -1. } else { 1. };
                        match mode {
                            0 => {}
                            1 => {
                                a.a = t % 8. < 0.166;
                            }
                            2 | 4 => {
                                a.x = sign;
                            }
                            3 => {
                                a.x = sign * (t * 2.7).sin();
                                a.a = t % 7. < 0.125;
                                a.brake = if (t + 1.) % 4. < 0.12 { 1. } else { 0. };
                            }
                            _ => {
                                a.x = sign;
                                if (t % 6.) > 1.32 {
                                    a.x = 0.
                                };
                                a.a = t % 13. < 0.1;
                            }
                        }
                        a
                    });
                    r.tick(key);
                    for i in 0..r.active() {
                        let p = r.players[i];
                        if old[i].finish.is_some() {
                            continue;
                        }
                        let q = &mut peaks[i];
                        if p.x.abs() > q[0] {
                            q[0] = p.x.abs();
                            q[1] = w.wrap(p.d);
                        }
                        if p.speed < 3. && t > 3. {
                            q[2] += STEP;
                        }
                        if p.d - old[i].d < 0.01 && t > 3. {
                            q[3] += STEP;
                        } else {
                            q[3] = 0.;
                        }
                        if q[3] > q[4] {
                            q[4] = q[3];
                            q[5] = w.wrap(p.d);
                        }
                        q[6] = q[6].max((p.x - old[i].x).abs());
                        q[7] = q[7].max(p.yaw.to_degrees().abs());
                        q[8] += if !p.grounded() { STEP } else { 0. };
                        q[9] += if p.rubbing { STEP } else { 0. };
                        q[10] += if p.drift.loose > 0.5 { STEP } else { 0. };
                        if w.inside(w.wrap(p.d)) && p.x.signum() != p.route as f32 {
                            q[11] += STEP;
                        }
                        q[12] += if p.springs.contacts == 0 && p.grounded() {
                            STEP
                        } else {
                            0.
                        };
                        q[13] += if p.d < old[i].d { STEP } else { 0. };
                        q[14] += if i < 2 {
                            key[i].gas
                        } else {
                            r.brains[i].pad.gas
                        };
                        q[15] += 1.;
                        if trace == Some(i)
                            && (n % 12 == 0
                                || p.contact.count != old[i].contact.count
                                || p.d - old[i].d > 0.6
                                || q[11] > 0. && trace_last < t - 0.48)
                        {
                            trace_last = t;
                            eprintln!(
                                "t={t:5.2} d={:7.2} x={:6.2} dx={:5.1} v={:4.1} wall={} side={:0.1} hit={:2} y={:4.2} route={} cut={} heading={:4.0} stick={:5.2} aim={:5.2} contact={:2} stuck={:4.2} hold={:.2} rev={:.2} grind={:.2} tangent={:.2} spark={:.2} n={} ",
                                w.wrap(p.d),
                                p.x,
                                p.dx,
                                p.speed,
                                p.rubbing as u8,
                                p.contact.normal,
                                p.contact.tag,
                                p.height,
                                p.route,
                                p.shortcut as u8,
                                -p.yaw.to_degrees(),
                                p.steer,
                                r.brains[i].aim,
                                p.springs.contacts,
                                q[3],
                                p.contact.hold,
                                p.contact.back,
                                p.contact.grind,
                                p.contact.tangent,
                                p.contact.flare,
                                p.contact.reversals
                            );
                        }
                    }
                    if r.stage == Phase::Results {
                        break;
                    }
                }
                for i in 0..r.active() {
                    let p = r.players[i];
                    let q = peaks[i];
                    writeln!(out,"{id},{seed},{mode},{i},{},{:0.2},{:0.1},{:0.2},{:0.1},{:0.2},{:0.2},{:0.1},{:0.2},{:0.1},{:0.2},{:0.2},{:0.2},{:0.2},{},{},{:0.2},{:0.2},{:0.2},{:0.2},{},{:0.2},{:0.2},{:0.3},{}",r.kit[i].name(),p.finish.unwrap_or(0.),p.d,q[0],q[1],q[2],q[4],q[5],q[6],q[7],q[8],q[9],q[10],q[11],p.hits,p.place,p.speed,p.x,p.draft,r.elapsed,p.contact.tag,q[12],q[13],q[14]/q[15].max(1.),p.contact.resets).unwrap();
                }
                out.flush().unwrap();
            }
        }
    }
}
