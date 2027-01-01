//! Independent finite-cylinder/triangle test. It uses no road sweeps.
//! Clip each road triangle to the two shoulder planes. Project the remaining
//! convex polygon along the axle. Its closest edge, or the origin if inside,
//! gives the smallest radius at which any part of the tyre touches this face.
use crate::race::{Driver, road::Surface};
use crate::track::Track;
use glam::{Quat as Q, Vec2 as P, Vec3 as V};
use std::collections::BTreeMap;
type Face = ([V; 3], u32);

pub struct Deck {
    bins: BTreeMap<(i32, i32), Vec<Face>>,
}

fn cell(x: f32) -> i32 {
    (x * 0.5).floor() as i32
}
impl Deck {
    pub fn new(course: usize) -> Self {
        let mut deck = Self {
            bins: BTreeMap::new(),
        };
        let raw: [&[u8]; 3] = [
            include_bytes!("../src/bedroom.road"),
            include_bytes!("../src/kitchen.road"),
            include_bytes!("../src/lawn.road"),
        ];
        let cut: &[u8] = if course == 0 {
            include_bytes!("../src/shortcut.road")
        } else {
            &[]
        };
        for packet in raw[course].chunks_exact(40).chain(cut.chunks_exact(40)) {
            let num = |i: usize| u32::from_le_bytes(packet[4 * i..4 * i + 4].try_into().unwrap());
            let v: [V; 3] = std::array::from_fn(|i| {
                V::from_array(std::array::from_fn(|k| f32::from_bits(num(1 + i * 3 + k))))
            });
            let lo = v[0].min(v[1]).min(v[2]) - V::splat(0.75);
            let hi = v[0].max(v[1]).max(v[2]) + V::splat(0.75);
            for x in cell(lo.x)..=cell(hi.x) {
                for z in cell(lo.z)..=cell(hi.z) {
                    deck.bins.entry((x, z)).or_default().push((v, num(0)));
                }
            }
        }
        deck
    }
    pub fn penetration(
        &self,
        track: &Track,
        p: Driver,
        centre: V,
        q: Q,
        half: f32,
        radius: f32,
    ) -> f32 {
        self.overlap(track, p, centre, q, half, radius).max(0.)
    }
    /// Negative when clear. Cap the air gap just beyond the contact tolerance.
    pub fn overlap(
        &self,
        track: &Track,
        p: Driver,
        centre: V,
        q: Q,
        half: f32,
        radius: f32,
    ) -> f32 {
        const SEPARATED: f32 = -0.00015;
        let Some(candidates) = self.bins.get(&(cell(centre.x), cell(centre.z))) else {
            return SEPARATED;
        };
        let mut depth = SEPARATED;
        let reach = (radius - SEPARATED).hypot(half - SEPARATED);
        assert!(reach < 0.75);
        for &(v, tag) in candidates {
            if tag == Surface::Cut as u32 && !p.shortcut
                || tag == Surface::Card as u32
                    && !(p.climbing
                        || p.approach == crate::race::road::Line::Deck
                            && track
                                .jumps
                                .iter()
                                .any(|j| ((j.lip - track.wrap(p.d)) - j.ramp).abs() < 1.6))
            {
                continue;
            }
            let [a, b, c] = v.map(|u| u - centre);
            if a.min(b).min(c).max_element() > reach || a.max(b).max(c).min_element() < -reach {
                continue;
            }
            let vs = [a, b, c].map(|u| q.conjugate() * u);
            if !intersects(vs, half - depth, radius - depth) {
                continue;
            }
            let mut hi = half;
            for _ in 0..15 {
                let mid = (depth + hi) * 0.5;
                if intersects(vs, half - mid, radius - mid) {
                    depth = mid;
                } else {
                    hi = mid;
                }
            }
        }
        depth
    }
}

fn intersects(v: [V; 3], half: f32, r: f32) -> bool {
    if half <= 0. || r <= 0. {
        return false;
    }
    let mut projected = [P::ZERO; 6];
    let mut count = 0;
    for i in 0..3 {
        let a = v[i];
        let b = v[(i + 1) % 3];
        let d = b - a;
        if d.x == 0. && a.x.abs() > half {
            continue;
        }
        let (lo, hi) = if d.x != 0. {
            let s = (-half - a.x) / d.x;
            let t = (half - a.x) / d.x;
            (s.min(t).max(0.), s.max(t).min(1.))
        } else {
            (0., 1.)
        };
        if lo > hi {
            continue;
        }
        for t in [lo, hi] {
            let u = a + t * d;
            projected[count] = P::new(u.y, u.z);
            count += 1;
        }
    }
    let mut pos = false;
    let mut neg = false;
    for j in 0..count {
        let a = projected[j];
        let b = projected[(j + 1) % count];
        let d = b - a;
        let t = if d.length_squared() < 1e-18 {
            0.
        } else {
            (-d.dot(a) / d.length_squared()).clamp(0., 1.)
        };
        if (a + d * t).length_squared() < r * r {
            return true;
        }
        let area = a.perp_dot(b);
        pos |= area > 1e-10;
        neg |= area < -1e-10;
    }
    pos != neg
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn catches_rim_edges_and_full_faces() {
        let v = [
            V::new(-1., -0.43, -2.),
            V::new(-1., -0.43, 2.),
            V::new(1., -0.43, 0.),
        ];
        assert!(intersects(v, 0.2, 0.44));
        assert!(!intersects(v, 0.2, 0.42));
        let face = [
            V::new(0.19, -2., -2.),
            V::new(0.19, 0., 2.),
            V::new(0.19, 2., -2.),
        ];
        assert!(intersects(face, 0.2, 0.1));
        assert!(!intersects(face, 0.18, 0.1));
        assert!(!intersects([V::new(0.23, 0.04, 0.04); 3], 0.19, 0.1));
    }
}
