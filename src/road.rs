//! Contact samples for one rigid set of pickup points. The pictures and the
//! solver share the same transform, even on a ramp or the hinged shortcut.
use super::{Driver, Kit};
use crate::{
    suspension::{Road, Spec},
    track::{Track, smooth},
};
use glam::{Quat as Q, Vec3 as V, vec3 as v};
use std::sync::OnceLock;
use thrum::ride::{Patch, RoadMesh};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[repr(u32)]
pub enum Surface {
    #[default]
    Air,
    Oak,
    Tile,
    Turf,
    Tape,
    Ruler,
    Card,
    Cut,
    Cloth,
    Soil,
    Milk,
    Shag,
    Quilt,
    Fleece,
}

/// Directions for the cylinder sweep at a moving knuckle.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Sweep {
    Tangent,
    AxlePlane,
    Vertical,
    Bisector,
}

impl Surface {
    pub fn pile(self) -> bool {
        matches!(self, Self::Shag | Self::Quilt | Self::Fleece)
    }

    fn from_tag(tag: u32) -> Self {
        use Surface::*;
        [
            Air, Oak, Tile, Turf, Tape, Ruler, Card, Cut, Cloth, Soil, Milk, Shag, Quilt, Fleece,
        ][tag as usize]
    }
}

/// Deterministic spatial micro-undulations so both axles read the exact same
/// plank crown, tile grout, textile weave, or lawn tussock at speed.
/// Strictly zero below 0.6 units/s so parked cars and static contact checks stay exact.
fn surface_texture(material: Surface, point: V, speed: f32) -> f32 {
    let roll = smooth((speed - 0.6) / 3.2) * super::handling::dynamics().suspension.micro_texture_scale;
    if roll <= 0. {
        return 0.;
    }
    let x = point.x;
    let z = point.z;
    let wave = match material {
        Surface::Air | Surface::Milk => 0.,
        Surface::Oak => 0.0022 * ((x * 1.45).sin() * 0.6 + (z * 1.15 + x * 0.35).cos() * 0.4),
        Surface::Tile => {
            let seam_x = (x * 1.25).sin().abs().powi(10);
            let seam_z = (z * 1.25).sin().abs().powi(10);
            -0.0030 * seam_x.max(seam_z)
        }
        Surface::Tape | Surface::Card | Surface::Ruler | Surface::Cut => {
            0.0016 * (x * 1.7 + z * 1.9).sin()
        }
        Surface::Cloth | Surface::Shag | Surface::Quilt | Surface::Fleece => {
            0.0048 * ((x * 1.95).sin() * (z * 1.55).cos() + 0.35 * (x * 3.1 - z * 2.4).sin())
        }
        Surface::Turf => {
            0.0075 * ((x * 2.1 + z * 1.4).sin() * 0.6 + (z * 2.8 - x * 1.7).cos() * 0.4)
        }
        Surface::Soil => {
            0.0105 * ((x * 2.4 - z * 1.8).sin() * 0.55 + (x * 1.3 + z * 3.2).cos() * 0.45)
        }
    };
    roll * wave
}
#[derive(Clone, Copy, Debug)]
pub struct Foot {
    pub material: Surface,
    pub point: V,
    pub normal: V,
    pub height: f32,
    pub rocker: f32,
    pub partner: Option<Surface>,
}
impl Default for Foot {
    fn default() -> Self {
        Self {
            material: Surface::Air,
            point: V::ZERO,
            normal: V::Y,
            height: 0.,
            rocker: 0.,
            partner: None,
        }
    }
}
impl From<Patch> for Foot {
    fn from(h: Patch) -> Self {
        Self {
            material: Surface::from_tag(h.tag),
            point: V::from_array(h.point),
            normal: V::from_array(h.normal),
            height: h.height,
            rocker: 0.,
            partner: None,
        }
    }
}

fn read(data: &'static [u8]) -> impl Iterator<Item = ([[f32; 3]; 3], u32)> {
    assert_eq!(data.len() % 40, 0);
    data.chunks_exact(40).map(|p| {
        let word = |i: usize| p[4 * i..4 * i + 4].try_into().expect("a four-byte word");
        let points = std::array::from_fn(|i| {
            std::array::from_fn(|j| f32::from_le_bytes(word(1 + 3 * i + j)))
        });
        (points, u32::from_le_bytes(word(0)))
    })
}

pub fn mesh(w: &Track) -> Option<&'static RoadMesh> {
    static ROADS: [OnceLock<RoadMesh>; 3] = [const { OnceLock::new() }; 3];
    let decks: [&[u8]; 3] = [
        include_bytes!("bedroom.road"),
        include_bytes!("kitchen.road"),
        include_bytes!("lawn.road"),
    ];
    Some(ROADS.get(w.id)?.get_or_init(|| {
        let cut: &[u8] = if w.id == 0 {
            include_bytes!("shortcut.road")
        } else {
            &[]
        };
        RoadMesh::new(read(decks[w.id]).chain(read(cut)))
    }))
}

impl Driver {
    pub fn chassis(&self, w: &Track, t: f32) -> (V, Q) {
        let p = self;
        let base = p.frame(w);
        let slip = if w.id < 3 {
            0.
        } else {
            -(p.dx / (10. + p.speed)).atan() * 0.673
        };
        let bob = if w.id == 4 {
            0.068 + 0.048 * (p.d * 0.717 + t * 2.35).sin()
        } else {
            0.
        };
        // Settle towards the horizon once clear of the ramp. Ease the nose
        // into landings so the bend stays visible through the windscreen.
        // Pitch from tyre contact still reaches both body and camera unfiltered.
        let clearance = (p.height - w.ramp(w.wrap(p.d), p.x)).max(0.);
        let glide = if w.id < 3 {
            smooth(clearance / 0.96)
        } else {
            0.
        };
        let dip = if w.id < 3 {
            p.angle.min(0.) * (1. - 0.305 * smooth(p.height / 1.1))
        } else {
            0.
        };
        let pitch = base.pitch() + p.angle - p.angle.max(0.) * 0.71 * glide - dip
            + if w.id == 4 {
                0.039 * (p.d * 0.497 + t * 3.165).sin() + 0.055
            } else {
                0.
            };
        let bank = match w.id {
            3 => p.bank * 1.52,
            4 => p.bank * 0.52,
            _ => {
                if p.grounded() {
                    0.
                } else {
                    p.bank * 0.414 * smooth(p.height / 1.05)
                }
            }
        };
        let at = base.at + base.up * (p.rise(w) + bob + if w.id < 3 { 0. } else { 0.012 });
        let q = Q::from_rotation_y(base.yaw() + slip + p.yaw)
            * Q::from_rotation_x(pitch)
            * Q::from_rotation_z(bank);

        (at, q)
    }

    pub fn sample(&self, w: &Track, s: Spec, rack: f32) -> [Foot; 4] {
        self.support(w, s, rack, Sweep::Tangent)
    }

    fn support(&self, w: &Track, s: Spec, rack: f32, arc: Sweep) -> [Foot; 4] {
        let Some(mesh) = mesh(w) else {
            return [Foot::default(); 4];
        };
        let (at, q) = self.chassis(w, 0.);
        let up = q * V::Y;
        let allow_ramp = self.climbing
            || self.approach == Line::Deck
                && w.jumps.iter().any(|j| {
                    let distance = j.lip - w.wrap(self.d);
                    distance > j.ramp - 1.6 && distance < j.ramp + 1.6
                });
        let tilt = self.springs.articulation(s);
        let outside = w.beside_plank(self.d, self.x);
        let layer = |tag: u32| match Surface::from_tag(tag) {
            Surface::Ruler => !outside,
            Surface::Cut => self.shortcut,
            Surface::Card => allow_ramp,
            _ => true,
        };
        std::array::from_fn(|i| {
            let (x, z) = s.location(i);
            let r = s.radius(i);
            // The RC wheel travels along a circle. Sweep the cylinder along
            // that circle's tangent at the current pose. A vertical sweep
            // would miss a sidewall brushing the upper edge of a strip of
            // tape. Convert the result back to a vertical strut coordinate.
            let (x, z, axle, path, shift) = if let Some(links) = s.linkage() {
                let body =
                    Q::from_rotation_x(self.springs.pitch) * Q::from_rotation_z(self.springs.roll);
                let frame = links.fit(s, &self.springs, i);
                let point = body * (V::from(frame.hub) - s.r * V::Y);
                let tangent = q * body * Q::from_rotation_z(frame.swivel) * V::Y;
                let axis = match arc {
                    Sweep::Tangent => tangent,
                    // Perpendicular to the spindle, so the shoulder planes
                    // stay fixed even when grazing the edge of a strip.
                    Sweep::AxlePlane => q * body * V::Y,
                    Sweep::Vertical => up,
                    Sweep::Bisector => up.lerp(tangent, 0.5).normalize(),
                };
                (point.x, point.z, body, axis, self.springs.wheel(s, i) - r)
            } else {
                (x, z, Q::from_rotation_z(tilt[i / 2]), up, 0.)
            };
            let spindle = q * axle * Q::from_rotation_y(s.steering_angle(i, rack)) * V::X;
            let sample = |across: f32, along: f32| {
                let hub = at + q * v(x + across, r + shift, z + along);
                mesh.contact_axle(
                    hub.to_array(),
                    path.to_array(),
                    spindle.to_array(),
                    r,
                    1.43 * s.h,
                    -1.47..=1.36,
                    layer,
                )
                .map(|hit| {
                    let mut foot = Foot::from(hit);
                    if s.linkage().is_some() {
                        foot.height = shift + foot.height * path.dot(up);
                    }
                    foot
                })
                .unwrap_or_else(|| Foot {
                    point: hub - up * (r + 1.48),
                    height: -1.48,
                    ..Foot::default()
                })
            };
            if !s.tandem() || i < 2 {
                return sample(0., 0.);
            }
            // The spindle rolls with the axle, so the two ends of the beam
            // also shift laterally in opposite directions as the beam rocks.
            let (beam, [a, b]) = thrum::ride::WalkingBeam::follow(
                Spec::SPACING,
                Spec::PITCH_STOP,
                tilt[i / 2],
                |[dx, dz]| {
                    let f = sample(dx, dz);
                    (f.height, f)
                },
            );
            let [l, f] = beam.load;
            let primary = if l > f || l == f && a.height >= b.height {
                a
            } else {
                b
            };
            Foot {
                point: a.point * l + b.point * f,
                normal: (a.normal * l + b.normal * f)
                    .try_normalize()
                    .unwrap_or(V::Y),
                height: beam.height,
                rocker: beam.pitch,
                partner: if l == f && a.material != b.material {
                    Some(if primary.material == a.material {
                        b.material
                    } else {
                        a.material
                    })
                } else {
                    None
                },
                ..primary
            }
        })
    }

    pub fn repose(&mut self, w: &Track, k: Kit) {
        if w.id >= 3 {
            return;
        }
        let spec = k.spec();
        for _ in 0..3 {
            self.springs.tilt = self.springs.articulation(spec);
            self.ground = self.sample(w, spec, self.springs.rack);
            if !self.grounded() {
                break;
            }
            self.springs.rocker = [self.ground[2].rocker, self.ground[3].rocker];
            self.springs
                .reset(spec.rig(k.firm), self.ground.map(|patch| patch.height));
        }
        if self.grounded() {
            let initial = self.springs;
            self.settle_links(w, spec, |heights| {
                let mut pose = initial;
                pose.reset(spec.rig(k.firm), heights);
                pose
            });
        }
    }

    /// A link moves the hub sideways on a slope. Solve the coupled
    /// contact heights without advancing time a second time.
    fn settle_links(
        &mut self,
        w: &Track,
        s: Spec,
        mut fit: impl FnMut([f32; 4]) -> crate::suspension::Springs,
    ) {
        if s.linkage().is_none() {
            return;
        }
        const TOLERANCE: f32 = 0.000002;
        const MAX_TRIALS: usize = 24;
        let mut best = (f32::INFINITY, self.springs, self.ground);
        // A grazing sidewall can leave the tyre exactly between two faces.
        // Try the plane normal to the spindle before the vertical sweep.
        let original = self.ground.map(|patch| patch.height);
        for arc in [
            Sweep::Tangent,
            Sweep::AxlePlane,
            Sweep::Vertical,
            Sweep::Bisector,
        ] {
            if arc != Sweep::Tangent {
                self.springs = fit(original);
            }
            let mut probes = [thrum::ride::ContactSearch::default(); 4];
            let mut trial = original;
            let mut rim = [Foot::default(); 4];
            for pass in 0..=MAX_TRIALS {
                self.ground = self.support(w, s, self.springs.rack, arc);
                if arc == Sweep::AxlePlane && pass >= 8 {
                    self.seat_on_edge(w, s, &rim);
                }
                let error: [f32; 4] = std::array::from_fn(|j| self.ground[j].height - trial[j]);
                let distance = error.map(f32::abs).into_iter().fold(0., f32::max);
                if distance < TOLERANCE {
                    return;
                }
                if distance < best.0 {
                    best = (distance, self.springs, self.ground);
                }
                if pass == MAX_TRIALS {
                    break;
                }
                trial = std::array::from_fn(|j| {
                    if error[j] > TOLERANCE {
                        rim[j] = self.ground[j];
                    }
                    probes[j].refine(trial[j], self.ground[j].height)
                });
                self.springs = fit(trial);
            }
            if best.0 < 0.00003 {
                break;
            }
        }
        self.springs = best.1;
        self.ground = best.2;
    }

    // At a step, a vertical sweep can switch between upper and lower
    // faces without ever seating on either. Test whether the last point
    // on the raised lip is touching the actual cylinder at this pose.
    fn seat_on_edge(&mut self, w: &Track, s: Spec, rim: &[Foot; 4]) {
        let Some(links) = s.linkage() else { return };
        let (origin, q) = self.chassis(w, 0.);
        let body = Q::from_rotation_x(self.springs.pitch) * Q::from_rotation_z(self.springs.roll);
        for (j, h) in rim.iter().enumerate() {
            let centre = self.springs.wheel(s, j);
            let rise = centre - s.radius(j);
            if self.springs.contacts & (1 << j) == 0 || self.ground[j].height >= rise - 0.000005 {
                continue;
            }
            let hub = V::from(links.fit(s, &self.springs, j).hub);
            let position =
                origin + q * (body * (hub - V::Y * s.r) + V::Y * (s.r + self.springs.heave));
            let spindle =
                q * body * Q::from_rotation_y(s.steering_angle(j, self.springs.rack)) * V::X;
            let step = h.point - position;
            let side = step.dot(spindle);
            let axial = side.abs() - s.h * 0.715;
            let radial = (step - side * spindle).length() - s.radius(j);
            if h.material != Surface::Air && axial.max(radial).abs() < 0.000005 {
                self.ground[j] = Foot { height: rise, ..*h };
            }
        }
    }

    pub fn set_down(&mut self, w: &Track, k: Kit, mut road: Road) {
        let s = k.spec();
        road.firm = k.firm;
        if w.id < 3 {
            let rack = self.springs.steer_next(road.rack, super::STEP);
            self.ground = self.sample(w, s, rack);
            // The arc is a moving reference frame. Transfer it back to the
            // struts as soon as the first extended wheel encounters a hill,
            // a landing on tape or the kitchen floor.
            if road.flying
                && self.vy < 0.
                && self.ground.iter().enumerate().any(|(i, f)| {
                    f.material != Surface::Air
                        && f.height >= self.springs.height(s, i) + self.springs.travel[i]
                })
            {
                self.springs.heave += self.height;
                self.springs.pitch += self.angle.min(0.) * 0.305 * smooth(self.height / 1.1);
                self.springs.roll += self.bank * 0.414 * smooth(self.height / 1.05);
                self.height = 0.;
                road.flying = false;
                road.touchdown = -self.vy;
                self.vy = 0.;
                self.angle = 0.;
                if self.air > 0.244 {
                    self.land = 0.244;
                }
                self.air = 0.;
                self.ground = self.sample(w, s, rack);
            }
            if !road.flying && road.tread.is_some() && s.linkage().is_none() {
                for patch in &mut self.ground {
                    patch.height += surface_texture(patch.material, patch.point, road.speed);
                }
            }
            road.heights = self.ground.map(|patch| patch.height);
        }
        road.tuning = super::handling::dynamics().rig_scale();
        let initial = self.springs;
        self.springs.advance(s, road, super::STEP);
        if w.id < 3 && !road.flying {
            self.settle_links(w, s, |heights| {
                let mut next = initial;
                road.heights = heights;
                next.advance(s, road, super::STEP);
                next
            });
        }
        // A missing surface isn't a bump stop. Keep the contact bits in
        // sync with the same material query the horizontal tyre solve uses.
        if w.id < 3 {
            for j in 0..4 {
                if self.ground[j].material == Surface::Air {
                    self.springs.contacts &= !(1 << j);
                    self.springs.load[j] = 0.;
                }
            }
        }
        if s.tandem() {
            for j in 0..2 {
                // An unloaded corner on a bank can still graze the high
                // edge of a strip of tape. Let it relax during a jump.
                let free = road.flying || self.ground[j + 2].material == Surface::Air;
                let arm = &mut self.springs.rocker[j];
                *arm = if free {
                    *arm * 0.928
                } else {
                    self.ground[j + 2].rocker
                };
            }
        }
        if k.guest
            && let Some(part) = s.joints.first()
        {
            let dt = super::STEP;
            let grip = &self.springs;
            let motion = &mut self.motion;
            if part.ratio != 0. {
                // A wind-up key follows the driven axle through wheelspin and air.
                let distance = (grip.rolling[2] + grip.rolling[3]) * (0.5 * dt);
                motion.angle =
                    (motion.angle + distance * part.ratio / s.r).rem_euclid(std::f32::consts::TAU);
            } else {
                // The bell swings over tape joins. The dinosaur chatters when
                // the throttle opens. Both respond to the actual landing.
                let kick = grip.piston.into_iter().fold(0.0_f32, |a, b| a.max(b.abs()));
                let goal = if k.toy == 3 {
                    if self.burn {
                        0.5 + 0.48 * (self.boost_age * 24. + self.d * 0.36).sin()
                    } else {
                        0.06 + grip.brake * 0.66 + self.land * 2.7
                    }
                } else {
                    0.14 + grip.brake * 0.54 + grip.rack.abs() * 0.15 + grip.pitch * 2.1
                };
                let limit = part.turns[0].travel;
                motion.speed += ((goal.clamp(0., 1.) * limit - motion.angle) * 306.
                    + kick.min(1.7) * limit * 42.
                    - motion.speed * 7.)
                    * dt;
                let next = motion.angle + motion.speed * dt;
                motion.angle = next.clamp(0., limit);
                if motion.angle != next {
                    motion.speed *= -0.46;
                }
            }
        }
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Attachment {
    pub angle: f32,
    speed: f32,
}
/// Identify the deck for wheel sampling. Only a physical edge can deflect a car.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Line {
    #[default]
    Free,
    Left,
    Deck,
    Right,
}
impl Driver {
    pub fn approach_ramp(&mut self, w: &Track) {
        self.approach = Line::Free;
        if w.id > 2 {
            return;
        }
        let s = w.wrap(self.d);
        for j in w.jumps {
            if s >= j.lip - j.ramp - 1.6 && s <= j.lip + 1.6 {
                self.approach = if self.x < j.x - j.half {
                    Line::Left
                } else if self.x > j.x + j.half {
                    Line::Right
                } else {
                    Line::Deck
                };
                break;
            }
        }
    }
}
