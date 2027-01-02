//! Race the floor. Every hard contact here comes from the scenery or an
//! authored lip in kerbs.py. Tape, paint and route width have no collision.
use super::{Driver, Kit, STEP};
use crate::track::{Frame3, Track, smooth};
use glam::{Vec2 as V, Vec3};
use std::sync::OnceLock;
use thrum::ride::{Barriers, BumperHit};

#[path = "grind.rs"]
mod grind;
const BOARD: u32 = 1;
const LIP: u32 = 2;
const CUT: u32 = 3;

pub(super) fn map(w: &Track) -> &'static Barriers {
    static DATA: [OnceLock<Barriers>; 3] = [const { OnceLock::new() }; 3];
    let blob: &[u8] = [
        include_bytes!("bedroom.edges").as_slice(),
        include_bytes!("kitchen.edges").as_slice(),
        include_bytes!("lawn.edges").as_slice(),
    ][w.id];
    DATA[w.id].get_or_init(|| {
        Barriers::new(blob.chunks_exact(20).map(|p| {
            let scalar = |i: usize| f32::from_le_bytes(p[i..i + 4].try_into().unwrap());
            (
                [[scalar(4), scalar(8)], [scalar(12), scalar(16)]],
                u32::from_le_bytes(p[..4].try_into().unwrap()),
            )
        }))
    })
}
fn xz(v: Vec3) -> V {
    V::new(v.x, v.z)
}

#[derive(Clone, Copy)]
struct Body {
    at: V,
    forward: V,
    right: V,
    nose: V,
    y: f32,
    road: f32,
    cut: bool,
    on_plank: bool,
    margin: [f32; 3],
}
impl Body {
    fn new(p: &Driver, w: &Track, k: Kit) -> Self {
        let Frame3 {
            at, right, forward, ..
        } = p.frame(w);
        let right = xz(right);
        let forward = xz(forward).normalize_or_zero();
        let nose = forward * p.yaw.cos() - right * p.yaw.sin();
        Self {
            at: xz(at),
            forward,
            right,
            nose,
            y: at.y + p.height,
            road: p.height - w.ramp(w.wrap(p.d), p.x),
            cut: p.shortcut,
            on_plank: w.id == 0 && p.x < 0. && w.inside(w.wrap(p.d)) && !w.beside_plank(p.d, p.x),
            margin: k.footprint(),
        }
    }
    fn axis(self) -> [V; 3] {
        let [r, f, b] = self.margin;
        [
            self.at + self.nose * (f - r).max(0.),
            self.at,
            self.at - self.nose * (b - r).max(0.),
        ]
    }
    fn faces(self, tag: u32) -> bool {
        match tag {
            BOARD => self.road < 0.63 && !self.cut,
            LIP => self.road < 0.53 && !self.cut,
            CUT => self.cut,
            // A book under the ruler is a wall only for a car on the
            // floor. At the crest the book's horizontal cross section can
            // be higher than the descending end of the ruler.
            9..=13 if self.on_plank => false,
            4..=18 => {
                let h = [0.354, 0.88, 1.52, 2.7, 4.4][((tag - 4) % 5) as usize];
                h >= self.y - 0.08 && h <= self.y + 1.50
            }
            _ => false,
        }
    }
}
#[derive(Clone, Copy, Default, Debug)]
pub struct Contact {
    pub speed: f32,
    pub tag: u32,
    pub count: u32,
    pub grind: f32,
    pub flare: f32,
    pub wall_side: f32,
    pub strikes: u32,
    pub hold: f32,
    pub moved: bool,
    pub braking: bool,
    pub fall: f32,
    pub back: f32,
    pub reversals: u32,
    pub resets: u32,
    pub recent: f32,
    pub trouble: f32,
    pub away: f32,
    pub side: f32,
    pub tangent: f32,
    pub normal: f32,
}

impl Contact {
    // Five real cuts through the padded objects in tools/obstacles.py.
    pub fn padded(self) -> bool {
        (14..=18).contains(&self.tag)
    }
}

/// Point at a stretch of blue tape the car could actually reach.
/// The HUD is the only consumer. No steering, braking or lap credit.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Tape {
    Left,
    Right,
    Behind,
}

impl Driver {
    pub fn tape_hint(&self, w: &Track, kit: Kit) -> Option<Tape> {
        if w.id != 0
            || self.finish.is_some()
            || self.floor.is_none()
            || self.contact.away < 0.39
            || self.contact.back > 0.
            || !self.grounded()
            || self.shortcut
            || self.x.abs() < 9.2
        {
            return None;
        }
        let side = self.x.signum();
        // Let someone use the whole floor to drift. Once the tyres are
        // carrying us back to the tape, the driver has already found it.
        if self.dx * side < -0.24 * self.speed.max(1.) && !self.tyres.reversed {
            return None;
        }
        let body = Body::new(self, w, kit);
        let right = V::new(-body.nose.y, body.nose.x);
        let look = (self.speed * 0.58 + 4.55).clamp(7.5, 23.);
        // Prefer rejoining ahead, on this side of a fork. A normal
        // across the nearest curve can point through a book or the bed.
        for along in [look, look * 0.58, look * 0.21, 0., -5., -10.] {
            let at = xz(w.frame(self.d + along, side * 4.1).at);
            let dir = (at - body.at).normalize_or_zero();
            if dir == V::ZERO {
                return None;
            }
            let mask = |tag| tag == CUT || body.faces(tag);
            if map(w)
                .sweep(
                    body.at.to_array(),
                    at.to_array(),
                    body.margin[0] * 0.96,
                    mask,
                )
                .is_some()
            {
                continue;
            }
            let ahead = dir.dot(body.nose);
            let turn = dir.dot(right);
            return if ahead > 0.917 {
                None
            } else if ahead < -0.94 {
                Some(Tape::Behind)
            } else if turn < 0. {
                Some(Tape::Left)
            } else {
                Some(Tape::Right)
            };
        }
        None
    }
}

impl Driver {
    // Only the driver can select reverse. Braking on a bend cannot select
    // it and neither can holding both pedals on the starting line.
    pub fn pedals(&mut self, gas: f32, brake: f32) {
        let c = &mut self.contact;
        c.side = (c.side - STEP).max(0.);
        c.grind = (c.grind - STEP).max(0.);
        c.flare = (c.flare - STEP * 4.8).max(0.);
        c.recent = if self.rubbing {
            0.30
        } else {
            (c.recent - STEP).max(0.)
        };
        c.moved |= self.speed > 2. || self.rubbing;
        // A slide or a quick scuff should leave the next route cue alone.
        // Offer a way out after a sustained wrong heading or a stuck nose.
        let stuck = self.speed < 1.7
            && (c.recent > 0. || c.trouble > 0.)
            && (self.yaw.abs() > 0.54 || c.recent > 0. || self.x.abs() > 5.45);
        c.trouble = if (stuck || self.yaw.abs() > 1.86) && c.back == 0. {
            (c.trouble + STEP).min(3.)
        } else {
            0.
        };
        // A wheel over the edge or a brief landing in the rough needs
        // no instruction. Hold the cue until the driver needs directions.
        c.away = if self.floor.is_some() && self.x.abs() > 9.2 && c.back == 0. {
            (c.away + STEP).min(1.)
        } else {
            0.
        };
        let select = c.moved && !c.braking && self.speed < 0.55;
        c.braking = brake >= 0.26;
        if gas < 0.05
            && brake >= 0.42
            && (select || c.hold > 0.)
            && !self.burn
            && self.finish.is_none()
            && (self.speed < 0.55 || c.back > 0.)
        {
            c.hold += STEP;
            if c.hold >= 0.33 {
                c.reversals += u32::from(c.back == 0.);
                c.back = brake;
            }
        } else {
            c.hold = 0.;
            c.back = 0.;
        }
    }

    /// The bedroom floor extends past the tape. Only actual loss of the
    /// drivable surface can force a return. A normal launch never qualifies.
    pub fn recover(&mut self, w: &Track, k: Kit, asked: bool) -> bool {
        if w.id > 2 || self.finish.is_some() {
            return false;
        }
        let no_floor = self.grounded()
            && !self.climbing
            && self
                .ground
                .iter()
                .all(|f| f.material == super::road::Surface::Air);
        self.contact.fall = if no_floor {
            self.contact.fall + STEP
        } else {
            0.
        };
        if self.contact.fall < 0.46
            && !(asked
                && self.grounded()
                && (self.x.abs() > 5.45
                    || self.rubbing
                    || self.contact.recent > 0.
                    || self.yaw.abs() > 0.54
                    || self.tyres.reversed))
        {
            return false;
        }
        // Place on the adjacent racing surface. Never credit progress, change
        // sides at a split, replay an earlier input, or top up the tank.
        let s = w.wrap(self.d);
        self.floor = None;
        self.x = if self.shortcut {
            3.8
        } else if w.inside(s) {
            if self.x < 0. { -3.6 } else { 3.6 }
        } else {
            self.x.clamp(-2.8, 2.8)
        };
        if let Some(j) = w
            .jumps
            .iter()
            .find(|j| (j.lip - j.ramp..=j.lip).contains(&s))
        {
            self.x = j.x;
        }
        self.speed = 0.;
        self.dx = 0.;
        self.air = 0.;
        self.vy = 0.;
        self.yaw = 0.;
        self.angle = 0.;
        self.bank = 0.;
        self.steer = 0.;
        self.key_time = 0.;
        self.height = w.ramp(s, self.x);
        self.climbing = self.height > 0.;
        self.burn = false;
        self.surge = 0.;
        self.boost_lock = true;
        self.cool = 0.16;
        self.drift = Default::default();
        self.tyres = Default::default();
        self.rub = Default::default();
        self.stun = 0.;
        self.skid = 0.;
        self.wall = 0.;
        self.rubbing = false;
        self.power = Default::default();
        self.follow = Default::default();
        self.contact = Contact {
            count: self.contact.count,
            strikes: self.contact.strikes,
            reversals: self.contact.reversals,
            resets: self.contact.resets + 1,
            ..Default::default()
        };
        self.immunity = 0.68;
        self.approach_ramp(w);
        self.repose(w, k);
        self.message("Back on track");
        true
    }
    pub fn glance(&self, rate: f32, heading: f32) -> f32 {
        let c = self.contact;
        if c.side > 0. && (rate + heading * 3.) * c.normal > c.tangent * 3. * c.normal {
            let t = smooth(c.side / 0.145);
            return rate * (1. - t) + (c.tangent - heading) * 4.55 * t;
        }
        rate
    }
    /// Room for another vehicle to push this toy sideways. Query actual
    /// bumper travel only when a pair overlaps. A fence never moves the car
    /// as a side effect of asking this question.
    pub fn side_room(&self, w: &Track, k: Kit, dir: f32, want: f32) -> f32 {
        if w.id > 2 {
            return (w.edge() - self.x * dir).max(0.);
        }
        self.push_room(w, k, xz(self.frame(w).right) * dir, want)
    }

    pub(super) fn push_room(&self, w: &Track, k: Kit, axis: V, want: f32) -> f32 {
        let body = Body::new(self, w, k);
        let field = map(w);
        let mut space = want;
        for at in body.axis() {
            let to = at + axis * space;
            if let Some(hit) = field.sweep(at.to_array(), to.to_array(), body.margin[0], |tag| {
                body.faces(tag)
            }) {
                if V::from_array(hit.normal).dot(axis) > 0.019 {
                    space *= hit.time;
                }
            }
        }
        space
    }

    pub fn scenery(&mut self, w: &Track, k: Kit, before: &Self) {
        self.rubbing = false;
        if w.id == 0 {
            self.rails(w, k, before);
        }
        let field = map(w);
        let old = Body::new(before, w, k);
        let mut start = old.axis();
        for _ in 0..4 {
            let body = Body::new(self, w, k);
            let mut deepest = 0.;
            let mut best = None;
            let end = body.axis();
            for (a, b) in start.into_iter().zip(end) {
                let radius = body.margin[0];
                if let Some(hit) = field.sweep(a.to_array(), b.to_array(), radius, |tag| {
                    (w.id != 0 || tag > CUT) && body.faces(tag)
                }) {
                    let n = V::from_array(hit.normal);
                    let amount = hit.depth + (1. - hit.time) * (b - a).dot(n);
                    if amount > deepest {
                        best = Some((hit, (b - body.at).dot(body.nose)));
                        deepest = amount;
                    }
                }
            }
            let Some((hit, arm)) = best else {
                break;
            };
            start = end;
            let into = V::from_array(hit.normal);
            let cross = body.right.dot(into);
            let along = body.forward.dot(into);
            let scale = if self.shortcut || self.floor.is_some() {
                1.
            } else {
                (1. - w.bend(self.d) * self.x).clamp(0.55, 1.52)
            };
            // A corner can catch a nose, so the reaction has a longitudinal
            // component too. A single tap cannot run a checkpoint backwards.
            self.x -= cross * (deepest + 0.002);
            self.d = (self.d - along * (deepest + 0.002) / scale)
                .clamp(before.d.min(self.d), self.d.max(before.d));
            // A bumper pressing against a rail has a lever about the axle
            // centre. Resolving translation alone lets the front tyres keep
            // winding the nose into the rail until the car stalls on a hill.
            // Transfer part of the lost normal velocity to yaw at low speed.
            let closing = self.deflect(k, hit, [along, cross]);
            if closing > 0. && self.speed < 8. && arm != 0. {
                let [r, f, b] = body.margin;
                let moment = ((f + b).powi(2) + 4. * r * r) / 12.;
                let lever = arm * (cross * self.yaw.cos() + along * self.yaw.sin());
                let impulse = closing * lever / (moment + lever * lever);
                let transfer = smooth((8. - self.speed) / 5.);
                self.tyres.yaw_rate += impulse.clamp(-0.45, 0.45) * transfer;
            }
            if cross.abs() > 0.73 && !self.tyres.reversed && self.yaw.abs() < 1.15 {
                let c = &mut self.contact;
                c.tangent = (-along * cross.signum()).atan2(cross.abs()) - 0.035 * cross.signum();
                c.side = 0.115;
                c.normal = cross;
            }
        }
    }
    fn deflect(&mut self, k: Kit, hit: BumperHit, normal: [f32; 2]) -> f32 {
        let mut velocity = self.velocity();
        let rubber = k.setup().style == super::handling::Style::Dodgem;
        let [a, b] = velocity.components();
        let [u, v] = normal;
        let tangent = b * u - a * v;
        let speed = self.speed;
        let along_surface = (tangent.abs() / speed.max(0.01)).min(1.);
        let padded = (14..=18).contains(&hit.tag);
        // The soft edge crumples around the leading corner. With no
        // motion along the seam there is no preferred direction to turn.
        let square = if padded {
            1. - smooth((along_surface - 0.02) / 0.127)
        } else {
            1. - smooth((along_surface - 0.032) / 0.31)
        };
        let restitution = (if padded {
            0.
        } else if rubber {
            0.17
        } else {
            0.028
        }) * square;
        let incoming = velocity.deflect(normal, restitution, if rubber { 0.018 } else { 0.042 });
        self.rubbing = true;
        if incoming <= 0.001 {
            return 0.;
        }
        let incidence = (incoming / speed.max(0.01)).min(1.);
        // Deflect the leading shoulder of the body around the object. Only
        // some normal energy can be redirected. A square hit still costs a
        // stop. A rub along the side may never add energy or flip direction.
        let glance = (1. - square) * smooth((speed - 1.) / 5.);
        let loss = if padded {
            0.298
        } else if rubber {
            0.242
        } else {
            0.44
        };
        let retain = speed * (1. - loss * incidence * incidence);
        let mut out = velocity.components();
        let redirect = (retain - velocity.speed).max(0.) * glance;
        out[0] -= v * tangent.signum() * redirect;
        out[1] += u * tangent.signum() * redirect;
        self.speed = out[0].hypot(out[1]).min(speed);
        self.dx = out[1].clamp(-self.speed, self.speed);
        self.tyres.reversed = out[0] < 0.;
        let across = v * self.yaw.cos() + u * self.yaw.sin();
        if glance > 0.1 && self.speed > 3. {
            let aim = out[1].atan2(out[0]);
            let correction = super::driving::wrap_angle(-aim - self.yaw);
            if self.contact.back <= 0. && correction.abs() < 1.74 {
                let transfer = (0.25 + 0.46 * incidence) * glance;
                let align = (correction * transfer).clamp(-0.042, 0.042);
                self.yaw = super::driving::wrap_angle(self.yaw + align);
                self.tyres.yaw_rate += ((correction - align) * 5.7 - self.tyres.yaw_rate)
                    .clamp(-2.87, 2.87)
                    * transfer;
            }
            if !padded {
                self.grinding(hit.tag, across, incoming);
            }
        }
        let c = &mut self.contact;
        if padded {
            c.tag = hit.tag;
            c.flare = 0.;
            c.grind = 0.;
            c.wall_side = across.signum();
            self.clean = 0.;
        }
        if self.wall <= 0. && incoming > 3.1 && (glance < 0.52 || incidence > 0.82) {
            c.tag = hit.tag;
            c.speed = incoming;
            c.count += 1;
            self.wall = 0.327;
            self.grit = self.grit.max(0.16 + 0.09 * smooth(incoming / 16.));
            self.clean = 0.;
            self.tyres.yaw_rate += across * 0.34 * smooth(incoming / 9.);
        }
        incoming
    }
}
