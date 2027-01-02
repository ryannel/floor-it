//! The native test bench and Thrum ride solver, without the window or renderer.
//! build.py supplies the module paths and the visitor joints measured at export.
#![allow(dead_code)]
use std::cell::RefCell;

extern crate self as thrum;
include!(env!("GARAGE_MODULES"));
pub mod ride {
    pub use crate::{
        arms::ParallelArm,
        beam::WalkingBeam,
        spring::{Ride, Suspension},
    };
}
mod suspension {
    pub use super::game::{Joint, Road, Spec, Springs, Turn};
    include!(env!("GARAGE_TRAY"));
}

const STEP: f32 = 1. / 120.;
#[derive(Clone, Copy, Default)]
struct Input {
    x: f32,
    y: f32,
    panel: [i8; 2],
    inspect: bool,
    view: bool,
    lights: bool,
    north: bool,
    rear: bool,
    setup: bool,
    a: bool,
}
mod race {
    pub mod handling {
        // The offline bench uses the production constants, never a developer's
        // live tuning file or the wall clock.
        pub struct Stock;
        pub fn dynamics() -> Stock {
            Stock
        }
        impl Stock {
            pub fn rig_scale(&self) -> crate::game::RigScale {
                Default::default()
            }
        }
    }
}

use bench::Bench;
use suspension::TOYS;

#[derive(Default)]
struct Garage {
    bench: Bench,
    car: usize,
    lift_edge: bool,
    // Optional stops on the opening stroke for inspecting a part mid-swing.
    stops: [Option<f32>; 6],
    frame: Frame,
}

#[derive(Default)]
#[repr(C)]
pub struct Frame {
    chassis: [f32; 20],
    corners: [[f32; 18]; 4],
    panels: [[f32; 3]; 6],
}
thread_local! { static GARAGE: RefCell<Garage> = RefCell::default(); }

#[unsafe(no_mangle)]
pub extern "C" fn mount(car: usize, lamps: bool, dusk: bool) {
    GARAGE.with_borrow_mut(|g| {
        *g = Garage {
            car,
            bench: Bench::open(0),
            ..Default::default()
        };
        // A new car arrives in the same room, with the selected lighting.
        // Only moving a switch should fade the room or swing the pop-ups.
        g.bench.manual = true;
        g.bench.lights = lamps;
        g.bench.springs.lift = f32::from(lamps);
        g.bench.evening = dusk;
        g.bench.dim = f32::from(dusk);
    });
}

#[unsafe(no_mangle)]
pub extern "C" fn panel(index: usize, target: f32, snap: bool) {
    GARAGE.with_borrow_mut(|g| {
        let b = &mut g.bench;
        if index >= Bench::panel_count(g.car) {
            return;
        }
        let t = target.clamp(0., 1.);
        b.latches[index] = t > 0.5;
        g.stops[index] = if t > 0. && t < 1. { Some(t) } else { None };
        if snap {
            b.stroke[index] = t;
        }
    });
}

#[unsafe(no_mangle)]
pub extern "C" fn lift(corner: usize) {
    GARAGE.with_borrow_mut(|g| {
        g.bench.lifted = (corner + 3) % 4;
        g.lift_edge = true;
    });
}

#[unsafe(no_mangle)]
pub extern "C" fn advance(
    steps: usize,
    run: bool,
    hold: bool,
    firm: bool,
    lamps: bool,
    dusk: bool,
) -> *const Frame {
    GARAGE.with_borrow_mut(|g| {
        let b = &mut g.bench;
        let s = TOYS[g.car];
        b.lights = lamps;
        b.firm = firm;
        b.evening = dusk;
        let controls = Input {
            a: run,
            setup: hold,
            ..Default::default()
        };
        for _ in 0..steps.min(120) {
            let edge = Input {
                setup: std::mem::take(&mut g.lift_edge),
                ..Input::default()
            };
            b.tick(g.car, controls, edge);
            for (stroke, stop) in b.stroke.iter_mut().zip(g.stops) {
                if let Some(t) = stop {
                    *stroke = t;
                }
            }
        }
        let ride = &b.springs;
        let out = &mut g.frame;
        out.chassis = [
            ride.heave,
            ride.pitch,
            ride.roll,
            ride.rack,
            ride.lift,
            ride.brake,
            b.dim,
            b.spin,
            b.speed,
            s.r,
            s.pin,
            s.top,
            ride.rear_lamp(),
            s.b,
            s.x,
            game::LIFT_ANGLE,
            s.steering[0],
            s.steering[1],
            s.steering[2],
            b.opening(),
        ];
        for (i, dst) in out.corners.iter_mut().enumerate() {
            let (x, z) = s.location(i);
            let r = s.radius(i);
            dst[..10].copy_from_slice(&[
                x,
                ride.wheel(s, i),
                z,
                r,
                ride.tilt[i / 2],
                s.steering_angle(i, ride.rack),
                ride.spin[i],
                b.platforms[i],
                ride.travel[i],
                ride.rocker[i % 2],
            ]);
            if let Some(arms) = s.linkage() {
                let p = arms.fit(s, ride, i);
                dst[10..13].copy_from_slice(&p.hub);
                dst[13..16].copy_from_slice(&p.eye);
                dst[16] = p.swivel;
                dst[17] = p.barrel;
            }
        }
        for (j, part) in s.joints.iter().enumerate() {
            let p = &mut out.panels[j];
            p[0] = b.stroke[j];
            for (k, turn) in part.turns.iter().enumerate() {
                p[k + 1] = b.turn_angle(j, part, turn);
            }
        }
        out as *const Frame
    })
}
