//! The bedroom line is a way to ask where a point in the room scores.
//! It never supplies a velocity, heading or steering demand to a human car.
//! Derive position, slope and curvature from the same interpolant. Looking
//! ahead by several metres smooths AI decisions but is too blunt here.
use super::{Frame3, SAMPLES, Track, V, v};

static DATA: &[u8; SAMPLES * 6 * 4 * 5] = include_bytes!("routes.bin");

pub struct Section {
    pub origin: V,
    pub forward: V,
    pub right: V,
    pub scale: f32,
    pub rotation: f32,
    pub gap: f32,
    lateral: f32,
    y: [f32; 2],
    rise: [f32; 2],
}
impl Section {
    pub fn stretch(&self, x: f32) -> f32 {
        self.scale - self.rotation * x
    }
    pub fn road(&self, x: f32, beside: bool) -> Frame3 {
        let i = usize::from(x >= 0.);
        let sign = if i == 0 { -1. } else { 1. };
        let off = x + self.gap * sign;
        let elevation = if beside { 0. } else { self.y[i] };
        let climb = if beside { 0. } else { self.rise[i] };
        let at = self.origin + self.right * off + V::Y * elevation;
        // Beyond the tightest inside radius there is still a flat floor.
        // Use the nearest tangent as a basis instead of turning it backwards.
        let axis = self.forward * self.stretch(off).max(0.10)
            + self.right * (sign * self.lateral)
            + V::Y * climb;
        Frame3::new(at, axis)
    }
}
impl Track {
    pub fn section(&self, d: f32) -> Section {
        debug_assert_eq!(self.id, 0);
        let ds = SAMPLES as f32 / self.length;
        let t = self.wrap(d) * ds;
        let row = (t as usize) % SAMPLES;
        let u = t.fract();
        let indices = [
            (row + SAMPLES - 1) % SAMPLES,
            row,
            (row + 1) % SAMPLES,
            (row + 2) % SAMPLES,
        ];
        let curve = |col: usize| {
            let [a, b, c, d] = indices.map(|ix| {
                let offset = (ix * 6 + col) * 4;
                f32::from_le_bytes(DATA[offset..offset + 4].try_into().unwrap())
            });
            let delta = c - b;
            let m0 = (c - a) * 0.5;
            let m1 = (d - b) * 0.5;
            let k2 = 3. * delta - 2. * m0 - m1;
            let k3 = m0 + m1 - 2. * delta;
            let value = b + u * (m0 + u * (k2 + u * k3));
            let slope = ds * (m0 + u * (2. * k2 + u * 3. * k3));
            let accel = ds * ds * (2. * k2 + 6. * u * k3);
            [value, slope, accel]
        };
        let [
            [x, dx, ax],
            [y, dy, _],
            [z, dz, az],
            [gap, lateral, _],
            [left, dl, _],
            [right, dr, _],
        ] = std::array::from_fn(curve);
        let tangent = v(dx, 0., dz);
        let scale = tangent.length().max(0.01);
        let forward = tangent / scale;
        let side = forward.cross(V::Y);
        let rotation = side.dot(v(ax, 0., az)) / scale;
        Section {
            origin: v(x, y, z),
            forward,
            right: side,
            scale,
            rotation,
            gap: gap.max(0.),
            lateral: if gap > 0. { lateral } else { 0. },
            y: [left.max(0.), right.max(0.)],
            rise: [dy + dl, dy + dr],
        }
    }
}
