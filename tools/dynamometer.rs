//! Constant surface runs for tyre and chassis regression tests.
use crate::race::{
    Driver, Kit, STEP,
    road::{Foot, Surface},
    tyres::Demand,
};
use crate::suspension::{Road, TOYS};
use crate::track;

pub fn cell(k: Kit, tyre: [Surface; 4], start: f32) -> Driver {
    let mut p = Driver {
        speed: start,
        d: 15.,
        ground: tyre.map(|material| Foot {
            material,
            ..Default::default()
        }),
        ..Driver::default()
    };
    p.springs.reset(TOYS[k.toy].rig(k.firm), [0.; 4]);
    p
}
pub fn roll(p: &mut Driver, k: Kit, set: f32, sides: f32) {
    let target = Demand {
        gas: if set > 0. { 1. } else { 0. },
        brake: if set > 0. { 0. } else { 1. },
        drive: ((set - p.speed) / STEP).clamp(-46., if k.toy == 0 { 23.42 } else { 18.624 }),
        corner: (sides - p.dx) * 10.798,
        bend: 0.,
        rack: -sides / 12.,
    };
    let rack = target.rack;
    p.d += p.traction(&track::TRACKS[0], k, target);
    p.springs.advance(
        TOYS[k.toy],
        Road {
            speed: p.speed,
            firm: k.firm,
            lateral_accel: p.tyres.side_force,
            rack,
            tread: Some(p.tyres.wheel.map(|t| t.tread)),
            ..Default::default()
        },
        STEP,
    );
}
pub fn stop(k: Kit, material: [Surface; 4], side: f32) -> [f32; 4] {
    let mut p = cell(k, material, 23.);
    roll(&mut p, k, 23., 0.);
    let start = p.d;
    let mut lock = 0.0_f32;
    let mut yaw = 0.0_f32;
    for _ in 0..440 {
        roll(&mut p, k, 0., side);
        lock = lock.max(p.tyres.locking);
        if p.yaw.abs() > yaw.abs() {
            yaw = p.yaw;
        }
        if p.speed < 0.001 {
            return [p.d - start, lock, yaw, p.x];
        }
    }
    panic!("failed to stop {k:?} {material:?} {:?}", p.speed);
}
pub fn start(k: Kit, material: [Surface; 4]) -> [f32; 3] {
    let mut p = cell(k, material, 0.);
    roll(&mut p, k, 0., 0.);
    let mut spin = 0.0_f32;
    let mut time = 0.;
    let mut droop = 0.0_f32;
    for _ in 0..660 {
        roll(&mut p, k, 24., 0.);
        spin = spin.max(p.tyres.spin);
        time += STEP;
        droop = droop.max(p.springs.pitch);
        if p.speed >= 20. {
            return [time, spin, droop];
        }
    }
    panic!("failed to reach 20 {k:?} {material:?} {:?}", p.speed);
}
pub fn steer(k: Kit, material: [Surface; 4]) -> [f32; 4] {
    let mut p = cell(k, material, 23.);
    roll(&mut p, k, 23., 0.);
    let mut lean = 0.0_f32;
    let mut slip = 0.0_f32;
    for _ in 0..32 {
        roll(&mut p, k, 23., 11.);
        lean = lean.max(p.springs.roll);
        slip = slip.max(p.tyres.scrub);
    }
    [p.x, p.dx, slip, lean]
}
