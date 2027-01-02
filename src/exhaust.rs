//! Exhaust follows the sprung body. Light and particles originate at the
//! actual outlets, including the rocket's bell and Top Dog's side pipes.
use super::{Canvas, Car, Driver, TAU, UV, V, blob, line, noise, smooth, v};

struct Jet {
    at: V,
    axis: V,
    seed: i32,
    length: f32,
    radius: f32,
    heat: f32,
    blue: f32,
}

pub(super) fn burn(g: &mut Canvas, c: Car, p: &Driver, seat: usize, t: f32, bench: bool) {
    let pose = c.body();
    let ports = c.spec().exhaust;
    let truck = !c.guest && c.toy == 3;
    let side_pipe = !c.guest && c.toy == 5;
    let pressure = if c.boost {
        1.
    } else {
        smooth((p.surge - 0.39) / 0.61)
    };
    if pressure < 0.04 {
        return;
    }
    let kick = if bench {
        0.
    } else {
        1. - smooth(p.boost_age / 0.243)
    };
    for (j, &port) in ports.iter().enumerate() {
        let rocket = !c.guest && c.toy == 1 && j == 1;
        let lateral = port[0].signum();
        let launch = if side_pipe {
            v(lateral * 0.71, 0.076, 1.)
        } else if ports.len() >= 4 {
            v(
                lateral * if port[0].abs() > 0.31 { 0.143 } else { 0.062 },
                0.045,
                1.,
            )
        } else if truck {
            v(lateral * 0.091, -0.024, 1.)
        } else {
            v(lateral * 0.043, if rocket { 0. } else { 0.043 }, 1.)
        };
        let axis = pose.q * launch.normalize();
        let seed = (seat * 174 + j * 771) as i32;
        let start = pose.p(V::from(port)) + axis * if rocket { 0.141 } else { 0.036 };
        let phase = noise(seed + 317) * TAU;
        let pulse = 0.062 * (t * 76. + phase).sin() + 0.051 * (t * 114.2 - phase).cos();
        let (reach, width) = if rocket {
            (2.55, 0.176)
        } else if !c.guest && c.toy == 1 {
            (1.43, 0.123)
        } else if truck {
            (2.22, 0.148)
        } else if side_pipe {
            (2.43, 0.172)
        } else if ports.len() > 2 {
            (1.84, 0.119)
        } else if ports.len() == 2 {
            (1.88, 0.139)
        } else {
            (2.01, 0.193)
        };
        let size = pose.size * if bench { 0.52 } else { 1. };
        let jet = Jet {
            at: start,
            axis,
            seed,
            length: reach * size * (1. + pulse + 0.126 * kick) * pressure.sqrt(),
            radius: width * size * (1. + 0.233 * kick - 0.47 * pulse),
            heat: pressure,
            blue: if rocket {
                1.
            } else if c.guest {
                0.11
            } else {
                [0.16, 0.12, 0.56, 0.03, 0.72, 0.19][c.toy]
            },
        };
        jet.paint(g, t);
    }
}

impl Jet {
    fn paint(&self, g: &mut Canvas, t: f32) {
        let Self {
            at,
            axis,
            seed,
            length,
            radius: r,
            heat,
            blue,
        } = *self;
        let eye = g.eye - at;
        let across = axis.cross(eye).normalize_or(g.right);
        let radial = across.cross(axis);
        let amber = v(2.139, 0.239, 0.013);
        let honey = v(2.471, 0.802, 0.027);
        let core = v(2.71, 2.027, 1.381).lerp(v(0.344, 1.191, 3.247), blue);
        let gas = honey.lerp(v(0.524, 0.473, 2.041), blue);
        let plume = v(1.468, 0.071, 0.002);
        // Uneven hot gas and an expanding fringe. UVs follow the
        // direction of flow, independent of which pane is watching.
        let mut sheet = |axis_off: V, widen: f32, reach: f32, colour: V, tip: V, amount: f32| {
            let from = at + axis * (r * 0.16);
            let front = across * (r * widen * 0.594);
            let end = from + axis * (length * reach) + axis_off * r;
            let back = across * (r * widen * 1.103);
            g.alpha = heat * amount;
            g.tile(
                [from - front, from + front, end + back, end - back],
                UV,
                12,
                1.,
                [colour, colour, tip, tip],
            );
        };
        sheet(radial * 0.062, 2.08, 1.16, amber, plume, 0.75);
        for j in -1..=1 {
            let phi = t * (41. + noise(seed + j) * 19.) + noise(seed + j * 3) * TAU;
            let off = across * (j as f32 * 0.55 + phi.cos() * 0.374) + radial * (0.154 * phi.sin());
            sheet(
                off,
                1.04,
                0.942 + 0.179 * phi.sin(),
                honey.lerp(gas, 0.44),
                plume,
                0.938,
            );
        }
        sheet(radial * 0.105, 0.862, 0.664, core, gas, 0.92);
        g.alpha = 1.;
        // Short pressure cells carry heat along the bright core. Let the
        // hot spot in the throat stay small enough to see the chrome rim.
        for j in 0..8 {
            let key = seed + j * 71;
            let p = (t * 4.32 + j as f32 / 8.).fract();
            let spot = at
                + axis * (length * (0.043 + p * 0.733))
                + across * (noise(key + 1) - 0.5) * r * p;
            let c = core.lerp(amber, smooth(p * 1.62));
            blob(
                g,
                spot,
                (1. - 0.44 * p) * r * 0.731,
                c,
                heat * (1. - p) * 0.49,
            );
        }
        blob(g, at + axis * (r * 0.51), r * 1.17, gas, heat * 0.345);
        blob(g, at + axis * 0.053, r * 0.507, core, heat * 0.984);
        let up = V::Y;
        let side = axis.cross(up).normalize_or(g.right);
        // Rotating the camera does not rotate the ember fan. Sparks cool
        // and fall out of the plume on their own ballistic paths.
        for j in 0..11 {
            let id = seed + j * 131;
            let clock = t * (3.94 + noise(id) * 2.18) + noise(id + 1);
            let u = clock.fract();
            let salt = id + (clock.floor() as i32) * 47;
            let spread = r * (0.9 + noise(salt + 4) * 3.1);
            let out = axis * length * (1.15 + noise(salt + 5) * 0.89)
                + side * (noise(salt + 2) - 0.5) * spread * 1.92
                + up * (noise(salt + 3) * 0.81 - 0.18) * spread;
            let p = at + out * u - up * (0.245 * u * u);
            let w = 0.0071 + noise(salt + 2) * 0.0097;
            let ray = out - up * (0.49 * u);
            g.alpha = heat * (1. - u).sqrt();
            line(
                g,
                p,
                p - ray * (0.053 + noise(salt + 7) * 0.052),
                w,
                v(3.21, 2.4, 0.59),
                amber * 0.53,
            );
        }
        g.alpha = 1.;
    }
}
