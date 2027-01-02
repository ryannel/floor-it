//! A camera trailing the toy, in room coordinates. It only observes
//! motion. Branches, missed corners, a sideways landing and the ruler
//! all use the same bearing. The view never contributes to steering.
use super::{Driver, Phase, Race, STEP, driving::wrap_angle};
use crate::track::{Frame3, Track, band, smooth};
use glam::{Vec3 as V, vec3};

#[derive(Clone, Copy, Default, Debug)]
pub struct Boom {
    bearing: f32,
    angular_speed: f32,
    pan: f32,
    look: f32,
    roll: f32,
    drift: f32,
    heave: f32,
    jump: f32,
    ramp: f32,
    surge: f32,
    sway: f32,
    accel_pitch: f32,
}
#[derive(Clone, Copy, Debug)]
pub struct View {
    pub eye: V,
    pub target: V,
    pub field: f32,
    pub roll: f32,
    pub focus: f32,
}

fn forward(yaw: f32) -> V {
    let (s, c) = yaw.sin_cos();
    vec3(-s, 0., -c)
}
fn response(rate: f32) -> f32 {
    1. - (-STEP * rate).exp()
}

// Keep the shadow in the picture as the wheels lift off. Let the first
// two metres open up a gap, then track the higher arcs over the books.
fn follow_height(height: f32) -> f32 {
    height * 0.71 - 0.42 * smooth(height / 2.15)
}

impl Boom {
    pub fn advance(&mut self, w: &Track, before: &Driver, p: &Driver) {
        let now = p.frame(w);
        let old = before.frame(w);
        let nose = wrap_angle(now.yaw() + p.yaw);
        // Follow momentum at speed. At parking speeds and in reverse
        // keep the bonnet facing away from the player, even on a pivot.
        let slip = p.slip_angle();
        let rolling = smooth((p.speed - 3.) / 8.) * (1. - smooth((slip.abs() - 0.94) / 0.67));
        let chase = wrap_angle(nose + slip * rolling * 0.86);
        if !before.follow.ready {
            self.bearing = chase;
            self.heave = now.at.y + follow_height(p.height);
        }
        let error = wrap_angle(chase - self.bearing);
        let request = (error * 11.7).clamp(-2., 2.);
        let inv_lag = 1. / super::handling::dynamics().scale.camera_mass_lag.max(0.5);
        let change = (request - self.angular_speed) * response(23. * inv_lag);
        self.angular_speed += change.clamp(-14.6 * STEP, 14.6 * STEP);
        self.bearing = wrap_angle(self.bearing + self.angular_speed * STEP);
        self.pan += ((-self.angular_speed).clamp(-1.26, 1.26) - self.pan) * response(10.3 * inv_lag);
        self.drift += (slip.clamp(-0.54, 0.54) * rolling - self.drift) * response(11. * inv_lag);
        // Lead into a real turn, but cap the *combined* rate. Adding
        // a pan to a pivot without a shared limit whips the camera
        // across the room after someone nudges a rear quarter.
        let aim = (0.163 * self.pan + 0.061 * self.drift).atan();
        let delta = (aim - self.look).clamp(
            (self.angular_speed - 2.09) * STEP,
            (self.angular_speed + 2.09) * STEP,
        );
        self.look += delta;
        // The chassis and the wheels take the high frequencies. Let
        // the camera feel the road beneath it and let the car rise in
        // the frame in flight. Settle the lens over several ticks.
        let floor = now.at.y + follow_height(p.height);
        // Start on the incline, before the launch. Give the chassis room
        // to travel through the shot and ease the arm back in on touchdown.
        self.jump += (smooth(p.height / 1.68) - self.jump)
            * response(if p.grounded() && p.height < 0.1 { 5.2 } else { 10.2 });
        self.heave += (floor - self.heave) * response(if p.grounded() { 20. * inv_lag } else { 13. });
        self.heave = self.heave.clamp(floor - 0.44, floor + 0.35);
        let across = forward(self.bearing).cross(V::Y);
        self.sway =
            ((self.sway + (old.at - now.at).dot(across)) * (-15.8 * STEP).exp()).clamp(-0.48, 0.48);
        let side = p.tyres.side_force / 35.;
        self.roll += ((-0.013 * side - 0.013 * self.pan - 0.013 * self.drift).clamp(-0.033, 0.033)
            - self.roll)
            * response(7.7 * inv_lag);
        // Keep a book lip below the line of sight during descent.
        let reach = w
            .jumps
            .iter()
            .map(|j| {
                let x = (p.x - j.x).abs();
                let after = w.delta(j.lip, p.d);
                band(after, -6.8, 14., 8.7)
                    * (1. - smooth((x - j.half + 0.38) / 1.82))
                    * (j.h - p.height).max(0.)
            })
            .fold(0., f32::max);
        self.ramp += ((reach - self.ramp) * response(11.9)).clamp(-5.1 * STEP, 5.1 * STEP);
        // Keep a pulse short enough for a tap without a single-frame lens jump.
        let lever = if p.burn { 1.0 } else { 0.0 };
        self.surge += ((lever - self.surge) * response(if p.burn { 10.7 } else { 6.5 }))
            .clamp(-4.3 * STEP, 5.1 * STEP);
        // Subtle longitudinal G-force + upshift torque-bite framing cue.
        let shift_kick = if p.power.shaft.shift > 0. {
            -0.25 * p.power.shaft.shift
        } else {
            0.
        };
        let target_pitch = ((p.tyres.forward_force / crate::suspension::GRAVITY) + shift_kick)
            .clamp(-0.65, 0.55);
        self.accel_pitch += ((target_pitch - self.accel_pitch) * response(9.5 * inv_lag))
            .clamp(-2.8 * STEP, 2.8 * STEP);
    }
}
impl Driver {
    /// The suspension frame damps pitch to find the next patch of road.
    /// Show the actual takeoff and dive while all four tyres are free.
    /// Blend back to that frame before the wheel probes can bear weight.
    pub fn visible_chassis(&self, w: &Track, t: f32) -> (V, glam::Quat) {
        let (at, q) = self.chassis(w, t);
        if w.id != 0 || self.grounded() || self.springs.contacts != 0 {
            return (at, q);
        }
        let clear = self.height - w.ramp(w.wrap(self.d), self.x);
        let arc = smooth((clear - 0.24) / 0.98);
        let pitch = (self.angle * 0.70 + self.vy * 0.0065).clamp(-0.19, 0.16);
        (at, q * glam::Quat::from_rotation_x(arc * pitch))
    }

    pub fn camera_frame(&self, w: &Track) -> Frame3 {
        let base = self.frame(w);
        if w.id != 0 {
            return base;
        }
        let angle = if self.follow.ready {
            self.follow.rig.bearing
        } else {
            base.yaw() + self.yaw
        };
        Frame3::new(base.at, forward(angle))
    }
}
impl Race {
    pub fn from_the_rail(&self, i: usize, at: V, aspect: f32) -> View {
        let r = self;
        let p = self.players[i];
        let w = self.track();
        // Run alongside the remaining car. The person still steering keeps
        // their ordinary camera. Their friend gets to see the tyres work.
        let j = 1 - i;
        let q = r.players[j];
        let axis = q.camera_frame(w);
        let t = (r.elapsed - p.finish.unwrap_or_default() - 0.71).max(0.);
        let rise = r.chase_room(j);
        let ramp = q.follow.rig.ramp;
        let narrow = smooth((q.x.abs() - 3.2) / 4.2);
        let open = 1. - 0.55 * ramp;
        let swing = (0.66 * t + 0.12).cos();
        let pan = open * (swing * (1. - narrow) - q.x.signum() * narrow * 0.56);
        let side = 4.74 * pan;
        let back = 6.32 - 2.43 * pan.abs() + 0.59 * ramp;
        let lift = 1.84 + 1.81 * (1. - pan.abs()) + 1.46 * ramp + rise;
        let floor = at.y * 0.63 + q.follow.rig.heave * 0.37;
        let roof = r.kit[j].roof(r.course);
        let car = at.with_y(floor + roof * 0.47);
        let eye = car - axis.forward * back + axis.right * side + V::Y * lift;
        let aim = car + axis.forward * (0.90 - 0.44 * pan.abs());
        let field = (44. + 2.7 * (roof - 1.) + 12. * (1. - aspect / 1.1).max(0.)).clamp(42., 56.);
        View {
            eye,
            target: aim,
            field,
            roll: 0.,
            focus: eye.distance(car),
        }
    }
    pub fn bedroom_view(&self, seat: usize, aspect: f32, clearance: f32) -> View {
        let p = &self.players[seat];
        let w = self.track();
        let f = p.camera_frame(w);
        let cam = &p.follow;
        let rig = cam.rig;
        let speed = (cam.speed / 34.).clamp(0., 1.);
        let pull = (cam.thrust * 0.055).clamp(-0.83, 1.);
        let slip = rig.drift.abs();
        let push = rig.surge;
        let countdown = if self.stage == Phase::Grid {
            smooth((self.countdown - 0.54) / 2.65)
        } else {
            0.
        };
        let outside = if seat == 0 { -1. } else { 1. };
        let pan = rig.pan;
        let road = if cam.ready {
            rig.heave
        } else {
            f.at.y + follow_height(p.height)
        };
        let rear = forward(f.yaw() + outside * 0.414 * countdown - rig.look * 0.24);
        let side = rear.cross(V::Y);
        let at = f.at.with_y(road);
        let ramp = rig.ramp;
        let framed = self.kit[seat].roof(0);
        let allowance = (framed - 1.42).clamp(-0.42, 0.72);
        let big = allowance.max(0.);
        let arm = 5.56
            + 0.43 * speed
            + 0.27 * pull
            + 0.29 * push
            + 0.22 * slip
            + 0.16 * rig.accel_pitch
            + 0.86 * rig.jump
            + 1.12 * countdown
            + big * 0.45;
        let lift = 2.49 + 0.68 * speed - 0.14 * pull
            - 0.06 * rig.accel_pitch
            + 0.10 * slip
            + 0.20 * rig.jump
            + 1.85 * countdown
            + clearance
            + 0.53 * ramp
            + 0.32 * big;
        let sway = (rig.sway * 0.74 - pan * 0.12).clamp(-0.43, 0.43);
        let bounce = (p.land * 0.082 + p.rub.intensity * 0.031) * (self.clock * 56.1).cos();
        let eye = at - rear * arm + V::Y * (lift + bounce) + side * sway;
        let field = 53.0
            + 10.3 * speed
            + 2.35 * pull
            + 6.92 * push
            + 3.4 * countdown
            + (0.849 / aspect.max(0.35) - 1.).clamp(0., 0.74) * 18.;
        // Frame a point close to axle height. Choose its height in the
        // picture, then solve the pitch from the lens and distance. A
        // change of field of view mustn't put the tyres behind the gauge.
        let row = 0.656 - 0.004 * speed - 0.025 * clearance - 0.015 * ramp + 0.007 * countdown;
        let axle = 0.54 + allowance * 0.157;
        let down =
            (lift - axle).atan2(arm) - ((row * 2. - 1.) * (field.to_radians() * 0.5).tan()).atan();
        let across = (rig.look * 0.76).tan();
        let ahead = (rear + side * across).normalize();
        let target = eye + ahead * (arm + 3.) - V::Y * (down.tan() * (arm + 3.));
        View {
            eye,
            target,
            field,
            roll: rig.roll,
            focus: arm.hypot(lift - axle) + 0.4,
        }
    }
}
