//! Couch race state machine. Fixed steps keep taps, collisions and launches independent of display rate.
use crate::suspension::{self, Road, Springs};
use crate::track::*;
#[path = "bench.rs"]
mod bench;
pub use bench::Bench;
#[path = "charge.rs"]
pub mod charge;
#[path = "driving.rs"]
pub mod driving;
#[path = "motor.rs"]
pub mod motor;
#[path = "playthings.rs"]
mod playthings;
#[path = "scenery.rs"]
pub mod scenery;
pub use playthings::Kind;
#[path = "radio.rs"]
pub mod radio;
#[path = "railway.rs"]
pub mod railway;
#[path = "road.rs"]
pub mod road;
#[path = "saturday.rs"]
pub mod saturday;
#[path = "tyres.rs"]
pub mod tyres;
const MAX_SPEED: f32 = 41.86;
pub const STEP: f32 = 1. / 120.;
pub const SLOTS: usize = 20;
pub const STANDARD: usize = 8;
pub const REEL_TIME: f32 = 1.31;
#[path = "guest_specs.rs"]
mod guest_specs;
#[path = "handling.rs"]
pub mod handling;
#[path = "sizes.rs"]
mod sizes;
pub use guest_specs::GUEST_SPECS;
pub const RIVALS: [&str; SLOTS - 6] = [
    "Skipper",
    "Scoops",
    "Orbit",
    "Chomp",
    "Cabbie",
    "Whistle",
    "Five Alarm",
    "Static",
    "Matchstick",
    "Kickflip",
    "Dodgem",
    "Sunset",
    "Splinter",
    "Blue Streak",
];
#[path = "drivers.rs"]
pub mod drivers;
pub use drivers::{Brain, Pace};
pub const TOYS: [&str; 6] = [
    "Button",
    "Special Delivery",
    "Red Racer",
    "Grape Stomper",
    "Tangerine",
    "Top Dog",
];
pub const TALENT: [&str; 6] = [
    "Quick off the line",
    "Extra rocket fuel",
    "Squeezes through gaps",
    "Rolls over trouble",
    "Fast on the straights",
    "Leaves mustard behind",
];
pub const TRICKS: [&str; 3] = ["Magnet", "Marbles", "Bubble"];
pub const GEAR: [&str; 3] = ["Soft tyres", "Bumpers", "Big battery"];

#[derive(Clone, Copy, Debug, Default)]
pub struct Input {
    pub x: f32,
    pub y: f32,
    pub gas: f32,
    pub brake: f32,
    pub a: bool,
    pub b: bool,
    pub setup: bool,
    pub springs: bool,
    pub gear: bool,
    pub assist: bool,
    pub solo: bool,
    pub pause: bool,
    pub lights: bool,
    pub inspect: bool,
    pub view: bool,
    pub rear: bool,
    /// Selection and latch directions. D-pad on the bench, never the camera stick.
    pub panel: [i8; 2],
}
impl Input {
    pub fn retain_presses(&mut self, old: Self) {
        self.a |= old.a;
        self.b |= old.b;
        self.setup |= old.setup;
        self.springs |= old.springs;
        self.assist |= old.assist;
        self.lights |= old.lights;
        self.gear |= old.gear;
        self.view |= old.view;
        self.rear |= old.rear;
        self.inspect |= old.inspect;
        for (now, before) in self.panel.iter_mut().zip(old.panel) {
            if *now == 0 {
                *now = before;
            }
        }
        self.solo |= old.solo;
        self.pause |= old.pause;
        if old.x.abs() > self.x.abs() {
            self.x = old.x
        }
        if old.y.abs() > self.y.abs() {
            self.y = old.y
        }
        self.gas = self.gas.max(old.gas);
        self.brake = self.brake.max(old.brake);
    }
    pub fn edge(self, old: Self) -> Self {
        let movement = |x: f32, y: f32| {
            if x.abs() > 0.51 && (y.abs() <= 0.51 || x.signum() != y.signum()) {
                x.signum()
            } else {
                0.
            }
        };
        Self {
            x: movement(self.x, old.x),
            y: movement(self.y, old.y),
            a: self.a && !old.a,
            b: self.b && !old.b,
            setup: self.setup && !old.setup,
            springs: self.springs && !old.springs,
            solo: self.solo && !old.solo,
            lights: self.lights && !old.lights,
            gear: self.gear && !old.gear,
            view: self.view && !old.view,
            inspect: self.inspect && !old.inspect,
            panel: std::array::from_fn(|i| {
                if old.panel[i] == self.panel[i] {
                    0
                } else {
                    self.panel[i]
                }
            }),
            rear: self.rear && !old.rear,
            pause: self.pause && !old.pause,
            assist: self.assist && !old.assist,
            ..Self::default()
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Kit {
    pub toy: usize,
    /// Local index within either the starting tray or the visitor set.
    pub guest: bool,
    pub trick: usize,
    pub gear: usize,
    pub auto: bool,
    pub firm: bool,
    pub ready: bool,
}
impl Kit {
    pub fn model(self) -> usize {
        self.toy + if self.guest { TOYS.len() } else { 0 }
    }
    pub fn roof(self, room: usize) -> f32 {
        match room {
            3 => 0.68,
            4 => 1.66,
            _ => sizes::HEIGHT[self.model()],
        }
    }
    pub fn footprint(self) -> [f32; 3] {
        if self.guest {
            sizes::GUESTS[self.toy]
        } else {
            sizes::DRIVERS[self.toy]
        }
    }
    pub fn spec(self) -> suspension::Spec {
        if self.guest {
            GUEST_SPECS[self.toy]
        } else {
            suspension::TOYS[self.toy]
        }
    }
    pub fn name(self) -> &'static str {
        if self.guest {
            RIVALS[self.toy]
        } else {
            TOYS[self.toy]
        }
    }
    pub fn mustard(self) -> bool {
        !self.guest && self.toy == 5 && self.trick == 1
    }
    pub fn guest(toy: usize) -> Self {
        Self {
            guest: true,
            auto: false,
            toy,
            ready: false,
            trick: [0, 2, 2, 1, 0, 2, 2, 0, 1, 1, 0, 2, 1, 0][toy],
            gear: [0, 1, 2, 0, 2, 1, 1, 0, 2, 0, 1, 2, 2, 0][toy],
            firm: matches!(toy, 2 | 4 | 8 | 9 | 13),
        }
    }
    pub fn new(toy: usize) -> Self {
        Self {
            toy,
            guest: false,
            trick: [0, 1, 2, 2, 0, 1][toy],
            gear: [0, 2, 1, 0, 2, 1][toy],
            auto: true,
            firm: false,
            ready: false,
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    Box,
    Bench,
    Map,
    Grid,
    Run,
    Pause,
    Results,
}
/// What hit the toy survives a replacement HUD message in the same picture.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Impact {
    #[default]
    Body,
    Paw,
    Rail,
    Marbles,
    Mustard,
    Prop(Kind),
}
/// Rubber skirt only. A light squeeze and a hard bank have different sounds.
#[derive(Clone, Copy, Debug, Default)]
pub struct Skirt {
    pub count: u32,
    pub strength: f32,
    next: f32,
}
impl Skirt {
    fn compress(&mut self, time: f32, approach: f32) {
        if approach > 1.77 && time >= self.next {
            self.count += 1;
            self.strength = (approach / 10.83).min(1.);
            self.next = time + 0.289;
        }
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Driver {
    pub skirt: Skirt,
    pub d: f32,
    pub speed: f32,
    pub x: f32,
    pub dx: f32,
    pub steer: f32,
    pub springs: Springs,
    pub motion: road::Attachment,
    pub ground: [road::Foot; 4],
    pub yaw: f32,
    pub tyres: tyres::Running,
    pub power: motor::Power,
    pub drift: driving::Drift,
    pub contact: scenery::Contact,
    pub follow: driving::Follow,
    pub approach: road::Line,
    pub lights: bool,
    pub route: i8,
    pub trip: railway::Passage,
    pub shortcut: bool,
    pub climbing: bool,
    pub elevation: f32,
    pub height: f32,
    pub vy: f32,
    pub angle: f32,
    pub bank: f32,
    pub padded: bool,
    pub fuel: f32,
    pub burn: bool,
    pub ask_timer: f32,
    pub surge: f32,
    pub bursts: u32,
    pub tow: f32,
    pub recovery: f32,
    pub draft: f32,
    pub stun: f32,
    pub immunity: f32,
    pub wall: f32,
    // Sustained contact survives the short impact cooldown. Sound only.
    pub rubbing: bool,
    pub boost_age: f32,
    pub land: f32,
    pub air: f32,
    pub trick_cd: f32,
    pub shield: f32,
    pub magnet: f32,
    pub magnet_target: usize,
    pub pickup: f32,
    pub finish: Option<f32>,
    pub place: usize,
    pub last_lap: f32,
    pub toast: &'static str,
    pub say: f32,
    pub clean: f32,
    pub reserve: f32,
    pub grit: f32,
    pub dazzle: f32,
    pub pad_flash: f32,
    pub skid: f32,
    pub pads: u32,
    pub hits: u32,
    pub struck: Impact,
    pub empty_magnet: u32,
    pub launches: u32,
    pub contacted: u8,
    pub gold: bool,
}
impl Driver {
    pub fn message(&mut self, w: &'static str) {
        self.toast = w;
        self.say = 1.16;
    }
    pub fn rise(self, w: &Track) -> f32 {
        if w.id != 3 {
            return self.height;
        }
        // Pull the flight towards the hoop's centre at its outer edge.
        // Leave headroom for a biplane to bank and roll even at full stick.
        let dx = if self.route == 0 {
            self.x.abs()
        } else {
            (self.x.abs() - 3.83).abs()
        };
        let radius = if self.route == 0 { 7.68_f32 } else { 4.94_f32 };
        let ceiling = (radius * radius - dx * dx).max(0.).sqrt().min(5.2);
        (self.elevation + self.height).clamp(-ceiling, ceiling)
    }
    pub fn grounded(self) -> bool {
        self.climbing || (self.height < 0.002 && self.vy.abs() <= 0.05)
    }
    fn take_off(&mut self, impulse: f32) {
        self.climbing = false;
        self.vy = impulse;
        self.air = 0.;
        self.launches += 1;
    }
    pub fn bump(&mut self, towards: f32, hard: f32) -> bool {
        if self.immunity > 0. {
            return false;
        }
        if self.shield > 0. {
            self.shield = 0.;
            self.immunity = 0.88;
            self.charge(0.135);
            self.message("Saved!");
            return false;
        }
        let hard = if self.padded { hard * 0.55 } else { hard };
        self.hits += 1;
        self.struck = Impact::Body;
        // A swat transfers lateral momentum. Keep the remaining forward
        // component instead of rotating a fixed, reduced speed through 90°
        // when the lateral impulse exceeds it at low speed.
        let forward = self.velocity().components()[0] * (1. - 0.26 * hard);
        let side_limit = (forward.abs() * 0.38 + 1.6).min(14.);
        self.dx = (self.dx * 0.25 + towards * hard).clamp(-side_limit, side_limit);
        self.speed = forward.hypot(self.dx);
        self.stun = 0.38 * hard;
        self.immunity = 1.31;
        self.charge(0.06);
        self.clean = 0.;
        // Side impacts transfer load into the dampers. Only the end of a ramp can launch the car.
        true
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Trap {
    pub d: f32,
    pub x: f32,
    pub life: f32,
    pub arm: f32,
    pub yellow: bool,
    pub owner: usize,
    pub altitude: f32,
    pub shortcut: bool,
}
#[derive(Clone, Copy, Debug)]
pub struct Race {
    pub stage: Phase,
    pub radio: radio::Radio,
    pub bench: Bench,
    pub onboard: [bool; 2],
    pub kit: [Kit; SLOTS],
    // Trick and upgrade follow each player's copy. Auto drive follows the seat.
    pub setups: [[Option<(u8, u8, bool)>; 6]; 2],
    pub saved_second: Option<Kit>,
    pub players: [Driver; SLOTS],
    pub trails: [scenery::Trail; SLOTS],
    pub cpu: bool,
    pub extras: bool,
    pub field: usize,
    pub pace: Pace,
    pub heat: u32,
    pub brains: [Brain; SLOTS],
    pub course: usize,
    pub cup: bool,
    pub total: [u16; SLOTS],
    pub wins: [u16; 2],
    pub traps: [Trap; 8],
    pub map: usize,
    pub clock: f32,
    pub elapsed: f32,
    pub countdown: f32,
    pub hold: f32,
    pub winner: Option<usize>,
    pub first_finish: f32,
    pub started: bool,
    pub paw_clock: f32,
    pub train: railway::Railway,
    pub morning: saturday::Morning,
    pub paw_release: f32,
    pub paw_lap: i32,
    pub returning: bool,
    pub deflected: [f32; playthings::COUNT],
    pub bridge_clock: f32,
    pub bridge_lap: i32,
    pub paused: Phase,
    pub pause_choice: usize,
    pub result_choice: usize,
    pub leader: usize,
    pub prev: [Input; 2],
    pub focus: f32,
}
impl Default for Race {
    fn default() -> Self {
        Self {
            stage: Phase::Box,
            radio: radio::Radio::default(),
            bench: Bench::default(),
            onboard: [false; 2],
            kit: std::array::from_fn(|i| Kit::new([0, 1, 3, 5].get(i).copied().unwrap_or(0))),
            setups: [[None; 6]; 2],
            saved_second: None,
            players: [Driver::default(); SLOTS],
            trails: [scenery::Trail::default(); SLOTS],
            cpu: false,
            extras: true,
            field: STANDARD,
            pace: Pace::default(),
            heat: 0,
            brains: [Brain::default(); SLOTS],
            course: 0,
            cup: false,
            total: [0; SLOTS],
            wins: [0; 2],
            traps: [Trap::default(); 8],
            map: 0,
            clock: 0.,
            elapsed: 0.,
            countdown: 0.,
            hold: 0.,
            winner: None,
            first_finish: 0.,
            started: false,
            paw_clock: -1.,
            train: Default::default(),
            morning: Default::default(),
            paw_release: -1.,
            paw_lap: -1,
            returning: false,
            deflected: [-9.; playthings::COUNT],
            bridge_clock: -1.,
            bridge_lap: -1,
            paused: Phase::Run,
            pause_choice: 0,
            result_choice: 0,
            leader: 0,
            prev: [Input::default(); 2],
            focus: 0.,
        }
    }
}
impl Race {
    // The championship keeps the same four toys across all five courses.
    pub fn active(&self) -> usize {
        if !self.extras {
            2
        } else if self.course == 0 && !self.cup {
            self.field.clamp(STANDARD, SLOTS)
        } else {
            4
        }
    }
    fn grid_size(&mut self, forward: bool) {
        if self.course != 0 || self.cup {
            self.extras = !self.extras;
            return;
        }
        let menu = [STANDARD, 2, SLOTS, 12];
        let index = menu
            .iter()
            .position(|&n| n == self.active())
            .unwrap_or_default();
        let size = menu[(index + if forward { 1 } else { 3 }) % 4];
        self.extras = size != 2;
        if self.extras {
            self.field = size;
        }
    }
    // Plan the frame from each seat separately. The renderer dissolves
    // chassis under the lens. Only sustained drafting warrants lifting it.
    pub fn chase_room(&self, i: usize) -> f32 {
        let r = self;
        let w = self.track();
        let p = self.players[i];
        let base = w.route(p.d, p.x, p.shortcut);
        0.58 * r.players[..r.active()]
            .iter()
            .enumerate()
            .filter(|(j, _)| *j != i)
            .map(|(_, q)| {
                let separation = base.at - w.route(q.d, q.x, q.shortcut).at;
                let rear = separation.dot(base.forward);
                band(rear, 0.82, 7.44, 2.526)
                    * (1. - smooth(separation.dot(base.right).abs() / 3.04))
            })
            .fold(0., f32::max)
    }
    /// A fresh press on the last visible count arms one burst for green.
    /// Use the same threshold for the prompt and the input queue.
    pub fn launch_window(&self) -> bool {
        self.stage == Phase::Grid && self.countdown <= 1.
    }
    pub fn looking_back(&self, view: usize) -> bool {
        matches!(self.stage, Phase::Grid | Phase::Run)
            && view < self.humans()
            && self.prev[view].rear
    }
    pub fn seated(&self, view: usize) -> bool {
        if self.stage == Phase::Bench {
            view == 0 && self.bench.inside
        } else {
            matches!(self.stage, Phase::Grid | Phase::Run | Phase::Pause)
                && view < self.humans()
                && self.onboard[view]
                && !self.looking_back(view)
        }
    }
    /// A tag at the edge of a forward view for a human just outside the windscreen.
    /// Return the other seat's side, relative height and opacity.
    pub fn alongside(&self, i: usize) -> Option<(f32, f32, f32)> {
        if self.stage != Phase::Run || self.humans() != 2 || !self.seated(i) {
            return None;
        }
        let p = self.players[i];
        let q = self.players[1 - i];
        if p.finish.is_some()
            || q.finish.is_some()
            || p.route != q.route
            || p.shortcut != q.shortcut
        {
            return None;
        }
        let x = q.x - p.x;
        let delta = q.d - p.d;
        let scale = if self.course == 3 { 1.38 } else { 1. };
        let visibility = band(delta / scale, -4.1, 3.1, 1.46)
            * smooth((x.abs() - 0.44) / 0.82)
            * (1. - smooth((x.abs() / scale - 4.1) / 2.86));
        let height = q.rise(self.track()) - p.rise(self.track());
        (visibility > 0.01).then_some((x.signum(), height, visibility))
    }
    pub fn cockpit(&self, view: usize) -> bool {
        self.seated(view) && (self.stage == Phase::Bench || self.course < 3)
    }
    pub fn humans(&self) -> usize {
        if self.cpu { 1 } else { 2 }
    }
    pub fn track(&self) -> &'static Track {
        &TRACKS[self.course]
    }
    pub fn distance(&self) -> f32 {
        self.track().length * self.laps() as f32
    }
    pub fn laps(&self) -> usize {
        if self.cup { 1 } else { 2 }
    }
    pub fn more(&self) -> bool {
        self.cup && self.course < 4
    }
    pub fn pause(&mut self) {
        if matches!(self.stage, Phase::Grid | Phase::Run) {
            self.paused = self.stage;
            self.stage = Phase::Pause;
            self.pause_choice = 0;
        }
    }
    fn pick(&mut self, seat: usize, toy: usize) {
        let prior = self.kit[seat];
        let saved = &mut self.setups[seat];
        saved[prior.toy] = Some((prior.trick as u8, prior.gear as u8, prior.firm));
        let mut next = Kit::new(toy);
        next.auto = prior.auto;
        if let Some((trick, gear, firm)) = saved[toy] {
            next.firm = firm;
            next.trick = usize::from(trick);
            next.gear = usize::from(gear);
        }
        self.kit[seat] = next;
        self.players[seat].say = 0.;
    }
    fn box_again(&mut self) {
        if let Some(second) = self.saved_second.take() {
            self.kit[1] = second;
        }
        self.onboard = [false; 2];
        self.stage = Phase::Box;
        self.cpu = false;
        self.focus = 0.;
        for p in &mut self.players {
            p.say = 0.;
        }
        for k in &mut self.kit {
            k.ready = false
        }
    }
    fn new_map(&mut self) {
        self.stage = Phase::Map;
        self.focus = 0.;
        self.course = if self.map >= 5 { 0 } else { self.map };
        self.cup = self.map == 5;
    }
    pub fn start(&mut self, reset: bool) {
        if reset {
            self.total = [0; SLOTS];
            self.heat = self.heat.wrapping_add(1);
        }
        self.players.fill(Driver::default());
        self.brains.fill(Brain::default());
        let mut used = [false; 6];
        let field = self.active();
        let seats = self.humans();
        let deck = drivers::shuffle(self.heat);
        for i in 0..field {
            // A restart repeats the same grid and opening decisions. A rematch
            // changes both. Each House Cup entrant keeps one body and score.
            if reset && i >= seats {
                if field >= STANDARD && (2..2 + deck.len()).contains(&i) {
                    self.kit[i] = Kit::guest(deck[i - 2]);
                } else {
                    let mut t = (i * 2 + self.course + 1) % 6;
                    while used[t] {
                        t = (t + 1) % 6
                    }
                    self.kit[i] = Kit {
                        auto: false,
                        ..Kit::new(t)
                    };
                }
            }
            if !self.kit[i].guest {
                used[self.kit[i].toy] = true;
            }
            self.brains[i] = Brain::start(self.heat, i, self.kit[i]);
            let (d, x, place) = if field >= STANDARD {
                match i {
                    0 | 1 => (-6.92, [-2.34, 2.34][i], 4 + i),
                    2..=4 => (-2.37, [-4.68, 0., 4.68][i - 2], i - 1),
                    _ => {
                        let j = i - 5;
                        let row = j / 3;
                        let x = [-4.68, 0., 4.68][j % 3] + if row % 2 == 1 { 0.72 } else { 0. };
                        (-11.47 - 4.55 * row as f32, x, i + 1)
                    }
                }
            } else {
                (
                    if i < 2 { -2.9 } else { -8.45 },
                    [-2.34, 2.34, -2.62, 2.62][i],
                    i + 1,
                )
            };
            self.trails[i] = scenery::Trail::default();
            self.players[i] = Driver {
                d,
                x,
                place,
                fuel: 1.,
                padded: self.kit[i].gear == 1,
                ..Driver::default()
            };
            self.players[i].repose(&TRACKS[self.course], self.kit[i]);
        }
        self.traps = [Trap::default(); 8];
        self.paw_clock = -1.;
        self.train = Default::default();
        self.morning = Default::default();
        self.paw_release = -1.;
        self.paw_lap = -1;
        self.returning = false;
        self.deflected.fill(-9.);
        self.bridge_clock = -1.;
        self.bridge_lap = -1;
        self.stage = Phase::Grid;
        self.elapsed = 0.;
        self.first_finish = 0.;
        self.countdown = 3.12;
        self.winner = None;
        self.hold = 0.;
        self.focus = 0.;
        self.started = false;
    }
    pub fn tick(&mut self, input: [Input; 2]) {
        if self.stage != Phase::Pause {
            self.clock += STEP;
            self.focus += STEP;
        }
        let edge = [input[0].edge(self.prev[0]), input[1].edge(self.prev[1])];
        self.prev = input;
        if self.radio.open {
            self.radio.tick(edge);
            return;
        }
        let go = edge.iter().any(|a| a.a);
        let back = edge.iter().any(|a| a.b);
        let menu = edge.iter().any(|a| a.pause);
        let dir = |x: f32, y: f32| if x != 0. { x as i32 } else { -(y as i32) };
        let shift = edge.iter().map(|a| dir(a.x, a.y)).sum::<i32>().signum();
        let choice = |k: usize, n: i32| (k as i32 + shift).rem_euclid(n) as usize;
        match self.stage {
            Phase::Bench => {
                let i = self.bench.owner;
                if back || menu {
                    self.stage = Phase::Box;
                    self.focus = 0.;
                } else {
                    let step = i32::from(edge[i].gear) - i32::from(edge[i].assist);
                    if step != 0 {
                        let toy = (self.kit[i].toy as i32 + step).rem_euclid(6);
                        self.pick(i, toy as usize);
                        self.bench.change_car();
                    }
                    if edge[i].springs {
                        self.kit[i].firm = !self.kit[i].firm;
                    }
                    self.bench.firm = self.kit[i].firm;
                    self.bench.tick(self.kit[i].toy, input[i], edge[i]);
                }
            }
            Phase::Box => {
                if menu {
                    self.radio.open();
                    return;
                }
                if let Some(i) = edge.iter().position(|k| k.inspect) {
                    self.bench = Bench::open(i);
                    self.bench.firm = self.kit[i].firm;
                    self.stage = Phase::Bench;
                    self.focus = 0.;
                    return;
                }
                if edge[0].solo && !self.kit[1].ready {
                    self.saved_second = Some(self.kit[1]);
                    self.cpu = true;
                    self.kit[0].ready = true;
                    self.kit[1].ready = true;
                    self.new_map();
                    return;
                }
                for (i, key) in edge.into_iter().enumerate() {
                    decay(&mut self.players[i].say);
                    let p = &mut self.kit[i];
                    if key.b {
                        p.ready = false;
                        continue;
                    }
                    if p.ready {
                        continue;
                    }
                    if key.x != 0. || key.y != 0. {
                        let col = (p.toy as i32 % 3 + key.x as i32).rem_euclid(3);
                        let row = (p.toy as i32 / 3 - key.y as i32).rem_euclid(2);
                        let toy = (col + row * 3) as usize;
                        self.pick(i, toy);
                    }
                    let p = &mut self.kit[i];
                    if key.setup {
                        p.trick = (p.trick + 1) % 3
                    }
                    if key.gear {
                        p.gear = (p.gear + 1) % 3
                    }
                    if key.assist {
                        p.auto = !p.auto
                    }
                    // Explain just the setting this driver touched. The
                    // other half of the tray keeps showing its own hint.
                    if key.springs {
                        p.firm = !p.firm;
                    }
                    if key.setup || key.gear || key.assist || key.springs {
                        let hint = if key.springs {
                            if p.firm {
                                "Firm springs. Less body roll."
                            } else {
                                "Stock springs. Softer ride."
                            }
                        } else if key.assist {
                            if p.auto {
                                "We do the pedals. You steer."
                            } else {
                                "You control gas and brake."
                            }
                        } else if key.gear {
                            [
                                "Grip through tight turns.",
                                "Take softer hits.",
                                "Your boost lasts longer.",
                            ][p.gear]
                        } else {
                            match p.trick {
                                0 => "Pull closer to the car ahead.",
                                1 if p.toy == 5 => "Leave a trail of mustard.",
                                1 => "Drop marbles behind you.",
                                _ => "Block the next hit.",
                            }
                        };
                        self.players[i].toast = hint;
                        self.players[i].say = 3.36;
                    }
                    if key.a {
                        p.ready = true
                    }
                }
                if self.kit[0].ready && self.kit[1].ready {
                    self.new_map();
                }
            }
            Phase::Map => {
                if back {
                    self.box_again();
                    return;
                }
                if edge.iter().any(|a| a.gear) {
                    self.grid_size(true);
                } else if self.course == 0 && !self.cup && edge.iter().any(|a| a.assist) {
                    self.grid_size(false);
                }
                if self.extras && edge.iter().any(|a| a.setup) {
                    self.pace = self.pace.next();
                }
                if shift != 0 {
                    self.map = choice(self.map, 6);
                    self.new_map()
                }
                if go || menu {
                    self.start(true)
                }
            }
            Phase::Pause => {
                self.pause_choice = choice(self.pause_choice, 5);
                if menu || back {
                    self.stage = self.paused;
                } else if go {
                    match self.pause_choice {
                        0 => self.stage = self.paused,
                        1 => self.start(false),
                        2 => self.new_map(),
                        3 => self.radio.open(),
                        _ => self.box_again(),
                    }
                }
            }
            Phase::Results => {
                self.hold += STEP;
                if self.hold < 0.45 {
                    return;
                }
                self.result_choice = choice(self.result_choice, 3);
                if back {
                    self.box_again();
                    return;
                }
                if go || menu {
                    match self.result_choice {
                        0 if self.more() => {
                            self.course += 1;
                            self.start(false)
                        }
                        0 => {
                            if self.cup {
                                self.course = 0
                            }
                            self.start(true)
                        }
                        1 => self.new_map(),
                        _ => self.box_again(),
                    }
                }
            }
            Phase::Grid | Phase::Run => {
                if menu {
                    self.pause();
                    return;
                }
                for i in 0..self.humans() {
                    if edge[i].view || edge[i].gear {
                        self.onboard[i] = !self.onboard[i];
                    }
                    if edge[i].lights || edge[i].solo {
                        self.players[i].lights = !self.players[i].lights;
                    }
                    if edge[i].assist {
                        self.kit[i].auto = !self.kit[i].auto;
                        self.players[i].message(if self.kit[i].auto {
                            "Auto drive"
                        } else {
                            "Manual gas"
                        });
                    }
                }
                if self.stage == Phase::Grid {
                    for i in 0..self.humans() {
                        if self.launch_window() && edge[i].a {
                            self.players[i].ask_timer = 0.16;
                        }
                    }
                    let humans = self.humans();
                    for i in 0..self.active() {
                        let p = &mut self.players[i];
                        if self.course < 3 {
                            let trigger = if i < humans { Some(input[i].gas) } else { None };
                            p.stage_motor(self.kit[i], i, self.heat, self.countdown, trigger);
                            if i >= humans {
                                self.brains[i].pad.gas = p.power.pedal;
                            }
                        }
                        p.set_down(
                            &TRACKS[self.course],
                            self.kit[i],
                            Road {
                                rack: -input.get(i).map_or(0., |k| k.x),
                                lights: p.lights,
                                braking: 0.57,
                                ..Road::default()
                            },
                        );
                    }
                    self.countdown -= STEP;
                    if self.countdown <= 0. {
                        self.stage = Phase::Run;
                        self.started = true;
                    }
                    return;
                }
                self.drive(input, edge);
            }
        }
    }
}
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub enum Guide {
    Snooze,
    RewindLeft,
    RewindRight,
    Cat,
    Inside,
    Cleared,
    Moon,
    Train,
    Release,
    Ruler,
    Open,
}
/// Times for the kitten's wind-up, swat and recovery. The moving paw, its
/// contact zone and the warning all read this same clock.
pub const PAW_STROKE: f32 = 10.51;
pub fn paw_edge(extent: f32) -> f32 {
    13.35 - PAW_STROKE * extent
}
pub fn reach(clock: f32) -> f32 {
    if clock < 0. {
        return 0.;
    }
    smooth((clock - 0.56) / 0.187) * (1. - smooth((clock - 1.09) / 0.427))
}
pub fn fold(clock: f32) -> f32 {
    smooth((clock - 0.467) / 0.358) * (1. - smooth((clock - 4.9) / 0.73))
}

impl Race {
    /// One swipe per lap. After a contact or a narrow escape, retract from
    /// the actual contact position so the paw never follows a car into its
    /// camera. Both panes and both drivers sample the same motion.
    pub fn paw_reach(&self) -> f32 {
        if self.paw_release < 0. {
            return reach(self.paw_clock);
        }
        let dt = self.paw_clock - self.paw_release;
        reach(self.paw_release) * (1. - smooth(dt / 0.108))
    }
    pub fn paw_warning(&self, p: Driver) -> bool {
        let s = self.track().wrap(p.d);
        self.course == 0
            && !self.morning.asleep()
            && p.x > 0.
            && s < self.track().paw + 1.
            && s > self.track().paw - 39.
            && ((self.paw_release < 0. && self.paw_clock < 1.17)
                || self.paw_lap < (p.d / self.track().length) as i32)
    }
    /// The two people have their own score even when a guest wins the race.
    pub fn shared_finish(&self) -> bool {
        self.stage == Phase::Results && self.humans() == 2 && !self.cup
    }
    pub fn duel_winner(&self) -> Option<usize> {
        if self.humans() != 2 {
            return None;
        }
        match (self.players[0].finish, self.players[1].finish) {
            (Some(a), Some(b)) if (a - b).abs() >= 0.0005 => Some(usize::from(b < a)),
            (Some(_), None) => Some(0),
            (None, Some(_)) => Some(1),
            _ => None,
        }
    }
    /// A tapered gap remains at the inside of the cat lane. The sign
    /// stays ahead of the fastest car long enough to make one steering input.
    pub fn guide(&self, i: usize) -> Option<Guide> {
        let w = self.track();
        let p = self.players[i];
        if w.id != 0 || p.finish.is_some() {
            return None;
        }
        let s = w.wrap(p.d);
        if p.d >= w.length && self.ringing() && (SNOOZE[0] - 57.0..SNOOZE[0]).contains(&s) {
            return Some(Guide::Snooze);
        }
        if (REWIND - 54.0..REWIND).contains(&s) {
            return Some(if p.d < w.length {
                Guide::RewindLeft
            } else {
                Guide::RewindRight
            });
        }
        if p.pad_flash > 0. && (s - w.paw).abs() < 27. {
            return Some(Guide::Cleared);
        }
        if self.paw_warning(p) && s < w.paw - 1.6 {
            return Some(if p.x <= 2.56 {
                Guide::Inside
            } else {
                Guide::Cat
            });
        }
        if (MOON[0] - 51.0..MOON[0]).contains(&s) {
            return Some(Guide::Moon);
        }
        if self.station_warning(&p) && s < railway::commit(w) {
            return Some(Guide::Train);
        }
        let entry = w.cut_limits().0;
        if s > entry - 51. && s < entry {
            let lap = (p.d / w.length).floor() as i32;
            if self.bridge_lap < lap {
                return Some(if self.sorted()[0] == i {
                    Guide::Release
                } else {
                    Guide::Ruler
                });
            }
            if self.bridge_lap == lap && self.leader != i {
                if self.crossing(p) {
                    return Some(Guide::Open);
                }
                if self.bridge_clock <= 0.48 {
                    return Some(Guide::Ruler);
                }
            }
        }
        None
    }
    pub fn crossing(&self, p: Driver) -> bool {
        let w = self.track();
        self.course == 0
            && self.bridge_clock > 0.48
            && self.bridge_clock < 4.88
            && self.bridge_lap == (p.d / w.length).floor() as i32
    }
    pub fn cup_final(&self) -> bool {
        self.stage == Phase::Results && self.cup && !self.more()
    }
    pub fn room_points(&self, seat: usize) -> u16 {
        let p = &self.players[seat];
        if p.finish.is_none() {
            0
        } else {
            [5, 3, 2, 1]
                .get(p.place.wrapping_sub(1))
                .copied()
                .unwrap_or(0)
        }
    }
    pub fn results_order(&self) -> [usize; SLOTS] {
        let mut order = self.sorted();
        if self.cup {
            order[..self.active()].sort_by_key(|&j| std::cmp::Reverse(self.total[j]));
        }
        order
    }
    /// Ties share the position. The last lap never breaks a points tie.
    pub fn result_rank(&self, seat: usize) -> usize {
        if self.cup {
            1 + self.total[..self.active()]
                .iter()
                .filter(|&&other| other > self.total[seat])
                .count()
        } else {
            self.players[seat].place
        }
    }
    pub fn headline_rank(&self, seat: usize) -> usize {
        if self.cup_final() {
            self.result_rank(seat)
        } else {
            self.players[seat].place
        }
    }
    pub fn result_title(&self, seat: usize) -> &'static str {
        let rank = self.headline_rank(seat);
        if self.cup_final() {
            let tied = (0..self.active()).any(|j| seat != j && self.total[j] == self.total[seat]);
            if tied {
                ["Shared cup!", "Joint 2nd", "Joint 3rd", "Joint 4th"][rank - 1]
            } else {
                ["Cup winner!", "2nd overall", "3rd overall", "4th overall"][rank - 1]
            }
        } else if self.players[seat].finish.is_none() {
            "Time's up!"
        } else if self.cup {
            [
                "Room win!",
                "2nd this room",
                "3rd this room",
                "4th this room",
            ][rank - 1]
        } else {
            [
                "You won!",
                "Second!",
                "Third!",
                "Fourth!",
                "Fifth!",
                "Sixth!",
                "Seventh!",
                "Eighth!",
                "Ninth!",
                "Tenth!",
                "11th place",
                "12th place",
                "13th place",
                "14th place",
                "15th place",
                "16th place",
                "17th place",
                "18th place",
                "19th place",
                "20th place",
            ][rank - 1]
        }
    }
    pub fn sorted(&self) -> [usize; SLOTS] {
        let mut ids: [usize; SLOTS] = std::array::from_fn(|i| i);
        let place = |i: usize| {
            let p = self.players[i];
            if i >= self.active() {
                return f32::INFINITY;
            }
            p.finish.unwrap_or(4096. - p.d)
        };
        ids.sort_by(|a, b| place(*a).total_cmp(&place(*b)));
        ids
    }
    // Offline probes can invite a controller to try a human slot without
    // changing the human's saved kit. Real CPUs retain their state each tick.
    pub fn bot(&self, i: usize) -> Input {
        drivers::pilot(self, i)
    }
    fn trick(&mut self, i: usize) {
        let kit = self.kit[i];
        let p = self.players[i];
        if p.trick_cd > 0. || p.finish.is_some() {
            return;
        }
        let w = self.track();
        let close = (0..self.active())
            .filter(|&j| {
                j != i
                    && self.players[j].finish.is_none()
                    && self.players[j].shortcut == p.shortcut
                    && (self.players[j].route == p.route
                        || self.players[j].route == 0
                        || p.route == 0)
                    && self.players[j].d > p.d
                    && self.players[j].d < p.d + 70.
            })
            .min_by(|&j, &k| self.players[j].d.total_cmp(&self.players[k].d));
        let car = &mut self.players[i];
        car.trick_cd = if p.tow > 0.57 { 4.9 } else { 6.5 };
        match kit.trick {
            0 => {
                if let Some(target) = close {
                    car.magnet = REEL_TIME;
                    car.magnet_target = target;
                    car.charge(0.076);
                    car.message("Reel them in!");
                    let other = &mut self.players[target];
                    if other.shield <= 0. && other.immunity <= 0. {
                        other.speed *= 0.932;
                        other.dazzle = 0.52;
                        other.immunity = 0.572;
                        other.message("Magnet!");
                    }
                } else {
                    // No one ahead. Show why the magnet did not fire, and leave it ready.
                    car.trick_cd = 0.;
                    car.empty_magnet += 1;
                    car.message("Need a target")
                }
            }
            1 => {
                let index = self
                    .traps
                    .iter()
                    .enumerate()
                    .min_by(|a, b| a.1.life.total_cmp(&b.1.life))
                    .unwrap()
                    .0;
                let altitude = if w.id == 3 {
                    p.rise(w)
                } else {
                    w.ramp(w.wrap(p.d - 2.67), p.x)
                };
                self.traps[index] = Trap {
                    altitude,
                    shortcut: p.shortcut,
                    d: p.d - 2.67,
                    x: p.x,
                    life: 5.72,
                    arm: 0.255,
                    yellow: kit.mustard(),
                    owner: i,
                };
                car.message(if kit.mustard() {
                    "Mustard!"
                } else {
                    "Marbles!"
                });
            }
            _ => {
                car.shield = 3.92;
                car.message("Bubble!")
            }
        }
    }
    fn drive(&mut self, input: [Input; 2], edges: [Input; 2]) {
        let w = self.track();
        let n = self.active();
        let humans = self.humans();
        let old = self.players;
        let limit = self.distance();
        self.elapsed += STEP;
        if self.paw_clock >= 0. {
            self.paw_clock += STEP
        }
        if self.bridge_clock >= 0. {
            self.bridge_clock += STEP;
        }
        for trap in &mut self.traps {
            trap.life = (trap.life - STEP).max(0.);
            trap.arm = (trap.arm - STEP).max(0.);
        }
        let lead = (0..n)
            .map(|i| old[i].d.min(limit))
            .fold(f32::NEG_INFINITY, f32::max);
        if self.course == 0 && lead > 0. && lead <= limit {
            let lap = (lead / w.length).floor() as i32;
            let s = w.wrap(lead);
            if lap > self.paw_lap && !self.morning.asleep() && s > w.paw - 23.4 {
                self.paw_lap = lap;
                self.paw_clock = 0.;
                self.paw_release = -1.;
            }
            if lap > self.bridge_lap && s > w.bridge {
                self.bridge_lap = lap;
                self.bridge_clock = 0.;
                self.leader = self.sorted()[0];
            }
        }
        self.train.tick(lead, w);
        self.turn_page(lead);
        let toys = self.course_toys();
        let mut deflect = 0;
        let mut brains = self.brains;
        let controls: [(Input, Input); SLOTS] = std::array::from_fn(|i| {
            if i < humans {
                (input[i], edges[i])
            } else if i < n {
                brains[i].drive(self, i)
            } else {
                (Input::default(), Input::default())
            }
        });
        self.brains = brains;
        for (i, &(_, edge)) in controls[..n].iter().enumerate() {
            if edge.b {
                self.trick(i)
            }
        }
        // Freeze the extent for this tick so two simultaneous contacts are fair.
        let extent = self.paw_reach();
        let swiping = self.paw_release < 0.;
        let mut roads = [Road::default(); SLOTS];
        for i in 0..n {
            let (a, tap) = controls[i];
            let shortcut = self.crossing(old[i]) && self.leader != i;
            let kit = self.kit[i];
            let p = &mut self.players[i];
            let mut draft = 0_f32;
            for (j, other) in old[..n].iter().enumerate() {
                if i == j || other.finish.is_some() || other.shortcut != p.shortcut {
                    continue;
                }
                let dist = other.d - p.d;
                if dist > 1.3
                    && dist < 19.2
                    && other.route == p.route
                    && (other.rise(w) - p.rise(w)).abs() < 1.45
                {
                    draft = draft.max(
                        smooth(1. - (p.x - other.x).abs() * 0.25) * smooth((19.2 - dist) * 0.128),
                    );
                }
            }
            p.draft += (draft - p.draft) * STEP * 5.9;
            let gap = (lead - p.d).max(0.);
            // The tow is a smooth recovery if you're more than a car
            // length back. At close range the slipstream above takes over.
            // Neither changes the leader's speed or the driver's position.
            p.tow += (smooth((gap - 3.) / 28.) - p.tow) * STEP * 2.58;
            // Keep a little of the tow when a long split puts the other
            // lane outside the slipstream. End it before the overtake.
            p.recovery = if kit.auto && w.id < 3 {
                (p.recovery - STEP * 0.036)
                    .max(smooth((gap - 18.) / 13.))
                    .min(smooth((gap - 2.99) / 3.14))
            } else {
                0.
            };
            if self.trails[i].tick(p, w, kit, a) {
                roads[i].braking = 1.;
                continue;
            }
            roads[i] = advance(p, w, kit, a, tap, shortcut);
            if p.finish.is_some() {
                continue;
            }
            if p.d >= limit {
                let time = self.elapsed
                    - STEP * ((p.d - limit) / (p.d - old[i].d).max(0.001)).clamp(0., 1.);
                p.finish = Some(time);
                p.burn = false;
                p.message("Across the line!");
                if self.first_finish == 0. {
                    self.first_finish = time;
                }
                continue;
            }
            if p.d >= w.length && old[i].d < w.length {
                p.last_lap = self.elapsed;
                p.contacted = 0;
                p.gold = false;
                p.trip.checked = false;
                p.trip.vaulted = false;
                p.trip.choice = 0;
                p.message("Final lap!");
                p.charge(0.096)
            }
            let s = w.wrap(p.d);
            if w.id == 0 && p.route > 0 && self.paw_lap == (p.d / w.length).floor() as i32 {
                // The innermost tape is always passable. The edge of the
                // moving paw and the collision boundary travel together.
                let near = swiping && p.x > paw_edge(extent) && (s - w.paw).abs() < 3.68;
                if near {
                    self.paw_release = self.paw_clock;
                    // A soft paw bats a car sideways, it cannot pin it to
                    // the ruler. Spend the whole impulse only in open space.
                    let room = p.side_room(w, kit, -1., 4.5);
                    let swat = (2. * 9.6 * (room - 0.32).max(0.)).sqrt();
                    if p.bump(-swat, 1.12 * kit.setup().armour()) {
                        p.struck = Impact::Paw;
                        p.message("Swatted!");
                    }
                } else if swiping && s >= w.paw + 0.5 {
                    self.paw_release = self.paw_clock;
                    if p.x <= 2.86 && extent > 0.12 {
                        p.pad_flash = 0.86;
                        p.charge(0.18);
                        p.message("Slipped past!");
                    }
                }
            }
            if self.morning.asleep() && p.route > 0 && old[i].route == 0 && s < w.merge {
                p.message("Cat asleep!");
            }
            self.morning
                .press(w, i, p, old[i].d, self.elapsed, self.paw_lap >= 1);
            self.train.interact(p, kit, w);
            deflect |= playthings::interact(&toys, p, kit, w, w.wrap(old[i].d));
            if p.immunity <= 0. {
                for trap in &mut self.traps {
                    if trap.life > 0.
                        && trap.arm <= 0.
                        && trap.owner != i
                        && (p.rise(w) - trap.altitude).abs() < 1.14
                        && p.shortcut == trap.shortcut
                        && (p.d - trap.d).abs() < if trap.yellow { 2.83 } else { 1.89 }
                        && (p.x - trap.x).abs()
                            < if kit.setup().style == handling::Style::Red {
                                1.48
                            } else {
                                1.947
                            }
                    {
                        trap.life = 0.;
                        if p.bump(
                            if p.x > trap.x { 12. } else { -12. },
                            0.843 * kit.setup().armour(),
                        ) {
                            p.struck = if trap.yellow {
                                Impact::Mustard
                            } else {
                                Impact::Marbles
                            };
                            p.message(if trap.yellow {
                                "Slippery!"
                            } else {
                                "Oh, marbles!"
                            })
                        }
                    }
                }
            }
        }
        if deflect != 0 {
            for (j, at) in self.deflected.iter_mut().enumerate() {
                if deflect & (1 << j) != 0 {
                    *at = self.elapsed;
                }
            }
        }
        self.contacts();
        for (i, road) in roads[..n].iter().enumerate() {
            let kit = self.kit[i];
            let p = &mut self.players[i];
            p.approach_ramp(w);
            p.follow(&old[i], w.bend(p.d + 5.));
            p.set_down(
                w,
                kit,
                Road {
                    speed: p.speed,
                    ..*road
                },
            );
        }
        let order = self.sorted();
        for (rank, i) in order[..n].iter().copied().enumerate() {
            self.players[i].place = rank + 1;
        }
        if self.winner.is_none() && self.players[order[0]].finish.is_some() {
            self.winner = Some(order[0]);
        }
        let finished = self.players[..n].iter().all(|p| p.finish.is_some());
        if self.winner.is_some() {
            let both = self.players[..2].iter().all(|p| p.finish.is_some());
            let remaining = self.elapsed - self.first_finish;
            let approaching = self.players[..humans].iter().any(|p| {
                p.finish.is_none()
                    && limit - p.d < 376.
                    && (p.speed > 4. || p.contact.recent > 0. || limit - p.d < 85.)
            });
            if remaining > 0.859 && (finished || both && remaining > 6.5)
                || remaining > 19.
                    && !approaching
                    && self.players[..humans].iter().any(|p| p.finish.is_some())
                || remaining > 44. && !approaching
                || remaining > 57.
            {
                self.stage = Phase::Results;
                self.hold = 0.;
                self.focus = 0.;
                self.result_choice = 0;
                for i in 0..n {
                    self.total[i] = self.total[i].saturating_add(self.room_points(i));
                }
                if let Some(first) = self.duel_winner() {
                    self.wins[first] = self.wins[first].saturating_add(1);
                }
            }
        }
    }
    fn contacts(&mut self) {
        let n = self.active();
        let w = self.track();
        let body = self.kit.map(Kit::footprint);
        // Sweep alternating directions so a row of three doesn't squeeze
        // through a fourth at a fence. Only the first impact can deal a tap.
        const SWEEPS: usize = 6;
        for pass in 0..if n > 2 { SWEEPS } else { 1 } {
            let mut touched = false;
            for a_idx in 0..n {
                for b_idx in a_idx + 1..n {
                    let (i, j) = if pass % 2 == 0 {
                        (a_idx, b_idx)
                    } else {
                        (n - 1 - b_idx, n - 1 - a_idx)
                    };
                    let (a, b) = self.players.split_at_mut(j);
                    let (p, q) = (&mut a[i], &mut b[0]);
                    if p.finish.is_some()
                        || q.finish.is_some()
                        || p.contact.retracing
                        || q.contact.retracing
                        || p.route != q.route
                        || p.shortcut != q.shortcut
                        || (p.rise(w) - q.rise(w)).abs() > 1.14
                    {
                        continue;
                    }
                    let dist = (p.d - q.d).abs();

                    let reach = if w.id >= 3 {
                        2.684
                    } else if p.d > q.d {
                        body[i][2] + body[j][1]
                    } else {
                        body[i][1] + body[j][2]
                    };
                    // Only the narrow nose and tail meet at the corners.
                    let corner = 0.112 * smooth((dist - reach + 0.525) / 0.525);
                    let width = if w.id < 3 {
                        body[i][0] + body[j][0] - corner
                    } else {
                        1.616
                    };
                    if dist >= reach || (p.x - q.x).abs() >= width {
                        continue;
                    }
                    let on_p = self.kit[i].setup().style == handling::Style::Dodgem;
                    let rubber = on_p || self.kit[j].setup().style == handling::Style::Dodgem;
                    let sign = if p.x > q.x { 1. } else { -1. };
                    let push = width - (p.x - q.x).abs();
                    touched = true;
                    let room_p = p.side_room(w, self.kit[i], sign, push);
                    let room_q = q.side_room(w, self.kit[j], -sign, push);
                    let wedged = room_p + room_q + 0.001 < push;
                    // When a row is wider than the whole lane, the middle
                    // cars still look free to move. Don't keep squeezing
                    // the same pair between both fences. Fall into single
                    // file using the same speed response as a rear tap.
                    let crowded = pass + 1 == SWEEPS && push > 0.079;
                    let rear = (dist > 1.877 && push > 0.29) || wedged || crowded;
                    if rubber && pass == 0 {
                        let approach = if !rear {
                            (q.dx - p.dx) * sign
                        } else if p.d < q.d {
                            p.speed - q.speed
                        } else {
                            q.speed - p.speed
                        };
                        let skirt = if on_p { &mut p.skirt } else { &mut q.skirt };
                        skirt.compress(self.elapsed, approach);
                    }
                    if rear {
                        let (back, front) = if p.d < q.d { (p, q) } else { (q, p) };
                        let thrust = (back.speed - front.speed).max(0.);
                        // The pair loop is ordered by seat, but the impulse points
                        // away from the striking nose. A centred hit has no side kick.
                        let shove = ((front.x - back.x) / 0.38).clamp(-1., 1.);
                        if pass == 0
                            && back.burn
                            && thrust > (if n > 4 { 4.96 } else { 3.1 })
                            && front.bump(11. * shove, if rubber { 0.405 } else { 0.62 })
                        {
                            front.message("Rear bump!");
                            back.charge(0.045);
                        }
                        // Separate along the track by relative velocity. This both
                        // resolves an impact on the very tick of the tap and leaves
                        // room for the back car to resume throttle at the next tick.
                        // Never move either car back through a pickup or a gate.
                        let free =
                            ((reach - dist) * 13.2 + (thrust - 2.).max(0.) * 0.154).min(9.86);
                        let impulse = (back.speed - front.speed + free).max(0.);
                        front.speed = (front.speed + impulse * 0.386).min(MAX_SPEED);
                        back.speed = (back.speed - impulse * 0.614)
                            .min(front.speed - free)
                            .max(0.);
                    } else {
                        // Send the unresolved half to the car with room to move.
                        let first = (push * 0.5).max(push - room_q).min(room_p);
                        p.x += sign * first;
                        q.x -= sign * (push - first).min(room_q);
                        let impact = (q.dx - p.dx) * sign;
                        let p_hits = p.dx.abs() + p.burn as u8 as f32 * 3.
                            > q.dx.abs() + q.burn as u8 as f32 * 3.;
                        if impact > 0. {
                            // A fairground rubber skirt returns some sideways energy.
                            // The drag still costs speed and cannot charge a second shove.
                            let k = if rubber { 0.706 } else { 0.47 };
                            p.dx += sign * impact * k;
                            q.dx -= sign * impact * k;
                            if rubber && pass == 0 {
                                let loss = (impact * 0.055).min(1.13);
                                p.speed = (p.speed - loss).max(0.);
                                q.speed = (q.speed - loss).max(0.);
                            }
                        }
                        if pass == 0 && impact > if n > 4 { 6.24 } else { 3.7 } {
                            let (hitter, victim, dir) =
                                if p_hits { (p, q, -sign) } else { (q, p, sign) };
                            let soft = self.kit[if p_hits { j } else { i }].setup().armour();
                            if victim.bump(
                                dir * 13. * soft.sqrt(),
                                soft * if hitter.burn { 0.65 } else { 0.319 },
                            ) {
                                hitter.charge(if n > 4 { 0.018 } else { 0.035 });
                                victim.message(if dir > 0. {
                                    "Bump on left"
                                } else {
                                    "Bump on right"
                                });
                                hitter.message("Nudge!");
                            }
                        }
                    }
                }
            }
            if !touched {
                break;
            }
        }
    }
}
fn decay(t: &mut f32) {
    *t = (*t - STEP).max(0.);
}
fn advance(p: &mut Driver, w: &Track, k: Kit, mut a: Input, tap: Input, can_cut: bool) -> Road {
    let prior = *p;
    let before = p.d;
    let s0 = w.wrap(before);
    let was_grounded = p.grounded();
    let dt = STEP;
    for t in [
        &mut p.stun,
        &mut p.immunity,
        &mut p.wall,
        &mut p.land,
        &mut p.trick_cd,
        &mut p.shield,
        &mut p.magnet,
        &mut p.pickup,
        &mut p.say,
        &mut p.grit,
        &mut p.skid,
        &mut p.dazzle,
        &mut p.pad_flash,
    ] {
        decay(t);
    }
    let finished = p.finish.is_some();
    if finished {
        a = Input::default()
    }
    let gas = if k.auto { 1. } else { a.gas.clamp(0., 1.) };
    let brake = a.brake.clamp(0., 1.);
    p.powering(k, tap.a, brake);
    if w.id >= 3 && p.burn && !prior.burn {
        p.speed = (p.speed + k.setup().kick).min(MAX_SPEED);
    }
    let bend = w.bend(p.d);
    let lean = p.springs.grip();
    let grip = if was_grounded {
        0.74 + 0.26 * lean
    } else {
        0.63
    };
    let car = k.setup();
    let old_dx = p.dx;
    // The two flight and water courses have different controls.
    if w.id >= 3 {
        let steering = if a.x.abs() < 0.125 {
            0.
        } else {
            a.x.signum() * ((a.x.abs() - 0.125) / 0.875).clamp(0., 1.)
        };
        p.steer += (steering - p.steer) * dt * car.steer;
        let guided = 3.71 * p.route as f32;
        let soft = if k.gear == 0 { 1.232 } else { 1. };
        let guide = if steering.abs() < 0.11 {
            ((guided - p.x) * 0.59).clamp(-1.996, 1.996)
        } else {
            0.
        };
        let slip = if k.auto { 0.51 } else { 1.32 };
        let target = p.steer * car.turn * car.swing(p.speed, brake) * (1. + brake * 0.27) + guide
            - bend * slip * p.speed.powi(2) * 0.059 / soft;
        if p.stun > 0. {
            p.dx *= 0.985;
        } else {
            p.dx += (target - p.dx) * dt * grip * soft * car.settle;
        }
        p.x += dt * p.dx * (p.speed * 0.354).min(1.);
    }
    let shoulder = if w.id < 3 {
        smooth((p.x.abs() - 8.15) / 6.8)
    } else {
        smooth((p.x.abs() - 5.4) / 0.76)
    };
    let outside = shoulder > 0.07;
    p.clean = if outside { 0. } else { (p.clean + dt).min(3.) };
    let dirt = car.dirt
        * if k.gear == 0 && !car.chunky() {
            0.55
        } else {
            1.
        };
    let rough = dirt * shoulder * if w.id < 3 { 3.15 } else { 3.59 };
    if outside && p.speed > 8. {
        p.grit = 0.134;
    }
    if w.id >= 3 && p.dx.abs() > 7.1 && (bend.abs() > 0.014 || brake > 0.1) && was_grounded {
        p.skid = 0.273;
    }
    let corner = bend.abs().min(0.06);
    let bonus = car.rhythm(p, brake, corner);
    let corner_speed =
        23.86 + car.trim + bonus - corner * car.corner - car.scrub * p.steer.abs() - rough;
    let powered = p.burn || p.magnet > 0.;
    let throttle = gas.max(if powered { 1. } else { 0. });
    let extra = if p.burn {
        car.thrust
    } else if p.magnet > 0. {
        6.81 + 1.71 * p.tow
    } else {
        0.
    };
    let pace_help = (p.tow * 5.86 + p.draft * car.slipstream() + p.recovery * 1.87).min(6.31);
    let rack;
    let distance;
    if w.id < 3 {
        p.escape(w, k, throttle, brake);
        // If the same turn is still held through an automatic recovery,
        // let go just long enough to clear the object. A fresh input wins.
        // Auto drive also recognises a stick held hard against its stop
        // across the entire rescue. Ease it off until the thumb moves again.
        if a.x * p.contact.pinned < 0.86 {
            p.contact.pinned = 0.;
        }
        if a.x.abs() < 0.25 || a.x * p.x < 0. || p.d > p.contact.return_to {
            p.contact.grace = 0.;
        }
        let input = if p.contact.pinned != 0. {
            0.
        } else {
            a.x.clamp(-1., 1.) * (1. - smooth(p.contact.grace / 0.28))
        };
        let turn = p.steer_car(w, k, input, brake, bend);
        // Auto uses the actual pedals to shed speed before a runoff.
        // Leave a clear floor to cross. A glancing tyre mark isn't a wall.
        let escape = if k.auto && p.grounded() {
            let going_out = (p.dx * p.x.signum()).max(0.);
            let beyond = smooth((p.x.abs() + 0.38 * going_out - 9.1) / 5.8);
            beyond * smooth((p.speed - 11.) / 10.)
        } else {
            0.
        };
        rack = turn.rack;
        distance = p.traction(
            w,
            k,
            tyres::Demand {
                gas: throttle * (1. - escape),
                brake: turn.brake.max(0.55 * escape),
                rough,
                tempo: bonus,
                bend: turn.curvature,
                rack,
            },
        );
    } else {
        let mut desired = (corner_speed + pace_help + extra) * throttle * (1. - brake);
        if p.stun > 0. {
            desired *= 0.498;
        }
        if finished {
            desired = 1.285;
        }
        let accel = (if p.burn { car.jet } else { car.pull(p.speed) }) * grip;
        let stop = if finished {
            15.21
        } else {
            car.brake_force(brake, throttle)
        };
        rack =
            -(p.steer * (1. - 0.167 * smooth((p.speed - 13.) / 17.)) + bend * 4.19).clamp(-1., 1.);
        p.speed =
            (p.speed + (desired - p.speed).clamp(-stop * dt, accel * dt)).clamp(0., MAX_SPEED);
        distance = p.speed * dt;
    }
    let mut rate = if w.id < 3 {
        1.
    } else {
        1. + (bend * p.x * 0.69).clamp(-0.116, 0.138)
    };
    if p.route != 0 {
        // The narrow line saves time while the wide one avoids the hazard.
        // Gold is earned in the air. No line silently fires a boost.
        rate *= match (w.id, p.route) {
            // The low express tube saves roughly three tenths. The loft
            // above it pays out charge instead, especially for a clean pair.
            (0, 1) if w.moon(s0) => 1.128,
            (0, -1) if w.moon(s0) => 1.,
            (0, 1) => 1.068,
            (1, -1) => 1.074,
            (2, 1) => 1.063,
            (3, _) if p.gold => 1.223,
            (4, 1) => 1.089,
            _ => 0.993,
        };
    }
    if p.shortcut {
        rate = 1.279;
    }
    p.d += distance * rate;
    if w.id < 3 {
        p.scenery(w, k, &prior);
    }
    let s = w.wrap(p.d);
    let (begin, end) = w.cut_limits();
    if w.id == 0 && s0 < begin && s >= begin && can_cut && (0.53..7.14).contains(&p.x) {
        p.shortcut = true;
        p.charge(0.134);
        p.message("Ruler run!");
        p.pads += 1;
    }
    if s >= end || s < begin {
        p.shortcut = false
    }
    if w.inside(s) {
        if p.route == 0 {
            p.route = if p.x < 0. || p.x == 0. && p.dx < 0. {
                -1
            } else {
                1
            };
            if w.moon(s) {
                p.trip.choice = p.route;
                if p.route == 1 {
                    p.trip.express += 1;
                }
                p.message(if p.route == 1 {
                    "Express!"
                } else {
                    "Moon bridge!"
                });
            } else if w.id == 0 {
                p.message(if p.route < 0 {
                    "High road!"
                } else {
                    "Mind the cat!"
                })
            }
        }
    } else {
        p.route = if p.shortcut { 1 } else { 0 }
    }
    if w.id >= 3 {
        // Keep flight and boat assists separate from the tyre-contact model.
        let edge = w.edge();
        let limit = if p.route != 0 { 1.073 } else { 0. };
        let blocked = if p.x.abs() > edge {
            p.x.signum()
        } else if p.route != 0 && p.x * (p.route as f32) < limit {
            -(p.route as f32)
        } else {
            0.
        };
        p.rubbing = blocked != 0.;
        if p.rubbing {
            p.x = if p.x.abs() > edge {
                blocked * edge
            } else {
                -blocked * limit
            };
            if blocked * p.dx > 0. {
                p.dx *= -0.16;
            }
        }
    }
    // Lift comes from driving off the marked lip. Coming off the side
    // of the cardboard or braking to a crawl must not fire a jump.
    p.approach_ramp(w);
    let mut touchdown = 0_f32;
    let ramp = w.ramp(s, p.x);
    if p.climbing && ramp + 0.006 < p.height {
        let over_lip = w
            .jumps
            .iter()
            .any(|j| s0 <= j.lip && s > j.lip && (p.x - j.x).abs() < j.half);
        let impulse = if over_lip {
            if w.id == 0 {
                let crossing = (s - RAIL).abs() < 9.;
                let first = s < 36.;
                if crossing {
                    (p.speed * 0.52).min(16.7)
                } else if first {
                    (p.speed * 0.395).min(9.27)
                } else {
                    (p.speed * 0.416).min(11.6)
                }
            } else {
                if w.id < 3 {
                    (p.speed * 0.397).min(9.8)
                } else {
                    (p.speed * 0.52).min(17.5)
                }
            }
        } else {
            0.
        };
        if impulse > 1. {
            p.take_off(impulse);
        } else {
            p.climbing = false;
            p.vy = -0.08;
        }
    }
    if p.vy != 0. || !p.climbing && p.height > 0.001 {
        p.air += dt;
        p.climbing = false;
        p.vy -= suspension::GRAVITY * dt;
        p.height += dt * p.vy;
        if p.height <= ramp {
            touchdown = (-p.vy).max(0.);
            p.vy = 0.;
            p.height = ramp;
            p.climbing = ramp > 0.;
            if p.air > 0.244 {
                p.land = 0.244;
            }
            p.air = 0.;
        }
    } else if ramp > 0. {
        p.height = ramp;
        p.climbing = true;
    }
    if w.id == 3 {
        let aim = a.y.clamp(-1., 1.) * 3.97;
        p.elevation += (aim - p.elevation) * dt * 4.04;
    }
    let slope = if p.climbing {
        (w.ramp(s, p.x) - w.ramp(s - 0.178, p.x)) / 0.178
    } else {
        0.
    };
    let tilt = if p.climbing {
        slope.atan()
    } else if !p.grounded() {
        (p.vy * 0.0225).clamp(-0.386, 0.457)
    } else {
        0.
    };
    p.angle += (tilt - p.angle) * (if p.grounded() { 0.247 } else { 0.128 });
    p.bank += ((-p.dx * 0.014 - bend * 2.36).clamp(-0.349, 0.349) - p.bank) * 0.091;
    let turn = -p.speed * bend;
    let lateral = ((p.dx - old_dx) / dt + bend * p.speed * p.speed).clamp(-39., 39.);
    let dim = w.id == 0
        && (p.route == 1 && s > w.fork - 2. && s < w.merge - 1.
            || (MOON[0] - 6.0..MOON[1] + 24.).contains(&s));
    Road {
        speed: p.speed,
        rack,
        lateral_accel: if w.id < 3 {
            p.tyres.side_force
        } else {
            lateral
        },
        tread: (w.id < 3).then(|| p.tyres.wheel.map(|t| t.tread)),
        turn_rate: if w.id < 3 { p.tyres.yaw_rate } else { turn },
        longitudinal: (w.id < 3).then_some(p.tyres.forward_force),
        braking: brake.max(if p.stun > 0. || finished { 1. } else { 0. }),
        lights: p.lights || dim,
        flying: !p.grounded() || w.id == 3,
        touchdown,
        ..Road::default()
    }
}
