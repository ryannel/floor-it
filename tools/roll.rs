//! Bake the runtime's fixed-step corner forces for a portable Blender replay.
#[allow(dead_code)]
#[path = "../src/suspension.rs"]
mod suspension;
use suspension::*;
#[cfg(guests)]
#[path = "../src/guest_specs.rs"]
mod guest_specs;

fn raised(s: f32, width: f32) -> f32 {
    let t = (s / width).abs().min(1.);
    (1. - t * t).powi(2)
}
fn main() {
    let which = std::env::args().nth(1).unwrap().parse::<usize>().unwrap();
    #[cfg(not(guests))]
    let spec = TOYS[which];
    #[cfg(guests)]
    let spec = guest_specs::GUEST_SPECS[which];
    let mut springs = Springs::default();
    let mut distance = 0.;
    let dt = 1. / 120.;
    let count = 97;
    let speed = if which == 3 { 2.83 } else { 3.67 };
    let bump = if spec.linkage().is_some() {
        0.227
    } else if which == 3 {
        0.194
    } else {
        0.089
    };
    let start = if which == 3 { 3.41 } else { 6.05 };
    print!(
        "frame,distance,origin,thickness,speed,ride,pitch,roll,rack,lamps,brake,travel_FL,travel_FR,travel_RL,travel_RR,spin_FL,spin_FR,spin_RL,spin_RR,tilt_F,tilt_R,beam_L,beam_R,steer_FL,steer_FR,steer_RL,steer_RR"
    );
    if spec.linkage().is_some() {
        for suffix in ["FL", "FR", "RL", "RR"] {
            for part in ["hub", "lower", "upper", "eye", "tower"] {
                for axis in ["x", "y", "z"] {
                    print!(",{suffix}_{part}_{axis}");
                }
            }
            print!(",{suffix}_arc,{suffix}_sleeve");
        }
    }
    println!(",tail");
    let mut spin = [0.0; 4];
    for tick in 0..(count - 1) * 5 + 1 {
        let t = tick as f32 * dt;
        let brake = ((t - 2.69) * 5.).clamp(0., 1.);
        let v = speed * (1. - ((t - 2.71) * 1.44).clamp(0., 1.));
        if tick > 0 {
            distance += v * dt;
        }
        let heights = std::array::from_fn(|i| {
            let (x, z) = spec.location(i);
            let arm = if x > 0. { 0.15 } else { 1. };
            let floor = |offset: f32| arm * bump * raised(distance - z - offset - start, 0.53);
            if spec.tandem() && i >= 2 {
                let half = 0.5 * Spec::SPACING;
                let beam = Spec::bogie([floor(-half), floor(half)]);
                springs.rocker[i - 2] = beam.pitch;
                beam.height
            } else {
                floor(0.)
            }
        });
        let rack = (t * 2.05).sin() * 0.58 - (t * 3.1).cos() * 0.21;
        if tick > 0 {
            let prior = springs.spin;
            springs.advance(
                spec,
                Road {
                    rack,
                    heights,
                    speed: v,
                    lateral_accel: -rack * 6.,
                    braking: brake,
                    lights: t > 0.387,
                    ..Road::default()
                },
                dt,
            );
            for i in 0..4 {
                spin[i] += (springs.spin[i] - prior[i]).rem_euclid(std::f32::consts::TAU);
            }
        }
        if tick % 5 == 0 {
            let s = springs;
            print!(
                "{},{distance},{start},{bump},{v},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                1 + tick / 5,
                s.heave,
                s.pitch,
                s.roll,
                s.rack,
                s.lift,
                s.brake,
                s.travel[0],
                s.travel[1],
                s.travel[2],
                s.travel[3],
                spin[0],
                spin[1],
                spin[2],
                spin[3],
                s.tilt[0],
                s.tilt[1],
                s.rocker[0],
                s.rocker[1]
            );
            for i in 0..4 {
                print!(",{}", spec.steering_angle(i, s.rack));
            }
            if let Some(links) = spec.linkage() {
                for i in 0..4 {
                    let k = links.fit(spec, &s, i);
                    for [x, y, z] in [k.hub, k.lower, k.upper, k.eye, k.tower] {
                        print!(",{x},{y},{z}");
                    }
                    print!(",{},{}", k.swivel, k.barrel);
                }
            }
            println!(",{}", s.rear_lamp());
        }
    }
}
