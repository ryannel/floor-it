use glam::{Vec3 as V, vec3 as v};
#[path = "routes.rs"]
mod routes;
#[path = "section.rs"]
mod section;
use routes::SAMPLES;
#[allow(unused_imports)]
pub use routes::{MOON, RAIL, REWIND, SNOOZE, TOWN, TRACKS, TV};
#[derive(Clone, Copy, Debug)]
pub struct Jump {
    pub lip: f32,
    pub x: f32,
    pub half: f32,
    pub h: f32,
    pub ramp: f32,
}
#[derive(Clone, Copy, Debug)]
pub struct Track {
    pub id: usize,
    pub name: &'static str,
    pub length: f32,
    pub fork: f32,
    pub merge: f32,
    pub paw: f32,
    pub bridge: f32,
    pub jumps: &'static [Jump],
}
#[derive(Clone, Copy, Debug)]
pub struct Frame3 {
    pub at: V,
    pub right: V,
    pub up: V,
    pub forward: V,
}
impl Frame3 {
    pub fn new(at: V, dir: V) -> Self {
        let forward = dir.normalize_or(-V::Z);
        let right = forward.cross(V::Y).normalize_or(V::X);
        Self {
            at,
            right,
            up: right.cross(forward),
            forward,
        }
    }
    pub fn p(self, x: f32, y: f32, z: f32) -> V {
        self.at + self.right * x + self.up * y - self.forward * z
    }
    pub fn yaw(self) -> f32 {
        (-self.forward.x).atan2(-self.forward.z)
    }
    pub fn pitch(self) -> f32 {
        self.forward.y.asin()
    }
}
pub fn smooth(x: f32) -> f32 {
    let u = x.clamp(0., 1.);
    u * u * (3. - 2. * u)
}
pub fn band(d: f32, a: f32, b: f32, edge: f32) -> f32 {
    smooth((d - a) / edge) * smooth((b - d) / edge)
}
impl Track {
    pub fn wrap(&self, d: f32) -> f32 {
        d.rem_euclid(self.length)
    }
    pub fn delta(&self, d: f32, to: f32) -> f32 {
        self.wrap(to - d + self.length * 0.5) - self.length * 0.5
    }
    pub fn edge(&self) -> f32 {
        if self.id == 3 { 6.11 } else { 6.522 }
    }
    pub fn inside(&self, s: f32) -> bool {
        s > self.fork && s < self.merge || self.moon(s)
    }
    pub fn moon(&self, s: f32) -> bool {
        self.id == 0 && s > MOON[0] && s < MOON[1]
    }
    fn values(&self, d: f32) -> [f32; 6] {
        static DATA: &[u8; SAMPLES * 6 * 4 * 5] = include_bytes!("routes.bin");
        let t = self.wrap(d) * (SAMPLES as f32 / self.length);
        let i = t as usize;
        let val = |j: usize, k: usize| {
            let start = ((self.id * SAMPLES + j % SAMPLES) * 6 + k) * 4;
            f32::from_le_bytes(DATA[start..start + 4].try_into().unwrap())
        };
        std::array::from_fn(|k| {
            let a = val(i, k);
            a + (val(i + 1, k) - a) * t.fract()
        })
    }
    fn base(&self, d: f32) -> V {
        let [x, y, z, ..] = self.values(d);
        v(x, y, z)
    }
    // The upper plank and the floor beside it have the same station. Only
    // the part inside the snap-on outer rail climbs. Its width is measured
    // from the same centre as the visible rail in tools/kerbs.py.
    pub fn beside_plank(&self, d: f32, lane: f32) -> bool {
        if self.id >= 3 {
            return false;
        }
        let s = self.wrap(d);
        let edge = if self.moon(s) { 7.60 } else { 7.79 };
        self.inside(s) && lane.abs() >= edge - 0.058 && (lane > 0.) == (self.id == 1)
    }
    pub fn road(&self, d: f32, lane: f32) -> V {
        if self.id == 0 {
            return self.frame(d, lane).at;
        }
        let [x, y, z, offset, left, right] = self.values(d);
        let side = (self.base(d + 0.39) - self.base(d - 0.39))
            .cross(V::Y)
            .normalize_or(V::X);
        let (shift, h) = if lane < 0. {
            (-offset, left)
        } else {
            (offset, right)
        };
        let h = if self.beside_plank(d, lane) { 0. } else { h };
        v(x, y + h, z) + side * (lane + shift)
    }
    pub fn frame(&self, d: f32, x: f32) -> Frame3 {
        if self.id == 0 {
            return self.section(d).road(x, self.beside_plank(d, x));
        }
        Frame3::new(
            self.road(d, x),
            self.road(d + 0.54, x) - self.road(d - 0.54, x),
        )
    }
    pub fn bend(&self, d: f32) -> f32 {
        let f = (self.base(d) - self.base(d - 9.)).normalize_or_zero();
        let ahead = (self.base(d + 9.) - self.base(d)).normalize_or_zero();
        ahead.cross(f).y / 9.
    }
    pub fn ramp(&self, s: f32, x: f32) -> f32 {
        for j in self.jumps {
            if s >= j.lip - j.ramp && s <= j.lip && (x - j.x).abs() < j.half {
                return j.h * (1. - (j.lip - s) / j.ramp).max(0.).powf(1.39);
            }
        }
        0.
    }
}
impl Track {
    pub fn cut_limits(&self) -> (f32, f32) {
        (self.bridge + 21., self.bridge + 86.)
    }
    pub fn route(&self, d: f32, x: f32, cut: bool) -> Frame3 {
        if !cut || self.id != 0 {
            return self.frame(d, x);
        }
        let s = self.wrap(d);
        let (a, b) = self.cut_limits();
        if s < a || s > b {
            return self.frame(d, x);
        }
        // Centre and tangent are sampled on the same cubics which built
        // the two approaches and the hinge-local board in shortway.py.
        const DATA: &[u8; 1301 * 24] = include_bytes!("shortcut.bin");
        let u = ((s - a) * 20.).clamp(0., 1300.);
        let i = (u as usize).min(1299);
        let sample = |row: usize, col: usize| {
            let scalar = |k: usize| {
                let p = (row * 6 + k) * 4;
                f32::from_le_bytes(DATA[p..p + 4].try_into().unwrap())
            };
            v(scalar(col), scalar(col + 1), scalar(col + 2))
        };
        let value = |k| sample(i, k).lerp(sample(i + 1, k), u - i as f32);
        let mut f = Frame3::new(value(0), value(3));
        f.at += f.right * (x - 3.8);
        f
    }
}
