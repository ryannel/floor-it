//! Where the morning sun reaches, shared by both seats and the suspended dust.
//! tools/daylight.py packs the four moments vertically inside each Z slice.
//! The alpha of the first moment is visibility through the actual windows.
use glam::Vec3;

pub const LOW: [f32; 3] = [-79., 0., -151.];
pub const HIGH: [f32; 3] = [264., 145., 112.];
pub const CELLS: [u32; 3] = [192, 82, 148];
const NX: usize = CELLS[0] as usize;
const NY: usize = CELLS[1] as usize;
const NZ: usize = CELLS[2] as usize;
pub static FIELD: &[u8; NX * NY * NZ * 16] = include_bytes!("daylight.rgba");

pub fn visibility(at: Vec3) -> f32 {
    let low = Vec3::from_array(LOW);
    let extent = Vec3::from_array(HIGH) - low;
    let size = Vec3::from_array(CELLS.map(|n| n as f32));
    let cell =
        ((at - low) * (size / extent) - Vec3::splat(0.5)).clamp(Vec3::ZERO, size - Vec3::ONE);
    let [x, y, z] = cell.as_uvec3().to_array().map(|n| n as usize);
    let t = cell - cell.floor();
    let mix = |a: f32, b: f32, u: f32| a + (b - a) * u;
    let slice = |k| {
        let row = |j| {
            let i: usize = 4 * (NX * (k * NY * 4 + j) + x) + 3;
            let right = if x + 1 == NX { i } else { i + 4 };
            mix(FIELD[i] as f32, FIELD[right] as f32, t.x)
        };
        mix(row(y), row((y + 1).min(NY - 1)), t.y)
    };
    mix(slice(z), slice((z + 1).min(NZ - 1)), t.z) / 255.
}
