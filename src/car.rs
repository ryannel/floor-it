//! One set of pivots for motion, lighting, glass and the toy box.
include!("ports.rs");
use crate::race::Bench;
use crate::rules::GUEST_STRIDE;
use crate::suspension::{HINGE, LIFT_ANGLE, Spec, Springs, TOYS};
use glam::{EulerRot, Quat as Q, Vec3 as V, vec3 as v};
use thrum::{Angle, Color, Draw3d, Light3d, Material, ShownModel};

#[derive(Clone, Copy, Debug, Default)]
pub struct Pose {
    pub at: V,
    pub q: Q,
    pub size: f32,
}
impl Pose {
    pub fn p(self, p: V) -> V {
        self.at + self.q * (p * self.size)
    }
    pub fn joint(self, offset: V, rot: Q) -> Self {
        Self {
            at: self.p(offset),
            q: self.q * rot,
            ..self
        }
    }
    pub fn apply(self, item: &mut ShownModel, stretch: V) {
        let (y, x, z) = self.q.to_euler(EulerRot::YXZ);
        item.turn_y(y);
        item.turn_x(x);
        item.turn_z(z);
        item.offset(self.at.to_array());
        let s = stretch * self.size;
        item.scale_xyz(s.x, s.y, s.z);
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Car {
    pub guest: bool,
    pub accessory_angle: f32,
    /// Selection lighting of this casting in the toy box, from zero to one.
    pub picked: f32,
    pub toy: usize,
    pub root: Pose,
    pub springs: Springs,
    pub boost: bool,
    pub active: bool,
}
impl Car {
    pub fn tray(k: usize) -> Self {
        // Camera and objects are in the same basis as the camera in render_toybox.py.
        let [x, z, yaw, size] = TOYS[k].tray;
        Self {
            toy: k,
            root: Pose {
                at: v(x, 0.006, z),
                q: Q::from_rotation_y(yaw),
                size,
            },
            active: true,
            ..Self::default()
        }
    }
    pub fn body(self) -> Pose {
        let s = self.springs;
        // Roll about axle height. Rotating around the ground made high
        // travel tyres cut through the chassis at full lock and compression.
        let q = Q::from_rotation_x(s.pitch) * Q::from_rotation_z(s.roll);
        let pivot = V::Y * self.spec().r;
        self.root.joint(V::Y * s.heave + pivot - q * pivot, q)
    }
    pub fn spec(self) -> Spec {
        if self.guest {
            crate::race::GUEST_SPECS[self.toy]
        } else {
            TOYS[self.toy]
        }
    }
    pub fn steering(self) -> Pose {
        self.body().joint(
            self.spec().steering.into(),
            Q::from_rotation_x(-0.55) * Q::from_rotation_z(-1.83 * self.springs.rack),
        )
    }
    /// Parallel arms rotate about their own inboard pins. Only the spring
    /// changes axial scale. The piston slides inside a fixed-length barrel.
    fn linked(self, part: usize, item: &mut ShownModel) -> bool {
        if !matches!(part, 1..=16 | 21..=32) {
            return false;
        }
        let d = self.spec();
        let Some(links) = d.linkage() else {
            return false;
        };
        let j = (part - 1) % 4;
        let s = self.springs;
        let frame = links.fit(d, &s, j);
        let side = if j % 2 == 0 {
            Q::from_rotation_y(std::f32::consts::PI)
        } else {
            Q::IDENTITY
        };
        let (p, q, scale) = match part {
            1..=4 => {
                let yaw = Q::from_rotation_y(d.steering_angle(j, s.rack));
                let spin = Q::from_rotation_x(-s.spin[j]);
                let r = d.radius(j) / d.r;
                (frame.hub, yaw * spin * side, v(1., r, r))
            }
            9..=12 => (frame.hub, side, V::ONE),
            13..=16 | 21..=24 => {
                let pin = if part < 17 { frame.lower } else { frame.upper };
                (pin, Q::from_rotation_z(frame.swivel) * side, V::ONE)
            }
            _ => {
                let axis = V::from(frame.tower) - V::from(frame.eye);
                let angle = Q::from_rotation_arc(V::Y, axis.normalize_or(V::Y));
                let at = if (25..=28).contains(&part) {
                    frame.tower
                } else {
                    frame.eye
                };
                let length = if part <= 8 {
                    axis.length()
                } else {
                    frame.barrel
                };
                (at, angle, v(1., length, 1.))
            }
        };
        self.body().joint(p.into(), q).apply(item, scale);
        true
    }
    pub fn place(self, part: usize, item: &mut ShownModel) {
        if self.guest && self.linked(part, item) {
            return;
        }
        let s = self.springs;
        let d = self.spec();
        let body = self.body();
        let (pose, stretch) = match part {
            0 => (body, V::ONE),
            17 => (self.steering(), V::ONE),
            18 => {
                if s.lift > 0.12 {
                    item.material(Material::glowing(Color::hex(0xffe6ae)).glow(3));
                }
                (body, V::ONE)
            }
            19 => {
                if s.brake > 0.09 {
                    item.material(Material::glowing(Color::hex(0xff1a05)).glow(3));
                }
                (body, V::ONE)
            }
            3 | 4 | 20..=23 if d.tandem() => {
                let j = if part < 5 {
                    part - 1
                } else {
                    2 + (part - 20) % 2
                };
                let (x, z) = d.location(j);
                let centre = v(x, s.wheel(d, j), z);
                let side = if x < 0. {
                    Q::from_rotation_y(std::f32::consts::PI)
                } else {
                    Q::IDENTITY
                };
                let spindle = Q::from_rotation_z(s.tilt[1]);
                let beam = spindle * Q::from_rotation_x(s.rocker[j - 2]);
                if part == 20 || part == 21 {
                    (self.root.joint(centre, beam * side), V::ONE)
                } else {
                    let half = crate::suspension::Spec::SPACING * 0.5;
                    let shift = if part >= 22 { half } else { -half };
                    let hub = centre + beam * V::Z * shift;
                    let pose = spindle * Q::from_rotation_x(-s.spin[j]) * side;
                    let ratio = d.radius(j) / d.r;
                    (self.root.joint(hub, pose), v(1., ratio, ratio))
                }
            }
            20 | 21 if self.guest && self.toy == 8 => {
                return self.place(part - 17, item);
            }
            20 if self.guest => {
                let j = d.joints[0];
                (
                    body.joint(
                        j.pivot.into(),
                        Q::from_axis_angle(j.turns[0].axis.into(), self.accessory_angle),
                    ),
                    V::ONE,
                )
            }
            20 | 21 => {
                if part == 21 && s.lift > 0.59 {
                    item.material(Material::glowing(Color::hex(0xffedc1)).glow(3));
                }
                (
                    body.joint(HINGE.into(), Q::from_rotation_x(s.lift * LIFT_ANGLE)),
                    V::ONE,
                )
            }
            _ => {
                let j = (part - 1) % 4;
                let (x, z) = d.location(j);
                let sign = x.signum();
                let side = if x < 0. {
                    Q::from_rotation_y(std::f32::consts::PI)
                } else {
                    Q::IDENTITY
                };
                let centre = v(x, s.wheel(d, j), z);
                let lean = Q::from_rotation_z(s.tilt[j / 2]);
                let spindle = lean * V::X;
                match (part - 1) / 4 {
                    0 => {
                        let steer = Q::from_rotation_y(d.steering_angle(j, s.rack));
                        let spin = Q::from_rotation_x(-s.spin[j]);
                        let scale = d.radius(j) / d.r;
                        (
                            self.root.joint(centre, lean * steer * spin * side),
                            v(1., scale, scale),
                        )
                    }
                    1 => {
                        let base = self.root.p(centre - sign * spindle * d.pin);
                        let top = body.p(v(x - sign * d.pin, d.top, z));
                        let length = (top - base).length().max(0.012);
                        let q = Q::from_rotation_arc(V::Y, (top - base).normalize_or(V::Y));
                        (
                            Pose {
                                at: base,
                                q,
                                size: self.root.size,
                            },
                            v(1., length / self.root.size, 1.),
                        )
                    }
                    2 => (self.root.joint(centre, lean * side), V::ONE),
                    _ => {
                        let inner = if [2, 3, 5].contains(&self.toy) {
                            0.083
                        } else {
                            0.123
                        };
                        let start = body.p(v(sign * inner, d.radius(j), z));
                        let end = self.root.p(centre - sign * spindle * (d.pin - 0.017));
                        let dif = end - start;
                        let rest = self.root.q * side;
                        let q =
                            Q::from_rotation_arc(rest * V::X, dif.normalize_or(rest * V::X)) * rest;
                        (
                            Pose {
                                at: start,
                                q,
                                size: self.root.size,
                            },
                            v(dif.length() / self.root.size, 1., 1.),
                        )
                    }
                }
            }
        };
        pose.apply(item, stretch);
    }
    pub fn light(self, draw: &mut Draw3d, special: bool, power: f32) -> usize {
        let mut used = 0;
        let b = self.body();
        let s = self.springs;
        let d = self.spec();
        // Planes and bath toys carry a single navigation lamp at each end.
        // On the cars, keep the same beam positions and toe-out as the GLB rigs.
        let sides: &[f32] = if special { &[0.] } else { &[-1., 1.] };
        let share = power * if special { 1. } else { 0.5 };
        if s.lift > 0.14 {
            let single = !special && d.head[0] == 0.;
            let sides = if single { &[0.][..] } else { sides };
            let share = if single { power } else { share };
            let [x, h, z] = if special { [0., 0.39, -1.41] } else { d.head };
            let lamp = Light3d::cone(Color::hex(0xffd791), 16, Angle::degrees(34))
                .lumens(s.lift * 26_000. * share);
            for &side in sides {
                let origin = b.p(v(side * x, h, z - 0.112));
                let aim = Q::from_rotation_y(-0.038 * side) * Q::from_rotation_x(-0.231);
                draw.light(lamp, origin.to_array())
                    .toward((b.q * aim * -V::Z).to_array());
                used += 1;
            }
        }
        if s.brake > 0.1 {
            let [x, h, z] = if special { [0., 0.31, 1.37] } else { d.stop };
            let stop = Light3d::point(Color::hex(0xff1b06), 3).lumens(s.brake * 76_000. * share);
            for &side in sides {
                draw.light(stop, b.p(v(side * x, h, z + 0.087)).to_array());
                used += 1;
            }
        }
        used
    }
    pub fn panel(self, bench: &Bench, j: usize) -> Pose {
        let joint = self.spec().joints[j];
        // Compose in the moving frame. The first swing clears the roof edge
        // before Tangerine's second pin lifts the door above the belt line.
        let mut rotation = Q::IDENTITY;
        for turn in joint.turns {
            let angle = if joint.ratio != 0. {
                (bench.spindle * joint.ratio as f64).rem_euclid(std::f64::consts::TAU) as f32
            } else {
                let mut t =
                    ((bench.open_amount(j) - turn.start) / (turn.end - turn.start)).clamp(0., 1.);
                if joint.turns.len() > 1 {
                    t = t * t * (3. - 2. * t);
                }
                turn.travel * t
            };
            rotation *= Q::from_axis_angle(V::from_array(turn.axis).normalize(), angle);
        }
        self.body().joint(V::from_array(joint.pivot), rotation)
    }
    fn glass(
        self,
        draw: &mut Draw3d,
        scratch: &mut Vec<[f32; 8]>,
        room: usize,
        coverage: f32,
        bench: Option<&Bench>,
    ) {
        static DATA: &[u8] = include_bytes!("glass.bin");
        static VISITORS: &[u8] = include_bytes!("rivals.bin");
        static FOILS: &[u8] = include_bytes!("ports.bin");
        scratch.clear();
        // Submit one sorted sheet set per car, even with multiple moving panes.
        let mut append = |bytes: &[u8], (begin, end): (usize, usize), b: Pose| {
            for row in bytes[begin..end].chunks_exact(24) {
                let number =
                    |i: usize| f32::from_le_bytes(row[4 * i..4 * i + 4].try_into().unwrap());
                let local = v(number(0), number(1), number(2));
                let p = b.p(local);
                let n = b.q * v(number(3), number(4), number(5));
                let u = local.x * 0.541 + local.z * 0.467;
                let v = local.y * 0.618 + local.z * 0.178 - local.x * 0.085;
                scratch.push([p.x, p.y, p.z, n.x, n.y, n.z, u, v]);
            }
        };
        if let Some(state) = bench {
            append(DATA, self.spec().bench_glass, self.body());
            for (j, p) in self.spec().joints.iter().enumerate() {
                if p.glass.0 != p.glass.1 {
                    append(DATA, p.glass, self.panel(state, j));
                }
            }
        } else if room < 3 {
            append(
                if self.guest { VISITORS } else { DATA },
                self.spec().glass,
                self.body(),
            );
        } else {
            append(FOILS, PORTS[(room - 3) * 6 + self.toy], self.root);
        }
        if scratch.is_empty() {
            return;
        }
        let tint = if self.guest && self.toy == 7 {
            [0.423, 0.008, 0.575, 0.455 * coverage]
        } else if room == 0 {
            [0.128, 0.115, 0.092, 0.181 * coverage]
        } else {
            [0.061, 0.048, 0.042, 0.28 * coverage]
        };
        let ok = if room == 0 {
            // Map the clear shell in casting space. On the bench a window
            // keeps its UVs while its hinge swings the whole panel.
            draw.pane_glass_mapped(tint, 0.983 * coverage, 16, scratch)
        } else {
            let plain: Vec<_> = scratch
                .iter()
                .map(|v| [v[0], v[1], v[2], v[3], v[4], v[5]])
                .collect();
            draw.pane_glass(tint, 0.899 * coverage, &plain)
        };
        debug_assert!(ok);
    }
}
pub fn glass_in_view(
    draw: &mut Draw3d,
    cars: &[Car],
    eye: V,
    room: usize,
    coverage: [f32; crate::race::SLOTS],
    bench: Option<&Bench>,
) {
    let mut order: Vec<_> = cars
        .iter()
        .zip(coverage)
        .filter(|(c, opacity)| {
            *opacity > 0. && c.active && c.root.at.distance_squared(eye) < 95. * 95.
        })
        .collect();
    order.sort_by(|(a, _), (b, _)| {
        b.root
            .at
            .distance_squared(eye)
            .total_cmp(&a.root.at.distance_squared(eye))
    });
    let mut scratch = Vec::with_capacity(1080);
    for (car, opacity) in order {
        car.glass(draw, &mut scratch, room, opacity, bench);
    }
}

pub fn in_panes(item: &mut ShownModel, seat: usize, coverage: &[[f32; crate::race::SLOTS]; 2]) {
    for (i, amounts) in coverage.iter().enumerate() {
        let opacity = amounts[seat];
        if opacity < 1. {
            let ok = item.pane_coverage(i, opacity);
            debug_assert!(ok);
        }
    }
}

pub fn show_part(
    cars: &[Car],
    id: usize,
    item: &mut ShownModel,
    cockpit: [bool; 2],
    coverage: &[[f32; crate::race::SLOTS]; 2],
) {
    let guest = id >= 900;
    let (k, i, part) = if guest {
        ((id - 900) / GUEST_STRIDE, 0, (id - 900) % GUEST_STRIDE)
    } else {
        (id / 100, id % 100 / 24, id % 100 % 24)
    };
    if let Some((seat, car)) = cars
        .iter()
        .enumerate()
        .filter(|(_, c)| c.active && c.guest == guest && c.toy == k)
        .nth(i)
    {
        if part == 17 && cockpit.get(seat) == Some(&true) {
            item.hide();
        } else {
            in_panes(item, seat, coverage);
            car.place(part, item);
        }
    } else {
        item.hide();
    }
}
