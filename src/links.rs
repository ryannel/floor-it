//! The rigid links are solved in the moving sprung frame. The tyre and
//! the steering pivot use this same solution in road queries and drawing.
use super::{Spec, Springs};
use thrum::ride::ParallelArm;
include!("link_specs.rs");

#[derive(Clone, Copy, Debug)]
pub struct Linkage {
    pub inner: f32,
    pub half: f32,
    pub attachment: f32,
    pub stagger: [f32; 2],
    pub towers: [[f32; 3]; 2],
    pub barrels: [f32; 2],
}

#[derive(Clone, Copy, Debug)]
pub struct Corner {
    pub hub: [f32; 3],
    pub lower: [f32; 3],
    pub upper: [f32; 3],
    pub swivel: f32,
    pub eye: [f32; 3],
    pub tower: [f32; 3],
    pub barrel: f32,
}

impl Linkage {
    pub fn fit(self, d: Spec, ride: &Springs, i: usize) -> Corner {
        let (x, z) = d.location(i);
        let y = d.radius(i);
        let s = x.signum();
        let a = i / 2;
        let (sin_r, cos_r) = ride.roll.sin_cos();
        let (sin_p, cos_p) = ride.pitch.sin_cos();
        let out = sin_r * cos_p;
        let vertical = cos_r * cos_p;
        let neutral = d.r + x * out + (y - d.r) * vertical - z * sin_p;
        let rise = ride.wheel(d, i) - ride.heave - neutral;
        let span = d.x - d.pin - self.inner;
        let arc = ParallelArm::fit(span, rise, [s * out, vertical]);
        let [dx, dy] = arc.shift;
        let [ex, ey] = arc.pickup(self.attachment);
        let [tx, ty, tz] = self.towers[a];
        Corner {
            hub: [x + s * dx, y + dy, z],
            lower: [s * self.inner, y - self.half, z],
            upper: [s * self.inner, y + self.half, z],
            swivel: s * arc.angle,
            eye: [
                s * (self.inner + self.attachment * span + ex),
                y - self.half + ey,
                z + self.stagger[a],
            ],
            tower: [s * tx, ty, tz],
            barrel: self.barrels[a],
        }
    }
}

impl Spec {
    pub fn linkage(self) -> Option<Linkage> {
        linkage_for(self.id)
    }
}
