//! Offline framing checks for both eyes of the two-seat driving performance.
//! Sample each tick so a good-looking still can't hide a whip at the exit.
use crate::race::*;
use glam::{Vec3 as V, vec3};
use std::f32::consts::TAU;
use std::fmt::Write;

#[derive(Default)]
pub struct Observer {
    previous: [f32; 3],
    lift: f32,
    moving: bool,
    lift_rate: f32,
}
pub const HEADER: &str = "seat,time,d,speed,yaw,pitch,field,pan,tilt,zoom,roll,left,top,right,bottom,near,far,slip,height,ground,boost,cut,hit,err,eye_x,eye_y,eye_z,fw_x,fw_y,fw_z,up_x,up_y,up_z\n";

impl Observer {
    pub fn record(&mut self, r: &Race, i: usize, aspect: f32, out: &mut String) {
        let w = r.track();
        let k = r.kit[i];
        let p = r.players[i];
        if p.finish.is_some() {
            return;
        }
        let frequency = 11.;
        self.lift_rate += ((r.chase_room(i) - self.lift) * frequency * frequency
            - 2. * frequency * self.lift_rate)
            * STEP;
        self.lift += self.lift_rate * STEP;
        let c = r.bedroom_view(i, aspect, self.lift);
        let f = (c.target - c.eye).normalize();
        let x = f.cross(V::Y).normalize();
        let y = x.cross(f);
        let right = x * c.roll.cos() + y * c.roll.sin();
        let up = right.cross(f);
        let tangent = (0.5 * c.field.to_radians()).tan();
        let project = |pt: V| {
            let d = pt - c.eye;
            let t = 0.5 / (d.dot(f).max(0.001) * tangent);
            [0.5 + d.dot(right) * t / aspect, 0.5 - d.dot(up) * t]
        };
        let face = [(-f.x).atan2(-f.z), f.y.asin(), c.field.to_radians()];
        let change: [f32; 3] = std::array::from_fn(|j| {
            let a = face[j] - self.previous[j];
            if self.moving {
                (a - TAU * (a / TAU).round()).to_degrees() / STEP
            } else {
                0.
            }
        });
        self.previous = face;
        self.moving = true;
        let (at, q) = p.visible_chassis(w, r.clock);
        let [b, l, h] = k.footprint();
        let mut edges = [1_f32, 1., 0., 0.];
        for x in [-b, b] {
            for y in [0., k.roof(0)] {
                for z in [-l, h] {
                    let [a, b] = project(at + q * vec3(x, y, z));
                    edges[0] = edges[0].min(a);
                    edges[1] = edges[1].min(b);
                    edges[2] = edges[2].max(a);
                    edges[3] = edges[3].max(b);
                }
            }
        }
        let route = |time: f32| {
            let d = p.d + (p.speed * time).max(5.);
            let s = w.wrap(d);
            let x = if w.inside(s) {
                if p.route != 0 {
                    p.route as f32 * 3.53
                } else {
                    p.x.signum() * 3.53
                }
            } else if p.shortcut {
                4.14
            } else {
                p.x.clamp(-2.2, 2.2)
            };
            project(w.route(d, x, p.shortcut).at)[0]
        };
        let e = (p.frame(w).yaw() - p.velocity().angle - face[0])
            .sin()
            .clamp(-1., 1.)
            .asin();
        writeln!(out,"{i},{:.4},{:.2},{:.2},{:.4},{:.3},{:.2},{:.2},{:.2},{:.2},{:.2},{:.4},{:.4},{:.4},{:.4},{:.3},{:.3},{:.2},{:.2},{},{},{},{},{:.1},{},{},{},{},{},{},{},{},{}",r.elapsed,p.d,p.speed,face[0],face[1],c.field,change[0],change[1],change[2],c.roll.to_degrees(),edges[0],edges[1],edges[2],edges[3],route(0.57),route(1.),p.slip_angle().to_degrees(),p.height,p.grounded() as usize,p.burn as usize,p.shortcut as usize,(p.rubbing || p.rub.intensity>0.15) as usize,e.to_degrees(),c.eye.x,c.eye.y,c.eye.z,f.x,f.y,f.z,up.x,up.y,up.z).unwrap();
    }
}
