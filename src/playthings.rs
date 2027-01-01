//! Shared floor objects. Both split-screen cameras, the CPU drivers, the
//! warning stickers and the contact test sample the same piece of scenery.
//! Local X is across the route. D is distance along it. Nothing here changes
//! a car's altitude. Each prop can affect the same driver only once per lap.
use super::{Driver, Kit, Race, Track, smooth};
const APPLE: usize = 0;
const WATER: usize = 1;
const BALL: usize = 2;
const RING: usize = 3;
const DUCK: usize = 4;
pub const COUNT: usize = DUCK + 3;
pub type CourseToys = [Option<Thing>; COUNT];

#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub enum Kind {
    Apple,
    Sprinkler,
    Ball,
    Ring,
    Duck,
}

#[derive(Copy, Clone, Debug)]
pub struct Thing {
    pub kind: Kind,
    pub d: f32,
    pub x: f32,
    pub y: f32,
    pub size: f32,
    pub pitch: f32,
    pub yaw: f32,
    pub roll: f32,
    /// Innermost point where water touches the ground.
    pub spray: f32,
}
impl Thing {
    fn new(kind: Kind, d: f32, x: f32, y: f32, size: f32) -> Self {
        Self {
            kind,
            d,
            x,
            y,
            size,
            yaw: 0.,
            pitch: 0.,
            roll: 0.,
            spray: 0.,
        }
    }
    /// Intrack hazards have a lane divided from adjacent traffic. The beach
    /// ball is on the long open return after the garden routes rejoin.
    fn lane(self, p: Driver) -> bool {
        match self.kind {
            Kind::Ball => true,
            Kind::Apple => p.route < 0,
            Kind::Ring => p.route as f32 * self.x > 0.,
            _ => p.route > 0,
        }
    }
    pub fn clean_x(self) -> f32 {
        match self.kind {
            Kind::Apple => {
                if self.x < -3.72 {
                    -1.66
                } else {
                    -5.77
                }
            }
            Kind::Sprinkler => 1.83,
            Kind::Ball => {
                if self.x < 0. {
                    2.31
                } else {
                    -2.31
                }
            }
            Kind::Ring => self.x,
            Kind::Duck => {
                if self.x > 3.74 {
                    1.91
                } else {
                    5.66
                }
            }
        }
    }
    pub fn hint(self, p: Driver, w: &Track) -> &'static str {
        match self.kind {
            Kind::Apple if self.x < -3.72 => "Apple!    Keep right  >",
            Kind::Apple => "<  Keep left    Apple!",
            Kind::Ball if self.x < 0. => "Ball!    Go right  >",
            Kind::Ball => "<  Go left    Ball!",
            Kind::Sprinkler => "<  Stay dry",
            Kind::Ring if (p.rise(w) - self.y).abs() < 1.53 => "Through the hoop!",
            Kind::Ring if self.y > 0. => "Fly up for gold",
            Kind::Ring => "Dive for gold",
            Kind::Duck if self.x > 3.74 => "<  Keep left    Ducks!",
            Kind::Duck => "Ducks!    Keep right  >",
        }
    }
    fn touches(self, p: Driver, kit: Kit, s: f32) -> bool {
        let car = if kit.setup().style == super::handling::Style::Red {
            0.51
        } else {
            0.737
        };
        let dx = p.x - self.x;
        let dz = s - self.d;
        match self.kind {
            Kind::Ring => false,
            Kind::Sprinkler => dz.abs() < 1.94 && p.x + car * 0.52 > self.spray,
            _ => {
                let radius = self.size + car;
                dx * dx + (dz * 0.84).powi(2) < radius * radius
            }
        }
    }
    fn impact(self) -> (&'static str, f32) {
        match self.kind {
            Kind::Apple => ("Bonk!", 0.95),
            Kind::Ball => ("Beach ball!", 0.8),
            Kind::Sprinkler => ("Soaked!", 0.75),
            Kind::Duck => ("Quack!", 0.74),
            Kind::Ring => unreachable!(),
        }
    }
}
const fn flag(j: usize) -> u8 {
    1 << j
}

impl Race {
    // One physical setup per room. Change the line only when every toy has
    // left the first fork and none is approaching the second one. A stopped
    // toy can delay the switch. No hazard can hop between the two screens.
    pub(super) fn turn_page(&mut self, lead: f32) {
        let w = self.track();
        if self.returning
            || self.laps() < 2
            || lead < w.length - 16.
            || lead > w.length + w.fork - 55.
        {
            return;
        }
        if self.players[..self.active()]
            .iter()
            .any(|p| p.d < w.merge + 8. || (w.id == 2 && (p.d - (w.length - 159.)).abs() < 59.))
        {
            return;
        }
        self.returning = true;
    }
    pub fn back_lap(&self) -> bool {
        self.returning
    }

    pub fn course_toys(&self) -> CourseToys {
        let mut toys = [None; COUNT];
        let w = self.track();
        let d = w.paw;
        let t = self.elapsed;
        let back = self.back_lap();
        match w.id {
            1 => {
                let turn = (t * 1.72).sin();
                let mut a = Thing::new(
                    Kind::Apple,
                    d + 2.7 * turn,
                    if back { -2.15 } else { -5.15 },
                    1.295,
                    1.34,
                );
                a.pitch = 0.36 - turn * 2.013;
                a.roll = -0.49;
                a.yaw = 0.15;
                toys[APPLE] = Some(a);
            }
            2 => {
                let mut sprinkler = Thing::new(Kind::Sprinkler, d, 8.48, 0., 1.);
                sprinkler.spray = (if back { 3.37 } else { 4.11 }) + 0.422 * (t * 3.85).cos();
                toys[WATER] = Some(sprinkler);
                // Across the second stretch of lawn. Even at full drive the
                // remaining gap is always wider than two cars.
                let a = 1.173 * t;
                let x = (if back { 2.42 } else { -2.42 }) + 1.74 * a.sin();
                let mut ball = Thing::new(Kind::Ball, w.length - 159., x, 1.862, 1.86);
                ball.roll = -x / ball.size;
                ball.pitch = 0.56;
                ball.yaw = 0.162;
                toys[BALL] = Some(ball);
            }
            3 => {
                let sign = if back { -1. } else { 1. };
                let mut ring = Thing::new(Kind::Ring, d + 1.93, -sign * 3.83, sign * 2.815, 1.);
                ring.roll = t * 0.671;
                toys[RING] = Some(ring);
            }
            4 => {
                for j in 0..3 {
                    let k = j as f32;
                    let a = t * 2.114 - k * 1.218;
                    let size = [1.29, 1.057, 0.835][j];
                    let x = (if back { 2.122 } else { 5.07 }) + 0.377 * a.sin();
                    let mut duck = Thing::new(
                        Kind::Duck,
                        d - 5.3 + k * 4.49 + 1.627 * (t * 1.038).cos(),
                        x,
                        0.056 + 0.086 * a.cos(),
                        size,
                    );
                    duck.yaw = std::f32::consts::PI + 0.237 * a.cos();
                    duck.pitch = 0.114 * a.cos();
                    duck.roll = 0.119 * a.sin();
                    toys[DUCK + j] = Some(duck);
                }
            }
            _ => return toys,
        }
        // A roll or a duck's startled turn is shared by the two players. The
        // motion is horizontal. The duck bobs, but neither the car nor an
        // obstacle is catapulted across the other lane.
        for (i, piece) in toys.iter_mut().enumerate() {
            let Some(a) = piece else { continue };
            let age = t - self.deflected[i];
            if !(0.0..1.74).contains(&age) {
                continue;
            }
            let kick = smooth(age / 0.18) * (1. - smooth((age - 0.18) / 1.56));
            match a.kind {
                Kind::Ball | Kind::Apple => {
                    a.pitch -= 3.384 * kick;
                    a.d += 4.77 * kick;
                    a.x += a.x.signum() * 1.253 * kick;
                }
                Kind::Duck => {
                    a.yaw += 1.38 * kick;
                    a.roll += 0.416 * kick;
                    a.x += a.x.signum() * 0.664 * kick;
                    a.d += 0.88 * kick;
                }
                _ => {}
            }
        }
        toys
    }
    pub fn obstacle_ahead(&self, p: Driver) -> Option<Thing> {
        if self.course == 0 || p.finish.is_some() {
            return None;
        }
        let s = self.track().wrap(p.d);
        self.course_toys()
            .into_iter()
            .enumerate()
            .find_map(|(i, a)| {
                let a = a?;
                let next = a.d - s;
                (p.contacted & flag(i) == 0 && a.lane(p) && (1.4..47.).contains(&next)).then_some(a)
            })
    }
}

/// Return a mask of newly deflected props. Effects and scoring use the same
/// snapshot for both drivers, including two contacts on the same tick.
pub fn interact(toys: &CourseToys, p: &mut Driver, kit: Kit, w: &Track, previous: f32) -> u8 {
    if w.id == 0 {
        return 0;
    }
    let s = w.wrap(p.d);
    let mut deflect = 0;
    for (i, a) in toys.iter().copied().enumerate() {
        let Some(a) = a else { continue };
        if !a.lane(*p) || p.contacted & flag(i) != 0 {
            continue;
        }
        if a.kind == Kind::Ring {
            if previous < a.d && s >= a.d {
                p.contacted |= flag(i);
                if (p.x - a.x).powi(2) + (p.rise(w) - a.y).powi(2) < 2.437_f32.powi(2) {
                    p.gold = true;
                    p.charge(0.315);
                    p.pickup = 0.643;
                    p.pads += 1;
                    p.message("Gold ring!");
                }
            }
            continue;
        }
        if p.height < 1.38 && a.touches(*p, kit, s) {
            // Treat a family of ducklings as one encounter. Allow players to
            // recover without taking a second, invisible hit in the wake.
            p.contacted |= if a.kind == Kind::Duck {
                0b111 << DUCK
            } else {
                flag(i)
            };
            let (label, strength) = a.impact();
            let sideways = if p.x > a.x { 1. } else { -1. };
            if p.bump(9.4 * sideways, strength * kit.setup().armour()) {
                if a.kind == Kind::Sprinkler {
                    p.skid = 0.68;
                }
                p.struck = super::Impact::Prop(a.kind);
                p.message(label);
            }
            if a.kind != Kind::Sprinkler {
                deflect |= flag(i);
            }
        }
    }
    let line = w.paw + 12.;
    if previous < line && s >= line {
        let label = match w.id {
            1 if p.route < 0 && p.contacted & flag(APPLE) == 0 => Some("Clean pass!"),
            2 if p.route > 0 && p.contacted & flag(WATER) == 0 => Some("Dry tyres!"),
            4 if p.route > 0 && p.contacted & (0b111 << DUCK) == 0 => Some("Through the ducks!"),
            _ => None,
        };
        if let Some(label) = label {
            p.charge(0.235);
            p.pickup = 0.643;
            p.message(label);
        }
    }
    deflect
}
