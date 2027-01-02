//! One set of free-running drums and an independent lift under each tyre.
//! The road heights and controls are inputs into the same suspension solver as the race.
use super::{
    Input, STEP,
    suspension::{Joint, Road, Springs, TOYS, Turn},
};

// Size the switches for the actual tray. The browser garage also loads
// the four-door visitors, whose bonnet and boot make six independent lids.
const PANEL_SLOTS: usize = {
    let mut largest = 0;
    let mut k = 0;
    while k < TOYS.len() {
        let parts = TOYS[k].joints;
        let mut n = 0;
        while n < parts.len() && parts[n].ratio == 0. {
            n += 1;
        }
        if n > largest {
            largest = n;
        }
        k += 1;
    }
    largest
};

#[derive(Clone, Copy, Debug, Default)]
pub struct Bench {
    pub owner: usize,
    pub yaw: f32,
    pub inside: bool,
    pub firm: bool,
    pub glance: [f32; 2],
    pub pitch: f32,
    pub lights: bool,
    pub evening: bool,
    pub dim: f32,
    pub speed: f32,
    pub spin: f32,
    pub springs: Springs,
    pub platforms: [f32; 4],
    pub lifted: usize,
    pub angle: f32,
    pub bump: f32,
    pub manual: bool,
    pub running: bool,
    pub held: f32,
    pub selected: usize,
    pub latches: [bool; PANEL_SLOTS],
    // Normalised stroke before easing. Reversing never jumps to an endpoint.
    pub stroke: [f32; PANEL_SLOTS],
    pub spindle: f64,
}
impl Bench {
    pub fn open(owner: usize) -> Self {
        Self {
            owner,
            yaw: 0.87,
            pitch: 0.34,
            lifted: 3,
            ..Self::default()
        }
    }
    pub fn change_car(&mut self) {
        self.platforms = [0.; 4];
        self.springs = Springs::default();
        self.bump = 0.;
        self.held = 0.;
        self.spindle = 0.;
        self.selected = 0;
        self.latches.fill(false);
        self.stroke.fill(0.);
    }
    pub fn panel_count(toy: usize) -> usize {
        TOYS[toy]
            .joints
            .iter()
            .take_while(|j| j.ratio == 0.)
            .count()
    }
    pub fn open_amount(&self, i: usize) -> f32 {
        let t = self.stroke[i];
        t * t * (3. - 2. * t)
    }
    pub fn turn_angle(&self, j: usize, joint: &Joint, turn: &Turn) -> f32 {
        if joint.ratio != 0. {
            return (self.spindle * joint.ratio as f64).rem_euclid(std::f64::consts::TAU) as f32;
        }
        let mut t = ((self.open_amount(j) - turn.start) / (turn.end - turn.start)).clamp(0., 1.);
        if joint.turns.len() > 1 {
            t = t * t * (3. - 2. * t);
        }
        turn.travel * t
    }
    pub fn opening(&self) -> f32 {
        self.stroke.iter().copied().fold(0., f32::max)
    }
    pub fn all(&self, toy: usize) -> bool {
        self.latches[..Self::panel_count(toy)].iter().all(|&x| x)
    }
    fn panels(&mut self, toy: usize, edge: Input) {
        let n = Self::panel_count(toy);
        self.selected = (self.selected as i32 + edge.panel[0] as i32).rem_euclid(n as i32) as usize;
        if edge.inspect {
            let goal = !self.all(toy);
            self.latches[..n].fill(goal);
        } else if edge.panel[1] != 0 {
            self.latches[self.selected] = edge.panel[1] > 0;
        }
        for j in 0..n {
            let dt = if TOYS[toy].joints[j].turns.len() > 1 {
                0.85
            } else {
                0.63
            };
            let speed = if self.latches[j] { 1. } else { -1.25 };
            self.stroke[j] = (self.stroke[j] + STEP * speed / dt).clamp(0., 1.);
        }
    }
    pub fn tick(&mut self, toy: usize, a: Input, edge: Input) {
        let spec = TOYS[toy];
        self.panels(toy, edge);
        if edge.view {
            self.inside = !self.inside;
            self.glance = [0.; 2];
        }
        if edge.lights || edge.north {
            self.lights = !self.lights;
        }
        if edge.rear {
            self.evening = !self.evening;
        }
        let target = if self.evening { 1. } else { 0. };
        self.dim += (target - self.dim).clamp(-STEP * 1.89, STEP * 1.89);
        if edge.setup {
            self.lifted = (self.lifted + 1) % 4;
            self.bump = 1.;
            self.held = 0.;
        }
        if !self.inside && (a.x.abs() > 0.114 || a.y.abs() > 0.114) {
            self.manual = true;
        }
        let stick = |v: f32| if v.abs() < 0.113 { 0. } else { v };
        if self.inside {
            self.glance[0] += (stick(a.x) * 1.49 - self.glance[0]) * 0.11;
            self.glance[1] += (stick(a.y) * 0.58 - self.glance[1]) * 0.11;
        } else {
            self.yaw += STEP
                * if self.manual {
                    stick(a.x) * 2.591
                } else {
                    0.214
                };
            self.pitch = (self.pitch + STEP * stick(a.y) * 1.288).clamp(0.021, 1.39);
        }
        self.angle += STEP * if a.a { 3.183 } else { 1.43 };
        if a.setup {
            self.held += STEP;
        } else {
            self.held = 0.;
        }
        if self.held < 0.177 || self.bump > 0.677 || !a.setup {
            self.bump = (self.bump - STEP / 1.22).max(0.);
        }
        let lift = ((1. - self.bump) * std::f32::consts::PI).sin().powi(2);
        let rise = if toy == 3 { 0.353 } else { 0.194 };
        for (i, h) in self.platforms.iter_mut().enumerate() {
            let target = if self.lifted == i { rise * lift } else { 0. };
            *h += (target - *h) * 0.324;
        }
        self.running = a.a;
        let before = self.speed;
        self.speed = (self.speed + STEP * if a.a { 5.7 } else { -8.45 }).clamp(0., 3.296);
        self.spindle += (self.speed * STEP / spec.r) as f64;
        self.spin = (self.spin + self.speed * STEP / 0.141).rem_euclid(std::f32::consts::TAU);
        let rack = (self.angle.sin() * 0.671 - 0.15 * (self.angle * 1.841).cos())
            * (0.62 + 0.38 * self.speed / 3.296);
        self.springs.advance(
            spec,
            Road {
                rack,
                heights: self.platforms,
                firm: self.firm,
                speed: self.speed,
                lights: self.lights,
                braking: if before > self.speed { 0.95 } else { 0. },
                lateral_accel: -rack * 5.2,
                tuning: crate::race::handling::dynamics().rig_scale(),
                ..Road::default()
            },
            STEP,
        );
    }
}
