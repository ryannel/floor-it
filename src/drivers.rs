//! Little opponents with a hand on the same stick, pedals and boost button.
//! Decisions read a frozen pre-contact view. The driver has no write access
//! to speed, position, fuel, tyres, opponents or the course.
use super::{Driver, Input, Kind, Kit, Race, SLOTS, smooth};
use crate::track::{MOON, RAIL};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Pace {
    Easy,
    #[default]
    Club,
    Quick,
}
impl Pace {
    pub fn next(self) -> Self {
        match self {
            Self::Easy => Self::Club,
            Self::Club => Self::Quick,
            Self::Quick => Self::Easy,
        }
    }
    pub fn label(self) -> &'static str {
        match self {
            Self::Easy => "Easy",
            Self::Club => "Club",
            Self::Quick => "Quick",
        }
    }
    fn pick(self, v: [f32; 3]) -> f32 {
        v[self as usize]
    }
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Goal {
    #[default]
    Racing,
    Rewind,
    Split,
    Clear,
    Draft,
    Pass,
    Bridge,
    Jump,
    Moon,
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Brain {
    pub aim: f32,
    pub goal: Goal,
    pub pad: Input,
    pub decisions: u32,
    pub last_boost: f32,
    cooldown: u8,
    state: u32,
    // These are intentions. Commit early enough for the other driver to read them.
    fork: i8,
    tube: i8,
    vault: i8,
    roll: f32,
    caution: f32,
    focus: f32,
    loose: f32,
    dodge: bool,
    launch: f32,
    twist: f32,
    pace: f32,
    steering: f32,
    lift: f32,
    pitch: f32,
}
fn draw(seed: &mut u32) -> f32 {
    let mut x = *seed;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *seed = x;
    (x >> 8) as f32 * (1. / 16777216.)
}
pub fn shuffle(heat: u32) -> [usize; super::RIVALS.len()] {
    // Deal from a single shuffled pack. Advance by six cards per heat. In
    // seven standard races every challenger appears three times, with no
    // repeats on the immediately following grid. The twelve-car setting
    // gets all fourteen challengers over two races. Shuffle *within* the
    // two groups so row neighbours, too, change from race to race.
    const N: usize = super::RIVALS.len();
    let mut deck = std::array::from_fn(|i| i);
    fn scatter(cards: &mut [usize], mut seed: u32) {
        for j in (1..cards.len()).rev() {
            let k = (draw(&mut seed) * (j + 1) as f32) as usize;
            cards.swap(j, k);
        }
    }
    scatter(&mut deck, 0x517cc1b7);
    deck.rotate_left(heat as usize * 6 % N);
    let mut state = heat.wrapping_mul(0x9e3779b9).wrapping_add(17).max(1);
    scatter(&mut deck[..6], state);
    state = state.wrapping_mul(0x85ebca6b).max(1);
    scatter(&mut deck[6..10], state);
    scatter(&mut deck[10..], state.rotate_left(13));
    deck
}

// A short-horizon prediction for another toy. Extrapolate a measured
// velocity only for the first part of the reaction window.
#[derive(Clone, Copy, Debug, Default)]
struct Traffic {
    ahead: f32,
    x: f32,
    dx: f32,
    closing: f32,
    width: f32,
    roof: f32,
    falling: f32,
}

fn landing_in(p: &Driver) -> f32 {
    if p.grounded() {
        return 0.;
    }
    let g = crate::suspension::GRAVITY;
    (p.vy + (p.vy * p.vy + 2. * g * p.height.max(0.)).sqrt()) / g
}

// At a ramp, price the piece of floor the wheels will actually land on.
// It can be several lanes outside the centre of a bend. A rival is free
// to take a risk, wait or pick the road beside the jump.
#[derive(Clone, Copy)]
struct Landing {
    x: f32,
    half: f32,
    time: f32,
    to_lip: f32,
    drift: f32,
}
fn forecast(w: &crate::track::Track, p: &Driver) -> Option<Landing> {
    if w.id != 0 || !p.grounded() || p.speed < 8. {
        return None;
    }
    let s = w.wrap(p.d);
    let lip = w
        .jumps
        .iter()
        .find(|j| (0. ..p.speed * 1.72).contains(&(j.lip - s)))?;
    let time = (lip.lip - s) / p.speed;
    let v = super::launch_impulse(lip.lip, p.speed);
    let g = crate::suspension::GRAVITY;
    let flight = (v + (v * v + 2. * g * lip.h).sqrt()) / g;
    let span = flight * p.speed;
    let start = w.frame(lip.lip, lip.x);
    let end = w.frame(lip.lip + span, lip.x);
    let outside = (start.at + start.forward * span - end.at).dot(end.right);
    Some(Landing {
        x: lip.x,
        half: lip.half,
        to_lip: time,
        time: time + flight,
        drift: outside.clamp(-5.4, 5.4),
    })
}

const LANES: [f32; 11] = [
    -5.28, -4.18, -3.18, -2.36, -1.47, 0., 1.47, 2.36, 3.18, 4.18, 5.28,
];

/// A computer driver converts the racing line into ordinary thumbstick
/// travel. Only the rival and external pad rehearsals use this steering.
/// The car itself has no knowledge of the desired line or of upcoming bends.
pub fn aim_stick(p: &Driver, kit: Kit, w: &crate::track::Track, lane: f32, limit: f32) -> f32 {
    let v = p.speed.max(7.);
    let setup = kit.setup();
    let turn = setup.authority(v, 0.) * (1. - 0.162 * smooth((v - 19.) / 17.));
    let road = if w.id < 3 {
        // Read the two tangents of the actual plank/course ahead.
        // Multi-point lookahead handles tight hairpins on Kitchen and Lawn
        // as well as the Bedroom planks.
        let delay = v * if w.id == 0 { 0.173 } else { 0.21 };
        let span = (v * 0.181).clamp(2.42, 5.63);
        let path = |d: f32| {
            let x = if w.inside(w.wrap(d)) && p.route != 0 && lane * (p.route as f32) <= 0. {
                (p.route as f32) * 1.58
            } else if w.id == 0 {
                lane
            } else {
                lane.clamp(-5.2, 5.2)
            };
            w.route(d, x, p.shortcut)
        };
        let a = path(p.d + delay - span);
        let b = path(p.d + delay + span);
        let length = b.at.distance(a.at).max(span * 0.57);
        let fa = a.forward.with_y(0.).normalize_or_zero();
        let fb = b.forward.with_y(0.).normalize_or_zero();
        fb.cross(fa).y * v / length
    } else {
        let arc = w.bend(p.d + v * 0.187);
        arc * v / (1. - arc * lane).clamp(0.65, 1.56)
    };
    let cross = ((lane - p.x) * 7.9 - p.dx * 4.12) / v;
    let correct = (cross / turn.max(0.5)).clamp(-limit, limit);
    super::driving::thumb((road / turn.max(0.5) + correct).clamp(-1., 1.))
}
impl Brain {
    pub fn start(heat: u32, i: usize, k: Kit) -> Self {
        let mut state = (heat.wrapping_add(1).wrapping_mul(0x9e3779b9)
            ^ (i as u32 + 1).wrapping_mul(0x85ebca6b))
        .max(1);
        // Keep behaviour identity attached to the casting, including on a rematch.
        let caution = k.setup().caution;
        let focus = k.setup().focus;
        let roll = draw(&mut state) * 2. - 1.;
        let loose = draw(&mut state);
        let launch = 0.46 + draw(&mut state) * 2.97 + caution * 1.1;
        let twist = draw(&mut state);
        let aim = if i % 2 == 0 { -2.34 } else { 2.34 };
        Self {
            state,
            caution,
            focus,
            roll,
            loose,
            aim,
            launch,
            twist,
            dodge: true,
            ..Default::default()
        }
    }

    pub fn drive(&mut self, r: &Race, i: usize) -> (Input, Input) {
        let before = self.pad;
        let p = &r.players[i];
        if p.finish.is_some() {
            self.pad = Input::default();
            return (self.pad, self.pad);
        }
        let mut cmd = Input::default();
        if self.cooldown == 0 {
            self.cooldown =
                (r.pace.pick([17., 12., 8.]) - self.focus * 3. + 4. * draw(&mut self.state)) as u8;
            self.decisions += 1;
            self.plan(r, i, &mut cmd);
            if cmd.a && !before.a {
                self.last_boost = r.elapsed
            }
        } else {
            self.cooldown -= 1;
            cmd.a = before.a && !p.boost_lock;
        }
        // Reaction delay lives in plan(). Steering feedback can still relax
        // the stick between decisions without inspecting any new hazards.
        let error = self.aim - p.x;
        cmd.x = if r.course < 3 {
            // Stabilise on the ramp instead of changing lanes under a
            // neighbour. No steering correction in flight can undo a bad run-up.
            let w = r.track();
            let speed = p.speed.max(10.);
            let ramp = w.jumps.iter().any(|j| {
                let dist = w.delta(p.d, j.lip);
                (0. ..speed * 0.49).contains(&dist) && (p.x - j.x).abs() < j.half + 0.69
            });
            let limit = if ramp {
                0.26
            } else if p.x.abs() > 7.5 {
                1.
            } else {
                1. - 0.42 * smooth((speed - 18.) / 16.)
            };
            let offset = error.clamp(-5.4, 5.4);
            let line = p.x + offset;
            aim_stick(p, r.kit[i], w, line, limit)
        } else {
            let wanted = (error * 3.86 - p.dx * 0.36 + self.steering).clamp(-11.98, 11.98);
            if wanted.abs() < 0.67 {
                0.
            } else {
                wanted.signum() * 0.128 + wanted * 0.0723
            }
        };
        cmd.y = self.pitch;
        cmd.gas = self.pace;
        cmd.brake = self.lift;
        self.pad = cmd;
        (cmd, cmd.edge(before))
    }

    fn plan(&mut self, r: &Race, i: usize, cmd: &mut Input) {
        let k = r.kit[i];
        let p = &r.players[i];
        let w = r.track();
        let s = w.wrap(p.d);
        let speed = p.speed.max(14.);
        let remaining = r.distance() - p.d;
        let lap = (p.d / w.length).max(0.) as u32;
        // A little uncertainty at each new feature, never a periodic steering input.
        if self.fork == 0 && w.fork - s > 0. && w.fork - s < speed * 1.65 {
            let mut inside = 0.78 - self.caution * 0.59;
            if k.setup().armour() < 0.75 {
                inside += 0.17
            }
            if w.id == 0 && r.morning.asleep() {
                inside += 0.25
            }
            if lap > 0 && p.place > 2 {
                inside += 0.17
            }
            let risk = if w.id == 1 { -1 } else { 1 };
            let crowd = r.players[..r.active()]
                .iter()
                .filter(|q| q.x * risk as f32 > 0. && (q.d - p.d).abs() < 15.)
                .count();
            self.fork = if draw(&mut self.state) < inside - (crowd as f32 - 2.) * 0.104 {
                risk
            } else {
                -risk
            };
            self.dodge =
                draw(&mut self.state) < r.pace.pick([0.56, 0.81, 0.94]) + 0.14 * (self.focus - 0.5);
        } else if s > w.merge {
            self.fork = 0
        }
        if w.id == 0 && self.tube == 0 && (MOON[0] - speed * 1.52..MOON[0]).contains(&s) {
            // Take the express tube unless it is crowded. The open upper
            // bridge gives a charged driver room to overtake.
            let congestion = r.players[..r.active()]
                .iter()
                .filter(|q| q.x > 0. && (q.d - p.d).abs() < 9.)
                .count();
            let odds = 0.74 - 0.32 * p.fuel + 0.16 * self.focus - 0.09 * (congestion as f32 - 2.);
            self.tube = if draw(&mut self.state) < odds { 1 } else { -1 };
        }
        if s > MOON[1] {
            self.tube = 0;
        }
        if s > RAIL + 7. {
            self.vault = 0;
        }
        let mut other = [Traffic::default(); SLOTS];
        let jump = forecast(w, p);
        let mut n = 0;
        for (j, q) in r.players[..r.active()].iter().enumerate() {
            let ahead = q.d - p.d;
            if i == j
                || q.finish.is_some()
                || !(-17.5..34.).contains(&ahead)
                || q.shortcut != p.shortcut
                    && (w.id != 0
                        || p.shortcut
                        || w.cut_limits().0 - s > 7.5
                        || s > w.cut_limits().0)
                || q.route * p.route < 0
                || w.id != 0 && (q.rise(w) - p.rise(w)).abs() > 2.86
            {
                continue;
            }
            other[n] = Traffic {
                ahead,
                x: q.x,
                dx: q.dx,
                closing: p.speed - q.speed,
                width: if w.id < 3 {
                    k.footprint()[0] + r.kit[j].footprint()[0] + 0.328
                } else {
                    1.96
                },
                roof: (q.rise(w) - p.rise(w)).abs(),
                falling: if w.id == 0 { landing_in(q) } else { 0. },
            };
            n += 1;
        }
        let traffic = &other[..n];
        let mut hint = Goal::Racing;
        let mut strength = 0.75;
        let bend = w.bend(p.d + speed * 0.49);
        let later = w.bend(p.d + speed * 0.94);
        let line = ((bend * 0.78 + later * 0.22) * 91.).clamp(-4.3, 4.3);
        let mut target = (line + self.roll * (1.9 - bend.abs() * 26.).max(0.59)).clamp(-4.68, 4.68);
        let mut limits: [f32; 2] = [-5.62, 5.62];
        if p.route != 0 && (p.shortcut || w.moon(s) || s < w.merge - 1.) {
            if p.route > 0 {
                limits[0] = 1.41;
            } else {
                limits[1] = -1.41;
            }
            target = p.route as f32 * (3.46 + self.roll);
        }
        let mut danger = false;
        self.pitch = 0.;
        if w.fork - s >= 0. && w.fork - s < speed * 1.31 && self.fork != 0 {
            target = 3.63 * self.fork as f32;
            strength = 3.;
            hint = Goal::Split;
            if w.fork - s < speed * 0.92 {
                if self.fork > 0 {
                    limits[0] = 1.42
                } else {
                    limits[1] = -1.42
                }
            }
        }
        let (entry, _) = w.cut_limits();
        if w.id == 0
            && (p.shortcut || (s <= entry && s > entry - speed * 1.31 && self.cuts(r, i, *p, lap)))
        {
            target = if p.shortcut { 3.75 } else { 5.05 };
            strength = 3.36;
            hint = Goal::Bridge;
            limits[0] = if p.shortcut { 1.43 } else { 3.58 };
        }
        // Two small cars can just share the ruler. Before committing
        // to an already full mouth, go round on the wood or tuck in.
        // Look across the seam while the other car is still on the ramp.
        let approach = w.id == 0 && (0. ..speed * 1.24).contains(&(entry - s));
        let queued = approach
            && traffic.iter().any(|q| {
                let time = ((entry - s) / speed).min(0.38);
                let across = q.x + q.dx * time;
                let near = q.ahead - q.closing * time;
                (0. ..5.15).contains(&near)
                    && (2.49..7.8).contains(&across)
                    && ((across - 5.06).abs() < q.width * 0.68 || q.width > 2.19)
            });
        if approach && queued && p.x + 0.24 * p.dx < 3.6 && entry - s > 3. {
            target = target.min(0.47);
            limits[1] = 1.55;
            strength = 2.51;
            hint = Goal::Racing;
        } else if approach && entry - s < 8.82 {
            let margin = k.footprint()[0] + 0.18;
            if p.x > 3. && p.x < 7.18 {
                limits = [2.98 + margin, 7.18 - margin];
                target = target.clamp(limits[0], limits[1]);
            } else if p.x < 3. {
                limits[0] = -5.62;
                limits[1] = 2.98 - margin;
                target = target.min(limits[1]);
            }
        }
        if r.paw_warning(*p) && p.route > 0 && self.dodge {
            target = 1.48;
            strength = 5.81;
            danger = true;
            hint = Goal::Clear;
        }
        if let Some(obj) = r.obstacle_ahead(*p) {
            if obj.kind == Kind::Ring {
                self.pitch = obj.y / 3.97
            }
            if self.dodge || obj.kind == Kind::Ring {
                target = obj.clean_x();
                strength = 4.26;
                danger = true;
                hint = Goal::Clear;
            }
        }
        if w.id == 0 && self.tube != 0 && s < MOON[0] && s > MOON[0] - speed * 1.13 {
            hint = Goal::Moon;
            target = self.tube as f32 * 3.86;
            strength = 2.61;
            if MOON[0] - s < speed * 0.49 {
                if self.tube > 0 {
                    limits[0] = 1.41
                } else {
                    limits[1] = -1.41
                }
            }
        }
        if w.id == 0 && (RAIL - 54.0..RAIL).contains(&s) && r.train.warning() {
            let exit_time = (RAIL - s) / speed;
            let crowded = r.train.near(exit_time, 3.8, 1.36);
            if self.vault == 0 {
                let chance = if crowded { 0.87 } else { 0.11 } + 0.17 * (0.5 - self.caution);
                self.vault = if draw(&mut self.state) < chance {
                    -1
                } else {
                    1
                };
            }
            danger = crowded;
            if self.vault < 0 {
                hint = Goal::Jump;
                target = -3.27;
                strength = 3.63;
                if RAIL - s < speed * 1.21 {
                    limits[1] = -1.46
                }
            } else {
                target = if r.train.along(0, exit_time) < 3.8 {
                    5.2
                } else {
                    1.72
                };
                strength = 3.14;
                hint = Goal::Clear;
                limits[0] = 1.41;
            }
        }
        if w.id == 0
            && (crate::track::REWIND - speed * 1.14..crate::track::REWIND).contains(&s)
            && !p.charged()
            && !p.burn
            && self.focus + self.loose * 0.54 > 0.68
        {
            target = super::saturday::key(lap as i32);
            strength = 1.77;
            hint = Goal::Rewind
        }
        if hint == Goal::Racing {
            for j in w.jumps {
                let t = (j.lip - j.ramp - s) / speed;
                if (-0.27..1.02).contains(&t) && t > -0.25 {
                    let go = self.caution < 0.39
                        || self.loose > 0.77
                        || ((p.x - j.x).abs() < j.half - 0.49 && self.caution < 0.66);
                    target = if go {
                        j.x
                    } else {
                        if j.x > 0. { -4.41 } else { 4.41 }
                    };
                    strength = 1.73;
                    hint = Goal::Jump;
                }
            }
        }

        if let Some(j) = jump
            && j.to_lip < 0.44
        {
            let outer = p.x - j.x;
            let clearance = k.footprint()[0] + 0.16;
            // Do not call for a lane change across a guard already in reach.
            if outer.abs() < j.half {
                limits[0] = limits[0].max(j.x - j.half + clearance);
                limits[1] = limits[1].min(j.x + j.half - clearance);
            } else if outer > 0. {
                limits[0] = limits[0].max((j.x + j.half + clearance).min(5.24));
            } else {
                limits[1] = limits[1].min((j.x - j.half - clearance).max(-5.24));
            }
        }
        // Cost each lane for travel, time on the inside, another car's
        // evolving footprint, and the next energy or route opportunity.
        let mut best = f32::INFINITY;
        let mut lane = target;
        // Look for the gap *before* opening the throttle. A burst closes
        // several lengths during the time a toy normally changes lanes.
        let setting_up = w.id == 0
            && p.fuel > 0.42
            && !p.burn
            && !danger
            && r.elapsed - self.last_boost > r.pace.pick([6.7, 5.2, 4.2]) - 0.83;
        let overtaking = w.id == 0 && (setting_up || p.burn);
        for x in LANES {
            if x < limits[0] || x > limits[1] {
                continue;
            }
            let projected = |t: f32| {
                p.x + p.dx * t.min(0.124) * (1. - smooth(t / 0.48))
                    + (x - p.x).clamp(-10.2 * t, 10.2 * t) * (1. - (-3.9 * t).exp())
            };
            let mut cost = (target - x).abs() * strength
                + (if overtaking { 0.51 } else { 0.27 }) * (self.aim - x).abs()
                + 0.26 * (x - p.x).abs()
                + 0.63 * (x.abs() - 4.76).max(0.);
            if let Some(j) = jump
                && (x - j.x).abs() <= j.half
            {
                // Both the run-up and the exit need a car's width to spare.
                let shoulder = (x + j.drift).abs() - 5.31;
                cost += 2.63 * shoulder.max(0.);
                cost += (k.footprint()[0] + 0.22 - j.half + (x - j.x).abs()).max(0.) * 4.54;
            }
            let mut why = hint;
            for q in traffic {
                // Closing speed decides when to leave a slipstream to pass.
                let draft = (q.ahead - 8.5).abs() < 6.7
                    && q.closing < 3.86
                    && !p.burn
                    && !p.charged()
                    && !setting_up;
                if draft {
                    let pull = (2.22 * k.setup().slipstream() / 3.64)
                        * (1. - smooth((q.x - x).abs() / 3.57));
                    cost -= pull;
                    if pull > 1.17 && why == Goal::Racing {
                        why = Goal::Draft
                    }
                }
                let mut risk = 0_f32;
                for t in [0.14_f32, 0.37, 0.67, 0.91] {
                    let dx = (q.x + q.dx * t.min(0.26) - projected(t)).abs();
                    let exit = if overtaking {
                        (if p.burn { 4.7 } else { 3.8 }) * t * t
                    } else {
                        0.
                    };
                    let gap = (q.ahead - q.closing * t - exit).abs();
                    if gap > 5.6 || dx > q.width + 1.68 {
                        continue;
                    }
                    let weight = (1. - smooth((gap - 2.27) / 3.12))
                        * (1. - smooth((dx - q.width + 0.52) / 1.86));
                    risk = risk.max(weight * (1.16 - 0.58 * t));
                }
                // The other car is above us now. It could be level
                // with our front axle before the next bend.
                let mut airborne = 1. - smooth((q.roof - 0.57) / 1.59);
                if q.falling > 0. && q.falling < 0.85 {
                    let x1 = q.x + q.dx * q.falling;
                    let nearby = (q.ahead - q.closing * q.falling).abs();
                    risk = risk.max(
                        (1. - smooth((nearby - 2.) / 3.5))
                            * (1. - smooth(((x1 - x).abs() - q.width) / 2.)),
                    );
                    airborne = 1.;
                }
                cost += risk * (7.23 + 9.5 * self.caution) * airborne;
                if let Some(j) = jump
                    && (x - j.x).abs() < j.half
                {
                    let d = (q.ahead - q.closing * j.time).abs();
                    let side = (q.x + q.dx * j.time.min(0.26) - x - j.drift).abs();
                    cost += (1. - smooth((d - 2.28) / 4.92))
                        * (1. - smooth((side - q.width) / 2.14))
                        * (5.1 + 4. * self.caution);
                }
                // Yield an occupied lane at the B-pillar even if it would
                // leave a beautiful open road a second later.
                if w.id == 0
                    && q.ahead.abs() < 3.68
                    && (p.x - q.x) * (x - q.x) < 0.
                    && q.roof < 1.46
                {
                    cost += 10.11;
                }
                if (1.3..8.36).contains(&q.ahead)
                    && q.closing > 1.2
                    && (p.x - q.x).abs() < 2.3
                    && (x - q.x).abs() >= q.width
                    && why == Goal::Racing
                {
                    why = Goal::Pass
                }
            }
            if cost < best {
                best = cost;
                lane = x;
                self.goal = why
            }
        }
        // The bedroom start is a wide launch lane. Carry the slot to
        // take-off instead of crossing three other cars to hit the middle.
        // This is a choice by the visiting driver, never a steering aid.
        if w.id == 0 && p.d < w.jumps[0].lip {
            lane = p.x.clamp(-4.65, 4.65);
        }
        self.aim = lane;
        self.steering = w.bend(p.d + 3.) * 0.075 * p.speed * p.speed;
        let mut brake = 0_f32;
        let mut blocked = false;
        let mut brake_soon = queued && p.x > 3.5;
        if brake_soon
            && !p.shortcut
            && traffic.iter().any(|q| {
                q.x > 2.8
                    && q.ahead > 0.
                    && q.ahead < 3.19 + q.closing.max(0.) * 0.29
                    && (q.x - p.x).abs() < q.width
            })
        {
            brake = 0.38;
            blocked = true;
        }
        let mut opportunity = false;
        for q in traffic {
            if q.roof > 1.4 && (q.falling == 0. || q.falling > 0.48) {
                continue;
            }
            let lateral = (p.x - q.x + (p.dx - q.dx) * 0.17).abs();
            let pass = (q.x - lane).abs() > q.width && lateral > q.width * 0.68;
            // Traffic on another racing line is a reason to commit to a
            // pass. Interrupt an attempt only for a car we would run into.
            let crossing = (p.x - q.x + (p.dx - q.dx) * 0.15).abs() < q.width * 0.91;
            brake_soon |=
                crossing && q.ahead > 0. && q.ahead < (3.15 + q.closing.max(0.) * 0.39) && !pass;
            if q.ahead > 0. && q.ahead < 15. && lateral < 2.01 && !pass {
                if q.ahead < 6.67 || q.closing > -0.37 {
                    blocked = true
                }
                if q.ahead < 2.92 + q.closing * 0.203 && q.closing > 2.56 {
                    brake = brake.max((q.closing * 0.036).min(0.62));
                }
            }
            opportunity |= q.ahead > 2.2 && q.ahead < 22.6;
        }
        let rms = 0.5 * (bend.abs() + later.abs());
        let peak = bend
            .abs()
            .max(later.abs())
            .max(w.bend(p.d + speed * 1.83).abs())
            .max(w.bend(p.d + speed * 0.19).abs())
            .max(w.bend(p.d + speed * 1.41).abs());
        let run_up = w.id < 3
            && w.jumps.iter().any(|j| {
                (0. ..speed * 0.67).contains(&w.delta(p.d, j.lip))
                    && (p.x - j.x).abs() < j.half + 0.7
            });
        let room_to_pass = w.id >= 3
            || remaining < 53.
            || (peak < 0.036 && !p.shortcut && p.route == 0 && p.tyres.scrub < 0.44);
        let safe = !run_up
            && p.x.abs() < 6.7
            && p.dx.abs() < 5.
            && rms < 0.027 + self.focus * 0.018
            && peak < 0.039 + self.focus * 0.008
            && !blocked
            && !danger;
        // Rivals press the same boost button and spend the same charge as players.
        let desperate = remaining < 54.3 || p.tow > 0.84 && room_to_pass;
        let risk = (1. - self.caution) * 0.36 + self.focus * 0.64;
        let warmed = r.elapsed > self.launch + r.pace.pick([1.98, 0.83, 0.03]);
        let patience =
            (r.elapsed - self.last_boost) > r.pace.pick([13., 9.1, 6.1]) + self.twist * 1.7;
        let launch = p.bursts == 0 && warmed;
        let bank_late =
            remaining > 65. && remaining < 114. && !desperate && !opportunity && self.focus > 0.63;
        // Consider the bend where full boost will arrive, including the
        // landing. Catch-up urgency cannot buy lateral grip. A sprint is
        // safe once the line is closer than the car's run-out.
        let loaded = w.id < 3 && remaining > 18. && {
            let at_speed = (speed + 10.).clamp(26., 34.);
            let arc = [0.29, 0.57, 0.83, 1.04]
                .into_iter()
                .map(|time| w.bend(p.d + (at_speed * time).min(remaining)).abs())
                .fold(0., f32::max);
            at_speed * at_speed * arc > 30. + 5. * self.focus
                || w.jumps.iter().any(|j| {
                    let dist = w.delta(p.d, j.lip);
                    (0. ..at_speed * 1.14).contains(&dist) && (p.x - j.x).abs() < j.half + 0.76
                })
        };
        // Keep a thumb down between decisions. Bank some for the next exit
        // and lift early if traffic, the tyres or a bend need the grip.
        let opening = warmed
            && (p.bursts == 0
                || remaining < 24.
                || r.elapsed - self.last_boost > r.pace.pick([6.7, 5.2, 4.2]))
            && !loaded
            && (room_to_pass || p.tow > 0.66 && peak < 0.039)
            && !bank_late
            && p.can_boost()
            && (p.fuel >= 0.32 || desperate)
            && p.stun <= 0.
            && brake < 0.1
            && (w.id >= 3 || p.x.abs() < 7.5 && p.dx.abs() < 6.6 && !run_up && p.grounded())
            && ((safe
                && (launch || patience || opportunity && risk > r.pace.pick([0.96, 0.65, 0.35])))
                || desperate && !blocked
                || remaining < 28.);
        let stretch = r.pace.pick([0.86, 1.28, 1.67]) + self.focus * 0.34;
        // Once clear, commit to the pass. Do not cancel a squeeze every
        // time a future bend enters the brake horizon. A car in the way,
        // a real slide or leaving the road can still call it off immediately.
        let commit = w.id == 0
            && p.boost_age < 0.76
            && p.speed < 34.4
            && !brake_soon
            && p.x.abs() < 6.78
            && !p.rubbing;
        let hold = p.burn
            && p.fuel > 0.
            && p.stun <= 0.
            && brake < 0.19
            && (remaining < 14.
                || commit && (p.x + p.dx * 0.26).abs() < 7.32
                || !blocked
                    && !danger
                    && (remaining < 41.
                        || !loaded
                            && p.boost_age < stretch
                            && p.x.abs() < 7.3
                            && (p.x + 0.45 * p.dx).abs() < 7.6));
        cmd.a = opening || hold;
        // Give the pack a spread of pedal habits. Easy leaves room to
        // learn, Club rewards a clean pass and Quick fights for the apex.
        let base = if w.id == 0 {
            r.pace.pick([0.556, 0.632, 0.837]) + 0.117 * self.focus + 0.055 * self.roll
        } else {
            r.pace.pick([0.688, 0.799, 0.966]) + 0.053 * self.focus + 0.014 * self.roll
        };
        let turn = (1. - self.focus) * smooth((rms - 0.023) / 0.057) * 0.119;
        let fatigue = p.tyres.scrub * 0.038;
        let react = (r.elapsed - 0.028 - 0.185 * self.loose) * 18.;
        // A driver who has lost the pack is willing to press the same
        // throttle a little farther. No extra speed, grip or free charge.
        let push = if w.id == 0 {
            let distant = if p.tow > 0.96 {
                let lead = r.players[..r.active()]
                    .iter()
                    .map(|driver| driver.d.min(r.distance()))
                    .fold(p.d, f32::max);
                smooth((lead - p.d - 36.) / 36.)
            } else {
                0.
            };
            smooth((p.tow - 0.77) / 0.23) * r.pace.pick([0.094, 0.041, 0.016])
                + distant * r.pace.pick([0.158, 0.109, 0.044])
        } else {
            0.
        };
        self.pace = (base + push - turn - fatigue).clamp(0.58, 1.) * react.clamp(0., 1.);
        let corner_speed = if w.id < 3 {
            (34.5 / peak.max(0.01)).sqrt()
        } else {
            50.
        };
        // Lift before braking, leave some grip for steering, and save
        // hard braking for a blockage directly on the racing line.
        let slow = smooth((speed - corner_speed + 1.4) / 6.);
        if !p.burn {
            self.pace *= 1. - 0.62 * slow;
        }
        let losing_line = w.id == 0
            && p.burn
            && p.speed > 26.
            && remaining > 9.
            && p.dx.abs() > 5.
            && (p.x + 0.64 * p.dx).abs() > 6.32;
        self.lift = if losing_line
            || w.id < 3 && p.speed > 22. && p.x.abs() + 0.49 * (p.dx * p.x.signum()).max(0.) > 9.2
        {
            0.337
        } else if p.burn {
            brake * 0.47
        } else {
            brake.min(0.325).max(slow * 0.132)
        };
    }

    fn cuts(&self, r: &Race, i: usize, p: Driver, lap: u32) -> bool {
        // Two toys can fit in the flared mouth. A driver already
        // positioned on the floor may prefer its long acceleration lane.
        let mut space = 4.19 - 2. * r.kit[i].footprint()[0];
        for (j, other) in r.players[..r.active()].iter().enumerate() {
            if i != j
                && other.finish.is_none()
                && other.x > 2.98
                && (0.0..4.11).contains(&(other.d - p.d))
            {
                space -= 2. * r.kit[j].footprint()[0] + 0.19;
            }
        }
        if space < 0. {
            return false;
        }
        let skill = r.pace.pick([0.25, 0.57, 0.87]) + 0.33 * (self.focus - 0.5) + 0.22 * p.tow;
        let confidence = (self.loose + lap as f32 * 0.418).fract();
        confidence < skill * if p.place == 1 { 0.71 } else { 1. }
    }
}
pub fn pilot(r: &Race, i: usize) -> Input {
    let mut trial = Brain::start(r.heat, i, r.kit[i]);
    trial.aim = r.players[i].x;
    trial.drive(r, i).0
}
