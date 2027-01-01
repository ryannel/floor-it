//! Independent fixed-step dynamometer. No race help, obstacles or pickup logic.
#![allow(dead_code)]
mod dynamometer;
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;
use dynamometer::*;
use race::{Kit, road::Surface::*};
fn main() {
    println!(
        "car,material,firm,to20,maxspin,pitch,stop23,maxlock,stopping_in_turn23,x1,xvel,skid,roll,split_yaw"
    );
    for i in 0..6 {
        for firm in [false, true] {
            let k = Kit {
                firm,
                gear: 1,
                auto: false,
                ..Kit::new(i)
            };
            let [_, _, yaw, _] = stop(k, [Oak, Milk, Oak, Milk], 0.);
            let [_, _, mirror, _] = stop(k, [Milk, Oak, Milk, Oak], 0.);
            assert!((yaw + mirror).abs() < 0.012);
            for mat in [Oak, Tile, Tape, Ruler, Card, Cloth, Milk, Turf, Soil] {
                let [a, spin, pitch] = start(k, [mat; 4]);
                let [b, lock, ..] = stop(k, [mat; 4], 0.);
                let [c, ..] = stop(k, [mat; 4], 11.);
                let [x, dx, skid, roll] = steer(k, [mat; 4]);
                println!(
                    "{i},{mat:?},{firm},{a:0.4},{spin:0.4},{pitch:0.4},{b:0.4},{lock:0.4},{c:0.4},{x:0.4},{dx:0.4},{skid:0.4},{roll:0.4},{yaw:0.4}"
                );
            }
        }
    }
}
