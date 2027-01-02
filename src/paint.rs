use glam::Vec3 as V;
use std::f32::consts::TAU;
pub const VIEW_VERTICES: usize = 90_000;
pub type C = V;
pub const INK: C = V::new(0.006, 0.011, 0.026);
pub const BLUE: C = V::new(0.001, 0.54, 1.15);
pub const RED: C = V::new(1.28, 0.044, 0.009);
pub const GOLD: C = V::new(1.5, 0.52, 0.012);
pub const WHITE: C = V::new(1.35, 1.45, 1.6);
pub const LIME: C = V::new(0.24, 1.18, 0.013);
pub const DARK: C = V::new(0.024, 0.041, 0.078);
pub fn noise(n: i32) -> f32 {
    let mut x = (n as u32).wrapping_mul(0x9e3779b9);
    x = (x ^ (x >> 16)).wrapping_mul(0x7feb352d);
    ((x ^ (x >> 15)) & 65535) as f32 / 65535.
}
#[derive(Clone, Copy)]
pub struct Letter {
    width: f32,
    left: f32,
    top: f32,
    size: f32,
    layer: f32,
}
#[derive(Clone, Copy)]
struct Flare {
    z: f32,
    at: V,
    r: f32,
    c: C,
    alpha: f32,
}
#[derive(Clone, Copy)]
struct Puff {
    z: f32,
    at: V,
    w: f32,
    h: f32,
    col: C,
    opacity: f32,
}
pub struct Canvas {
    pub data: Vec<[f32; 12]>,
    pub eye: V,
    pub right: V,
    pub up: V,
    pub forward: V,
    pub fog: C,
    pub haze: f32,
    pub focus: f32,
    pub span: f32,
    pub horizon: f32,
    pub depth: f32,
    pub near: f32,
    pub alpha: f32,
    pub gamepad: bool,
    letters: Vec<Letter>,
    lights: Vec<Flare>,
    puffs: Vec<Puff>,
}
impl Default for Canvas {
    fn default() -> Self {
        let letters = include_bytes!("letters.bin")
            .chunks_exact(20)
            .map(|row| {
                let mut words = row
                    .chunks_exact(4)
                    .map(|w| f32::from_le_bytes(w.try_into().unwrap()));
                let [width, left, top, size, layer] = [(); 5].map(|_| words.next().unwrap());
                Letter {
                    width,
                    left,
                    top,
                    size,
                    layer,
                }
            })
            .collect();
        Self {
            data: Vec::with_capacity(64000),
            eye: V::ZERO,
            right: V::X,
            up: V::Y,
            forward: V::Z,
            fog: V::ONE,
            haze: 0.003,
            focus: 520.,
            span: 800.,
            horizon: 430.,
            depth: 1.,
            near: 0.06,
            alpha: 1.,
            gamepad: false,
            letters,
            lights: vec![],
            puffs: vec![],
        }
    }
}
impl Canvas {
    pub fn aim(&mut self, eye: V, target: V, roll: f32) {
        self.eye = eye;
        self.forward = (target - eye).normalize();
        let r = self.forward.cross(V::Y).normalize();
        let up = r.cross(self.forward);
        self.right = r * roll.cos() + up * roll.sin();
        self.up = self.right.cross(self.forward);
    }
    pub fn p(&self, x: f32, y: f32, c: C) -> [f32; 12] {
        [
            x * 2. / self.span - 1.,
            1. - y / 500.,
            self.depth,
            1.,
            c.x * 0.34,
            c.y * 0.34,
            c.z * 0.34,
            self.alpha,
            0.,
            0.,
            0.,
            0.,
        ]
    }
    pub fn project(&self, pos: V, c: C) -> [f32; 12] {
        let d = pos - self.eye;
        let z = self.forward.dot(d);
        let t = (z * self.haze).clamp(0., 1.);
        let col = c.lerp(self.fog, t * t * (2. - t));
        [
            self.right.dot(d) * self.focus * 2. / self.span,
            self.up.dot(d) * self.focus / 500. + (1. - self.horizon / 500.) * z,
            self.near * (414. - z) / (414. - self.near),
            z,
            col.x * 0.33,
            col.y * 0.33,
            col.z * 0.33,
            self.alpha,
            0.,
            0.,
            0.,
            0.,
        ]
    }
    pub fn tri(&mut self, a: V, b: V, c: V, col: C) {
        self.data.extend([
            self.project(a, col),
            self.project(b, col),
            self.project(c, col),
        ]);
    }
    pub fn tile(
        &mut self,
        points: [V; 4],
        uv: [[f32; 2]; 4],
        layer: usize,
        mix: f32,
        colors: [C; 4],
    ) {
        let [a, b, c, d] = std::array::from_fn(|i| {
            let mut q = self.project(points[i], colors[i]);
            let t = (q[3] * self.haze).clamp(0., 1.);
            q[8..].copy_from_slice(&[
                uv[i][0],
                uv[i][1],
                layer as f32,
                if layer != 0 { mix } else { mix * (1. - t * t) },
            ]);
            q
        });
        self.data.extend([a, b, c, c, d, a]);
    }
    pub fn quad(&mut self, a: V, b: V, c: V, d: V, col: C) {
        self.grad(a, b, c, d, col, col);
    }
    pub fn grad(&mut self, a: V, b: V, c: V, d: V, col: C, end: C) {
        let [a, b, c, d] = [
            self.project(a, col),
            self.project(b, col),
            self.project(c, end),
            self.project(d, end),
        ];
        self.data.extend([a, b, c, c, d, a]);
    }
    pub fn panel(&mut self, x: f32, y: f32, w: f32, h: f32, c: C, b: C) {
        let [a, e, f, g] = [
            self.p(x, y, c),
            self.p(x + w, y, c),
            self.p(x + w, y + h, b),
            self.p(x, y + h, b),
        ];
        self.data.extend([a, e, f, f, g, a]);
    }
    pub fn rect(&mut self, x: f32, y: f32, w: f32, h: f32, c: C) {
        self.panel(x, y, w, h, c, c);
    }
    pub fn stripe(&mut self, x: f32, y: f32, w: f32, h: f32, slant: f32, c: C) {
        let [a, b, d, e] = [
            self.p(x + slant, y, c),
            self.p(x + w + slant, y, c),
            self.p(x + w, y + h, c),
            self.p(x, y + h, c),
        ];
        self.data.extend([a, b, d, d, e, a]);
    }
    pub fn disc(&mut self, x: f32, y: f32, r: f32, c: C, edge: C, fade: bool) {
        let center = self.p(x, y, c);
        let mut prev = self.p(x + r, y, edge);
        if fade {
            prev[7] = 0.;
        }
        for j in 1..=48 {
            let t = TAU * j as f32 / 48.;
            let mut next = self.p(x + t.cos() * r, y + t.sin() * r, edge);
            if fade {
                next[7] = 0.;
            }
            self.data.extend([center, prev, next]);
            prev = next;
        }
    }
    pub fn glow(&mut self, at: V, r: f32, c: C, alpha: f32) {
        let z = self.forward.dot(at - self.eye);
        if z > self.near.max(0.3) {
            self.lights.push(Flare { z, at, r, c, alpha });
        }
    }
    pub fn finish_lights(&mut self) {
        let depth = self.depth;
        let alpha = self.alpha;
        self.puffs.sort_unstable_by(|a, b| b.z.total_cmp(&a.z));
        for i in 0..self.puffs.len() {
            let Puff {
                at,
                w,
                h,
                col,
                opacity,
                ..
            } = self.puffs[i];
            self.draw_vapor(at, w, h, col, opacity);
        }
        self.puffs.clear();
        self.lights.sort_unstable_by(|a, b| b.z.total_cmp(&a.z));
        for i in 0..self.lights.len() {
            let Flare { z, at, r, c, alpha } = self.lights[i];
            let a = self.project(at, c);
            self.depth = (a[2] / z * 1.02).min(1.);
            self.alpha = alpha;
            let x = self.span * 0.5 * (1. + a[0] / z);
            let y = 500. - 500. * a[1] / z;
            let size = r * self.focus / z;
            if x + size < 0. || x - size > self.span || y + size < 0. || y - size > 1000. {
                continue;
            }
            self.alpha *= 0.43;
            self.disc(x, y, size, c, c, true);
            self.alpha *= 1.6;
            self.disc(x, y, size * 0.48, c, c, true);
        }
        self.lights.clear();
        self.depth = depth;
        self.alpha = alpha;
    }
    pub fn vapor(&mut self, at: V, w: f32, h: f32, col: C, opacity: f32) {
        let z = self.forward.dot(at - self.eye);
        if z > self.near.max(0.3) {
            self.puffs.push(Puff {
                z,
                at,
                w,
                h,
                col,
                opacity,
            });
        }
    }
    fn draw_vapor(&mut self, p: V, w: f32, h: f32, col: C, opacity: f32) {
        let x = self.right * w;
        let y = self.up * h;
        self.alpha = opacity;
        self.tile(
            [p - x - y, p + x - y, p + x + y, p - x + y],
            [[0., 0.], [1., 0.], [1., 1.], [0., 1.]],
            1,
            1.,
            [col * 0.7, col * 0.77, col * 1.2, col],
        );
        self.alpha = 1.;
    }
    pub fn width(&self, msg: &str, h: f32) -> f32 {
        msg.bytes()
            .map(|b| self.letters[(b.clamp(32, 126) - 32) as usize].width + 0.095)
            .sum::<f32>()
            * h
    }
    pub fn text(&mut self, x: f32, y: f32, h: f32, msg: &str, col: C, italic: f32) {
        self.typeset(x, y, h, msg, col, italic, 1., false);
    }
    /// Both faces have identical advance widths. Condensing is independent
    /// of the rake, so the lean still matches on long car and route names.
    pub fn typeset(
        &mut self,
        mut x: f32,
        y: f32,
        h: f32,
        msg: &str,
        col: C,
        italic: f32,
        stretch: f32,
        bold: bool,
    ) {
        let (offset, cols, pitch) = if bold { (95, 4, 128.) } else { (0, 6, 84.) };
        for b in msg.bytes() {
            let i = (b.clamp(32, 126) - 32) as usize;
            let l = self.letters[offset + i];
            if l.size > 0. {
                // Leave two texels of clear gutter to either side for bilinear sampling.
                let at = |u: f32, w: f32| {
                    let v = l.top + l.size * w;
                    let z = l.left + l.size * u;
                    let mut p = self.p(x + h * (z * stretch + (1. - v) * italic), y + h * v, col);
                    p[8..].copy_from_slice(&[
                        ((i % cols) as f32 + u) * (pitch / 512.),
                        (((i / cols) % cols) as f32 + w) * (pitch / 512.),
                        l.layer,
                        1.,
                    ]);
                    p
                };
                let l = 2. / pitch;
                let r = 1. - l;
                let [a, b, c, d] = [at(l, l), at(r, l), at(r, r), at(l, r)];
                self.data.extend([a, b, c, c, d, a]);
            }
            x += h * (l.width + 0.095) * stretch;
        }
    }
    pub fn right_text(&mut self, x: f32, y: f32, h: f32, msg: &str, c: C) {
        self.text(x - self.width(msg, h), y, h, msg, c, 0.);
    }
}
