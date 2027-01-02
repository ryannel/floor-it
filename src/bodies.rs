//! Both drivers keep their pedals. The bodywork exchanges a real impulse
//! in the room, including around the centre of mass of each car. The tyre
//! solver takes over at the next substep. No steering lock or speed award.
use super::{Driver, Impact, Kit, MAX_SPEED, Race, SLOTS, STEP, handling::Style, motor::METRE};
use crate::{suspension::Road, track::Track};
use glam::{Vec2 as V, Vec3};
use thrum::ride::{Footprint, PlanarMotion};

#[path = "pencils.rs"]
pub mod pencils;

#[derive(Clone, Copy, Debug, Default)]
pub struct Rub {
    pub count: u32,
    pub roofs: u32,
    pub intensity: f32,
    pub sliding: f32,
    pub side: f32,
    cool: f32,
    load: V,
}
impl Rub {
    fn tick(&mut self) {
        self.cool = (self.cool - STEP).max(0.);
        self.intensity *= 0.946;
        self.sliding = (self.sliding - STEP * 5.36).max(0.);
        self.load *= 0.868;
    }
}

fn xz(v: Vec3) -> V {
    V::new(v.x, v.z)
}

#[derive(Clone, Copy)]
struct Form {
    at: V,
    top: f32,
    foot: f32,
    along: V,
    side: V,
    nose: V,
    shape: Footprint,
    motion: PlanarMotion,
    rubber: bool,
    touched: bool,
}

impl Form {
    fn of(p: &Driver, k: Kit, w: &Track) -> Self {
        let frame = p.frame(w);
        let at = xz(frame.at) * METRE;
        let along = xz(frame.forward).normalize_or_zero();
        let side = xz(frame.right);
        let nose = along * p.yaw.cos() - side * p.yaw.sin();
        let [u, v] = p.velocity().components();
        let velocity = (along * u + side * v) * METRE;
        let [width, front, back] = k.footprint().map(|d| d * METRE);
        let rubber = k.setup().style == Style::Dodgem;
        let radius = if rubber { width * 0.94 } else { width * 0.647 };
        let shape = Footprint::new(at.to_array(), nose.to_array(), [front, back, width], radius);
        let mut body = k.motor().body;
        // A grounded tyre patch resists a sudden spin. The stiffer contact
        // lever is removed when the last wheel leaves the floor.
        body.yaw_inertia *= 1. + p.springs.contacts.count_ones() as f32 * 0.39;
        let motion = PlanarMotion {
            body,
            at: at.to_array(),
            velocity: velocity.to_array(),
            spin: -p.tyres.yaw_rate,
        };
        let foot = frame.at.y + p.rise(w);
        let roof = k.roof(w.id);
        Self {
            at,
            along,
            side,
            nose,
            shape,
            motion,
            rubber,
            touched: false,
            foot,
            top: foot + roof,
        }
    }
    fn velocity(self) -> V {
        V::from_array(self.motion.velocity) / METRE
    }
    // Split displacement from velocity. A bumper carried by a queue must
    // be able to move the car ahead even when both are pointing straight.
    // Keep all sensor crossings (including the finish) in the driving step.
    fn shift(&mut self, p: &mut Driver, k: Kit, w: &Track, offset: V) {
        if offset.length_squared() < 1e-10 {
            return;
        }
        let old = *p;
        p.x += offset.dot(self.side);
        let forward = offset.dot(self.along);
        if forward.abs() > 0.00001 || old.floor.is_some() {
            p.travel(w, &old, forward);
            let before = w.wrap(old.d);
            let after = w.wrap(p.d);
            let (start, end) = w.cut_limits();
            let crossed = |gate| (before < gate) != (after < gate);
            if (after - before).abs() > w.length * 0.5
                || w.inside(before) != w.inside(after)
                || crossed(start)
                || crossed(end)
                || w.jumps.iter().any(|jump| crossed(jump.lip))
            {
                *p = old;
                p.x += offset.dot(self.side);
            }
        }
        let geometry = Self::of(p, k, w);
        self.motion.at = geometry.motion.at;
        *self = Self {
            motion: self.motion,
            touched: true,
            ..geometry
        };
    }
    fn write(self, p: &mut Driver, road: &mut Road) {
        if self.touched {
            let after = self.velocity();
            p.speed = after.length().min(MAX_SPEED);
            p.dx = after.dot(self.side).clamp(-p.speed, p.speed);
            p.tyres.reversed = after.dot(self.along) < 0.;
            p.tyres.yaw_rate = (-self.motion.spin).clamp(-3.17, 3.17);
        }
        // Share the impulse across a few frames of suspension travel.
        // Applying it as a new engine force would spend it twice.
        let load = p.rub.load;
        if let Some(long) = &mut road.longitudinal {
            *long += load.x
        }
        road.lateral_accel += load.y;
    }
    fn record(self, p: &mut Driver, delta: V, normal: V, closing: f32, slide: f32, hit: bool) {
        // A stopped neighbour can brace the nose just like a rail.
        // Leave the choice to pivot or reverse with the driver.
        if normal.dot(self.nose) < -0.45 && p.speed < 4. {
            p.contact.recent = p.contact.recent.max(0.30);
            p.contact.moved = true;
        }
        let f = &mut p.rub;
        let right = self.nose.perp();
        let local = V::new(delta.dot(self.nose), delta.dot(right));
        f.load = (f.load + local * 9.7).clamp_length_max(53.);
        f.side = (-normal.dot(right)).signum();
        if normal.dot(right).abs() > 0.44 {
            f.sliding = f.sliding.max(((slide.abs() - 0.72) / 7.).clamp(0., 1.));
        }
        if closing > 1.17 && f.cool <= 0. {
            f.count += 1;
            f.cool = 0.204;
            f.intensity = (closing / 12.).clamp(0.06, 1.);
            p.clean = 0.;
            if hit && p.immunity <= 0. && closing > 3.32 {
                p.hits += 1;
                p.struck = Impact::Body;
            }
        }
    }
}

// A falling tyre must meet a roof before it can hit a door. The highest
// point is measured with the spoiler, roof cargo or roll bar fitted. A
// glancing landing compresses the lower car and sends the upper one down
// the nearer slope of the roof. It can keep flying past on its own inertia.
fn across_roof(
    high: &mut Form,
    low: &mut Form,
    p: &mut Driver,
    q: &mut Driver,
    out: V,
    depth: f32,
) -> bool {
    let fall = q.vy - p.vy;
    if p.grounded() || p.climbing || high.foot <= low.foot + 0.50 || fall < -0.02 {
        return false;
    }
    let raise = low.top - high.foot;
    if raise < 0. || raise > fall * STEP + 0.075 + 0.24 * (depth - 0.18).clamp(0., 1.) {
        return false;
    }
    p.height += raise;
    high.foot += raise;
    high.top += raise;
    let down = high.motion.body.mass / (high.motion.body.mass + low.motion.body.mass);
    let touch = fall > 2.65;
    if touch {
        p.rub.roofs += 1;
        if q.grounded() {
            q.springs.land((fall * down * 0.33).min(3.55))
        } else {
            q.vy -= fall * down * 0.62;
        }
    }
    p.vy = q.vy;
    let drift = high.velocity() - low.velocity();
    let side = high.nose.perp();
    let mut slope = out;
    // Keep an overtaking car passing over a slower one. If it comes
    // down square and level, the crown rolls it off to the closer side.
    if drift.length_squared() > 10. {
        slope = drift.normalize();
    } else if out.dot(side).abs() < 0.45 && depth > 0.32 {
        slope = side * (high.at - low.at).dot(side).signum();
    }
    // A faster car already has the momentum to ride off the other
    // side. Redirect a portion of downward momentum only when needed.
    let roll = crate::suspension::GRAVITY * STEP * 0.52;
    let slide = roll + if touch { (fall * 0.28).min(4.5) } else { 0. };
    let exchange = slope * slide.min((5.65 - drift.length()).max(0.));
    let a = exchange * (1. - down);
    let b = -exchange * down;
    for (form, change) in [(&mut *high, a), (&mut *low, b)] {
        let speed = form.velocity();
        form.motion.velocity = ((speed + change) * METRE).to_array();
        form.touched = true;
    }
    high.record(p, a, out, fall, drift.length(), false);
    low.record(q, b, -out, fall, drift.length(), true);
    true
}

#[cfg(test)]
pub fn penetration(w: &Track, a: (&Driver, Kit), b: (&Driver, Kit)) -> f32 {
    let one = Form::of(a.0, a.1, w);
    let two = Form::of(b.0, b.1, w);
    one.shape
        .contact(two.shape)
        .map_or(0., |hit| hit.depth / METRE)
}

impl Race {
    pub(super) fn bodywork(&mut self, w: &Track, roads: &mut [Road; SLOTS]) {
        let n = self.active();
        for p in &mut self.players[..n] {
            p.rub.tick()
        }
        let mut forms: [Option<Form>; SLOTS] = std::array::from_fn(|i| {
            (i < n && self.players[i].finish.is_none())
                .then(|| Form::of(&self.players[i], self.kit[i], w))
        });
        self.pencils.interact(w, &mut forms[..n], &mut self.players);
        // A row of three in a squeeze needs the reaction from both sides.
        // Refresh poses after each push. Only the first pass has restitution.
        for pass in 0..if n > 2 { 4 } else { 1 } {
            let mut active = false;
            for a in 0..n {
                for b in a + 1..n {
                    let (i, j) = if pass % 2 == 0 {
                        (a, b)
                    } else {
                        (n - 1 - b, n - 1 - a)
                    };
                    let (l, r) = forms.split_at_mut(j);
                    let (Some(one), Some(two)) = (&mut l[i], &mut r[0]) else {
                        continue;
                    };
                    if one.at.distance_squared(two.at) > (4.51 * METRE).powi(2)
                        || one.top <= two.foot
                        || two.top <= one.foot
                    {
                        continue;
                    }
                    let (l, r) = self.players.split_at_mut(j);
                    let (p, q) = (&mut l[i], &mut r[0]);
                    // Where the physical rails are between cars they absorb
                    // the blow. Cars on adjacent laps still occupy the room.
                    if p.route * q.route < 0
                        || p.shortcut != q.shortcut
                            && w.wrap(p.d) > w.cut_limits().0
                            && w.wrap(q.d) > w.cut_limits().0
                            && w.wrap(p.d) < w.cut_limits().1
                            && w.wrap(q.d) < w.cut_limits().1
                    {
                        continue;
                    }
                    let Some(hit) = one.shape.contact(two.shape) else {
                        continue;
                    };
                    let normal = V::from_array(hit.normal);
                    if pass == 0
                        && (across_roof(one, two, p, q, normal, hit.depth / METRE)
                            || across_roof(two, one, q, p, -normal, hit.depth / METRE))
                    {
                        continue;
                    }
                    let a0 = one.velocity();
                    let b0 = two.velocity();
                    let soft = one.rubber || two.rubber;
                    let bounce = if pass != 0 {
                        0.
                    } else if soft {
                        0.51
                    } else {
                        0.132
                    };
                    let closing = hit.resolve(
                        &mut one.motion,
                        &mut two.motion,
                        bounce,
                        if soft { 0.16 } else { 0.092 },
                    ) / METRE;
                    if closing > 0. {
                        one.touched = true;
                        two.touched = true;
                    }
                    if closing > 0.007 {
                        active = true;
                    }
                    let slide = (b0 - a0).dot(normal.perp());
                    if pass == 0 && soft && closing > 0. {
                        if one.rubber {
                            p.skirt.compress(self.elapsed, closing)
                        }
                        if two.rubber {
                            q.skirt.compress(self.elapsed, closing)
                        }
                        // The slower rebound of the rubber apron also
                        // dissipates some power through the rolling tyres.
                        let roll = 1. - 0.037 * (closing / 9.).min(1.);
                        for body in [&mut one.motion, &mut two.motion] {
                            body.velocity = body.velocity.map(|s| s * roll);
                        }
                    }
                    // Along a rail follow its face. Else use the shortest
                    // direction out of contact, including nose-to-tail. Let a
                    // car against the skirting pass its share to its neighbour.
                    let cross = normal.dot(one.side);
                    let other = normal.dot(two.side);
                    let parallel = cross.abs().min(other.abs()) > 0.91;
                    if hit.depth > 0.00018 * METRE {
                        let amount = hit.depth / METRE + 0.00016;
                        let depth = amount.min(if parallel && pass == 0 { 0.54 } else { 0.057 });
                        let ua = if parallel { one.side / cross } else { normal };
                        let ub = if parallel { -two.side / other } else { -normal };
                        let room_a = p.push_room(w, self.kit[i], ua, depth);
                        let room_b = q.push_room(w, self.kit[j], ub, depth);
                        let fraction =
                            two.motion.body.mass / (one.motion.body.mass + two.motion.body.mass);
                        let da = (depth * fraction).max(depth - room_b).min(room_a);
                        let db = (depth - da).max(0.).min(room_b);
                        one.shift(p, self.kit[i], w, ua * da);
                        two.shift(q, self.kit[j], w, ub * db);
                        active |= da + db > 0.001;
                        // When a gap closes on three abreast, a trapped fender
                        // can release along the line of the squeeze instead.
                        // Keep the wheels' rolling speed. This only repairs a
                        // residual overlap and cannot propel either car.
                        let pinch = (amount - da - db).clamp(0., 0.045);
                        if pass > 0 && parallel && pinch > 0.002 {
                            let along = (one.along + two.along).normalize_or_zero();
                            let distance = (one.at - two.at).dot(along) / METRE;
                            if distance.abs() > 0.29 {
                                let away = along * distance.signum();
                                let free_a = p.push_room(w, self.kit[i], away, pinch);
                                let free_b = q.push_room(w, self.kit[j], -away, pinch);
                                let a = (pinch * fraction).max(pinch - free_b).min(free_a);
                                let b = (pinch - a).clamp(0., free_b);
                                one.shift(p, self.kit[i], w, away * a);
                                two.shift(q, self.kit[j], w, -away * b);
                                active |= a + b > 0.001;
                            }
                        }
                    }
                    if pass != 0 {
                        continue;
                    }
                    let p_struck = a0.dot(normal) + b0.dot(normal) > 0.;
                    one.record(p, one.velocity() - a0, normal, closing, slide, p_struck);
                    two.record(q, two.velocity() - b0, -normal, closing, slide, !p_struck);
                }
            }
            if !active {
                break;
            }
        }
        for (i, form) in forms[..n].iter().enumerate() {
            if let Some(form) = form {
                form.write(&mut self.players[i], &mut roads[i]);
            }
        }
    }
}
