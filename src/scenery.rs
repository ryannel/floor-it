//! Race the floor. Every hard contact here comes from the scenery or an
//! authored lip in kerbs.py. Tape, paint and route width have no collision.
use super::{Driver, Kit, STEP};
use crate::track::{Frame3, Track, smooth};
use glam::{Vec2 as V, Vec3};
use std::sync::OnceLock;
use thrum::ride::{Barriers, BumperHit};

const BOARD: u32 = 1;
const LIP: u32 = 2;
const CUT: u32 = 3;

fn map(w: &Track) -> &'static Barriers {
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
    margin: [f32; 3],
}
impl Body {
    fn new(p: &Driver, w: &Track, k: Kit) -> Self {
        let Frame3 {
            at, right, forward, ..
        } = w.route(p.d, p.x, p.shortcut);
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
            4..=8 => {
                let h = [0.354, 0.88, 1.52, 2.7, 4.4][(tag - 4) as usize];
                h >= self.y - 0.08 && h <= self.y + 1.50
            }
            _ => false,
        }
    }
}
#[derive(Clone, Copy, Default, Debug)]
pub struct Contact {
    pub push: f32,
    pub cooldown: f32,
    pub speed: f32,
    pub tag: u32,
    pub count: u32,
    pub jam: f32,
    pub back: f32,
    pub reversals: u32,
    pub rewinds: u32,
    pub retracing: bool,
    pub recent: f32,
    pub side: f32,
    pub tangent: f32,
    pub normal: f32,
    pub guide: f32,
    pub angle: f32,
    pub back_angle: f32,
    pub back_length: f32,
}

impl Driver {
    // When the bumper has already hit something, try the actual free space.
    // A pencil has two sides. Steering straight for the tape on its OUTSIDE
    // wedges the toy there. A short fan of bumper sweeps finds the open end.
    fn clear_heading(&self, w: &Track, k: Kit, reverse: bool) -> (f32, f32) {
        let body = Body::new(self, w, k);
        let field = map(w);
        let sign = if reverse { -1. } else { 1. };
        let aim = if self.x.abs() > 5.7 {
            -self.x.signum()
        } else if self.steer.abs() > 0.34 {
            self.steer.signum()
        } else {
            self.contact.push
        };
        let mut best = (0., 0.);
        let mut score = -1e9;
        let length = if reverse { 4.36 } else { 6.5 };
        for n in -7..=7 {
            let angle = n as f32 * if reverse { 0.142 } else { 0.135 };
            let (s, c) = angle.sin_cos();
            let delta = (body.forward * (sign * c) + body.right * s) * length;
            let mut room = length;
            for a in body.axis() {
                if let Some(hit) = field.sweep(
                    a.to_array(),
                    (a + delta).to_array(),
                    body.margin[0] * 0.984,
                    |tag| body.faces(tag),
                ) {
                    if V::from_array(hit.normal).dot(delta) > 0.001 {
                        room = room.min(length * hit.time);
                    }
                }
            }
            let weight = room * (1. + 0.32 * aim * s + 0.15 * c);
            if weight > score {
                best = (angle, room);
                score = weight;
            }
        }
        best
    }
    pub fn escape(&mut self, w: &Track, k: Kit, gas: f32, brake: f32) {
        let c = &mut self.contact;
        c.cooldown = (c.cooldown - STEP).max(0.);
        c.guide = (c.guide - STEP).max(0.);
        c.side = (c.side - STEP).max(0.);
        c.back = (c.back - STEP).max(0.);
        if self.rubbing {
            c.recent = 0.27;
        } else {
            c.recent = (c.recent - STEP).max(0.);
        }
        if gas <= 0.01 || brake >= 0.25 || self.finish.is_some() {
            c.jam = 0.;
            c.back = 0.;
            c.guide = 0.;
            return;
        }
        if c.recent > 0. && self.speed < 5.24 && c.back == 0. {
            c.jam += STEP;
        } else {
            c.jam = 0.;
        }
        if c.jam > 0.215
            && self.height <= 0.002
            && self.vy.abs() < 0.05
            && !self.climbing
            && !self.shortcut
        {
            let (angle, space) = self.clear_heading(w, k, false);
            let (rear, reverse) = self.clear_heading(w, k, true);
            let c = &mut self.contact;
            c.jam = 0.;
            if (space < 1.88 || c.guide > 0. && space < 3.) && reverse > 0.32 {
                c.reversals += 1;
                c.back = 0.56;
                c.back_angle = rear;
                c.back_length = (reverse - 0.18).clamp(0.3, 3.8);
                c.guide = 0.;
                c.side = 0.;
                c.cooldown = 0.;
            } else {
                c.angle = angle;
                c.guide = 0.71;
            }
        }
        let c = &mut self.contact;
        if c.back == 0. && c.back_length > 0. {
            c.back_length = 0.;
            let (angle, _) = self.clear_heading(w, k, false);
            self.contact.angle = angle;
            self.contact.guide = 0.83;
        }
        let c = &mut self.contact;
        if c.guide > 0. && self.speed < 7. && c.back == 0. {
            // A nose leaning on a rail can scrub off all forward speed.
            // When the rack alone has no authority, let the wind-up
            // recovery turn the toy out of its contact at walking speed.
            if c.recent > 0. && self.speed < 2.8 {
                let unwind = super::driving::wrap_angle(-c.angle - self.yaw);
                let rate = 1.9 * STEP * smooth((2.8 - self.speed) / 1.4);
                self.yaw += unwind.clamp(-rate, rate);
            }
            let delta = self.speed * c.angle.sin() - self.dx;
            self.dx += delta.clamp(-23. * STEP, 23. * STEP);
        }
    }
    pub fn glance(&self, rate: f32, heading: f32) -> f32 {
        let c = self.contact;
        if c.guide > 0. {
            let t = smooth(c.guide / 0.24);
            return rate * (1. - t) + ((c.angle - heading) * 4.37).clamp(-1.85, 1.85) * t;
        }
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
        let body = Body::new(self, w, k);
        let field = map(w);
        let mut space = want;
        for at in body.axis() {
            let to = at + body.right * dir * space;
            if let Some(hit) = field.sweep(at.to_array(), to.to_array(), body.margin[0], |tag| {
                body.faces(tag)
            }) {
                if V::from_array(hit.normal).dot(body.right) * dir > 0.019 {
                    space *= hit.time;
                }
            }
        }
        space
    }

    pub fn scenery(&mut self, w: &Track, k: Kit, before: &Self) {
        self.rubbing = false;
        // A wind-up toy stuck nose first against a block backs up under its
        // own power. Check the rear bumper, too. Never advance on a rescue.
        let backing = self.contact.back > 0. && self.finish.is_none();
        if backing {
            let c = self.contact;
            let turn = 1. - c.back / 0.56;
            let load = (turn * std::f32::consts::PI).sin();
            let dist = c.back_length * STEP * 0.5 * std::f32::consts::PI / 0.56 * load;
            self.d = before.d - dist * c.back_angle.cos();
            self.x = before.x + dist * c.back_angle.sin();
            self.speed = 0.;
            self.dx = 0.;
            self.tyres.yaw_rate = 0.;
            self.yaw += (c.back_angle * 0.44 * load - self.yaw) * 0.12;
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
                if let Some(hit) =
                    field.sweep(a.to_array(), b.to_array(), radius, |tag| body.faces(tag))
                {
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
            let scale = if self.shortcut {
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
            if !backing && cross.abs() > 0.73 {
                let c = &mut self.contact;
                c.tangent = (-along * cross.signum()).atan2(cross.abs()) - 0.035 * cross.signum();
                c.side = 0.29;
                c.normal = cross;
            }
            if along > 0.49 && self.speed < 9. {
                // A tiny steering moment from the bumper round-over. Pick
                // the open side of a fork from the approaching centre.
                let side = if hit.tag == LIP {
                    let s = w.wrap(self.d);
                    w.jumps
                        .iter()
                        .find(|j| (j.lip - j.ramp - s).abs() < 4.)
                        .map_or(-self.x.signum(), |j| (j.x - self.x).signum())
                } else if hit.tag == BOARD || hit.tag == CUT {
                    if self.x.abs() > 4.5 {
                        -self.x.signum()
                    } else {
                        self.x.signum()
                    }
                } else {
                    -self.x.signum()
                };
                if self.contact.cooldown < 0.18 {
                    self.contact.push = side;
                    self.contact.cooldown = 0.48;
                }
            }
        }
    }
    fn deflect(&mut self, k: Kit, hit: BumperHit, normal: [f32; 2]) -> f32 {
        let mut velocity = self.velocity();
        let rubber = k.setup().style == super::handling::Style::Dodgem;
        let restitution = if rubber { 0.39 } else { 0.115 };
        let incoming = velocity.deflect(normal, restitution, if rubber { 0.044 } else { 0.086 });
        self.rubbing = true;
        if incoming <= 0.001 {
            return 0.;
        }
        let [forward, across] = velocity.components();
        self.speed = across.hypot(forward.max(0.));
        self.dx = across;
        let c = &mut self.contact;
        if self.wall <= 0. && incoming > 3.1 {
            c.tag = hit.tag;
            c.speed = incoming;
            c.count += 1;
            self.wall = 0.327;
            self.grit = self.grit.max(0.16 + 0.09 * smooth(incoming / 16.));
            self.clean = 0.;
            self.tyres.yaw_rate += normal[1] * 0.58 * smooth(incoming / 9.);
        }
        incoming
    }
}

// A toy can get behind a row of blocks, then turn into a second row.
// If steering and a little reverse still cannot get it moving, wind it
// back along its own tyre tracks. No jump across a wall and no free distance.
#[derive(Clone, Copy, Debug, Default)]
struct Sample {
    d: f32,
    x: f32,
    yaw: f32,
    height: f32,
}
impl Sample {
    fn at(p: &Driver) -> Self {
        Self {
            d: p.d,
            x: p.x,
            yaw: p.yaw,
            height: p.height,
        }
    }
    fn gap(self, p: &Driver) -> f32 {
        (self.d - p.d).hypot(self.x - p.x)
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Trail {
    points: [Sample; 32],
    n: usize,
    front: f32,
    waiting: f32,
    blocked: f32,
    length: f32,
}
impl Trail {
    pub fn tick(
        &mut self,
        p: &mut Driver,
        w: &Track,
        k: Kit,
        key: super::Input,
        reset: bool,
    ) -> bool {
        if w.id > 2 || p.finish.is_some() || p.shortcut {
            return false;
        }
        if !p.contact.retracing {
            let at = Sample::at(p);
            let sideways = p.yaw.abs() > 1.14 || p.tyres.reversed;
            let stranded = sideways
                || p.speed < 2.4
                    && p.x.abs() > 4.5
                    && (p.yaw.abs() > 0.68 || p.x.abs() > 12.5 || p.springs.contacts == 0);
            let rescuing = stranded && key.gas > 0.18 && key.brake < 0.24;
            // The first sample is the last safe place on the floor. Never
            // discard it because a driver travelled a long way off course.
            let safe = p.x.abs() < 5.4
                && p.grounded()
                && p.yaw.abs() < 0.41
                && p.dx.abs() < 6.
                && !p.rubbing
                && p.contact.back <= 0.
                && !p.climbing
                && p.height < 0.12
                && !stranded;
            if self.n == 0 || (safe && !reset) {
                self.points[0] = at;
                self.n = 1;
                self.front = p.d;
                self.waiting = 0.;
                self.blocked = 0.;
                return false;
            }
            if p.d > self.front + 1.5 {
                self.front = p.d;
                self.waiting = 0.;
            }
            if p.rubbing || p.contact.back > 0. {
                self.blocked = 1.86;
            } else {
                self.blocked = (self.blocked - STEP).max(0.);
            }
            // Stopping intentionally on an open floor never activates this.
            if rescuing
                || key.gas > 0.18 && key.brake < 0.24 && p.x.abs() > 5.5 && self.blocked > 0.
            {
                self.waiting += STEP;
            } else {
                self.waiting = 0.;
            }
            let delay = if rescuing { 0.72 } else { 1.46 };
            // Running out of floor winds the toy back. There is no
            // invisible steering or impulse at the edge of a marked lane.
            let lost = p.x.abs() >= 16.8;
            let asked = reset
                && (p.x.abs() > 5.45
                    || stranded
                    || p.rubbing
                    || p.yaw.abs() > 0.54
                    || p.contact.recent > 0.);
            if !lost
                && (!p.grounded() || (!asked && (self.waiting < delay || self.n < 2 && !rescuing)))
            {
                let last = self.points[self.n - 1];
                if at.d > last.d + 1.08 || (at.d >= last.d && last.gap(p) > 1.24) {
                    if self.n == self.points.len() {
                        self.points[1..].rotate_left(1);
                        self.n -= 1;
                    }
                    self.points[self.n] = at;
                    self.n += 1;
                }
                return false;
            }
            while self.n > 1 && self.points[self.n - 1].d > p.d {
                self.n -= 1;
            }
            // A spin can take a car backwards past its last clean sample.
            // Never credit forward distance in that case.
            if self.points[0].d > p.d || self.points[0].x.abs() > 6. {
                let x = if w.inside(w.wrap(p.d)) {
                    p.x.signum() * 3.65
                } else {
                    p.x.clamp(-3.45, 3.45)
                };
                self.points[0] = Sample {
                    d: p.d,
                    x,
                    yaw: 0.,
                    height: 0.,
                };
                self.n = 1;
            }
            p.contact.retracing = true;
            let path: f32 = self.points[..self.n]
                .windows(2)
                .map(|pair| (pair[0].d - pair[1].d).hypot(pair[0].x - pair[1].x))
                .sum();
            self.length = (path + self.points[self.n - 1].gap(p)).clamp(3., 56.);
            p.message("Rewind!");
            p.burn = false;
            p.surge = 0.;
            p.boost_lock = true;
            p.drift = Default::default();
            p.stun = 0.;
            p.skid = 0.;
            p.wall = 0.;
            p.climbing = false;
            p.rubbing = false;
            p.vy = 0.;
        }
        let mut left = self.length * STEP * 1.12;
        p.speed = 0.;
        p.dx = 0.;
        while self.n > 0 && left > 0. {
            let s = self.points[self.n - 1];
            let delta_yaw = super::driving::wrap_angle(s.yaw - p.yaw);
            let gap = s.gap(p).max(delta_yaw.abs() * 1.36);
            let u = (left / gap.max(0.001)).min(1.);
            p.d += (s.d - p.d) * u;
            p.x += (s.x - p.x) * u;
            p.height += (s.height - p.height) * u;
            p.yaw = super::driving::wrap_angle(p.yaw + delta_yaw * u);
            if u >= 1. {
                self.n -= 1;
            }
            left -= gap.max(0.001);
        }
        p.route = if w.inside(w.wrap(p.d)) {
            if p.x < 0. { -1 } else { 1 }
        } else {
            0
        };
        if self.n == 0 {
            p.speed = 0.;
            p.air = 0.;
            p.yaw = 0.;
            p.height = 0.;
            p.tyres = Default::default();
            p.power = Default::default();
            p.steer = 0.;
            p.say = 0.;
            p.contact = Contact {
                count: p.contact.count,
                reversals: p.contact.reversals,
                rewinds: p.contact.rewinds + 1,
                ..Default::default()
            };
            p.repose(w, k);
        }
        true
    }
}
