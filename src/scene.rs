//! One set of models, pivots and surface normals shared by both chase views.
use crate::{
    Session,
    car::{self, Car, Pose},
    paint::Canvas,
    race::{Bench, Driver, Kit, Phase, Race},
    rules::Item,
    track::*,
};
use glam::{Quat as Q, Vec3 as V, vec3 as v};
use thrum::prelude::*;

// Back-left of the room in the clear patch of sun beside the rug.
// Set the 0.136-unit insert on the boards at -0.003, just like the tyres.
pub const BOX_AT: V = v(-28.218, 0.133, -0.644);

pub fn racing_car(w: &Track, k: Kit, p: Driver, t: f32) -> Car {
    let (at, q) = p.visible_chassis(w, t);
    Car {
        guest: k.guest,
        accessory_angle: p.motion.angle,
        picked: 0.,
        toy: k.toy,
        root: Pose { at, q, size: 1. },
        springs: p.springs,
        boost: p.burn,
        active: true,
    }
}
pub fn lineup(r: &Race, i: usize) -> Driver {
    let pair = r.humans() == 2;
    let bedroom = r.course == 0;
    let left = if bedroom { -1.94 } else { 1.94 };
    let mut p = Driver {
        d: if bedroom { 2.46 } else { 8.7 },
        x: if !pair {
            0.
        } else if i == 0 {
            left
        } else {
            -left
        },
        yaw: if !bedroom {
            0.
        } else if !pair {
            0.677
        } else if i == 0 {
            0.304
        } else {
            -0.447
        },
        ..Driver::default()
    };
    p.repose(r.track(), r.kit[i]);

    p
}
pub fn cars(r: &Race, tray: Option<&crate::tray::Tray>) -> [Car; crate::race::SLOTS] {
    if r.stage == Phase::Bench {
        let mut cars = [Car::default(); crate::race::SLOTS];
        cars[0] = Car {
            guest: false,
            accessory_angle: 0.,
            picked: 0.,
            toy: r.kit[r.bench.owner].toy,
            root: Pose {
                at: V::ZERO,
                q: Q::IDENTITY,
                size: 1.,
            },
            springs: r.bench.springs,
            boost: r.bench.running,
            active: true,
        };
        return cars;
    }
    if r.stage == Phase::Box {
        return std::array::from_fn(|i| {
            if i >= 6 {
                return Car::default();
            }
            let mut c = Car::tray(i);
            c.root.at += BOX_AT;
            if let Some(tray) = tray {
                c.springs = tray.wheels[i];
                c.picked = tray.light(r, i);
            }
            c
        });
    }
    std::array::from_fn(|i| {
        if i < r.active() && (r.stage != Phase::Map || i < r.humans()) {
            let p = if r.stage == Phase::Map {
                lineup(r, i)
            } else {
                r.players[i]
            };
            racing_car(r.track(), r.kit[i], p, r.clock)
        } else {
            Car::default()
        }
    })
}
pub fn paw_pose(r: &Race) -> Pose {
    let f = r.track().frame(r.track().paw, 4.);
    let c = r.paw_clock;
    let hit = r.paw_reach();
    let twitch = band(c, 0., 0.66, 0.214);
    let angle = twitch * (c * 27.).sin() * 0.063 + hit * 0.174;
    let at = f.p(
        22.67 - hit * crate::race::PAW_STROKE,
        1.782 + twitch * 1.41,
        // Tuck the near arm behind the folded one while she dozes.
        // On the swipe the tips still meet the same painted edge.
        -5.904 + 4.274 * hit,
    );
    Pose {
        at,
        q: Q::from_rotation_y(f.yaw() + angle) * Q::from_rotation_z(-twitch * 0.083),
        size: 1.,
    }
}

/// Shared objects pass close to one lens while staying clearly in view from
/// the other one. Fade only the obstructing pane, only as the geometry
/// crosses the segment from the lens to the player's own roof.
#[derive(Clone, Copy, Default)]
pub struct Sight {
    eye: V,
    to: V,
}
impl Sight {
    pub fn from_camera(g: &Canvas, car: Car, inside: bool) -> Self {
        let own = if inside {
            g.eye + g.forward * 0.22
        } else {
            car.root.p(v(0., 0.78, 0.))
        };
        Self {
            eye: g.eye,
            to: own,
        }
    }

    fn amount(self, pose: Pose, half: V, clearance: f32) -> f32 {
        if self.eye == self.to {
            return 1.;
        }
        let a = pose.q.conjugate() * (self.eye - pose.at);
        let b = pose.q.conjugate() * (self.to - pose.at);
        // Distance to the segment is bounded by the sphere of the box.
        let delta = b - a;
        let t = (-a.dot(delta) / delta.length_squared().max(0.0001)).clamp(0., 1.);
        if (a + delta * t).length() > half.length() + 1.56 {
            return 1.;
        }
        // Minimise the gap along the segment, including the end points.
        // Clamping each trial to the box keeps thin signs from disappearing
        // while they're still flat on the floor.
        let gap = |t: f32| ((a + delta * t).abs() - half).max(V::ZERO).length_squared();
        let mut lo = 0.;
        let mut hi = 1.;
        for _ in 0..8 {
            let third = (hi - lo) * (1. / 3.);
            if gap(lo + third) < gap(hi - third) {
                hi -= third;
            } else {
                lo += third;
            }
        }
        let d = gap((hi + lo) * 0.5).min(gap(t)).sqrt();
        smooth((d - 0.155) / clearance)
    }
}
fn clear_lens(
    model: &mut thrum::ShownModel,
    pose: Pose,
    half: V,
    lines: &[Sight; 2],
    clearance: f32,
) {
    for (i, sight) in lines.iter().enumerate() {
        let amount = sight.amount(pose, half, clearance);
        if amount < 1. {
            let ok = model.pane_coverage(i, amount);
            debug_assert!(ok);
        }
    }
}

pub fn dress(s: Screen<Session>, items: Query<(Entity, &Item)>, mut shown: Shown<Model>) {
    let r = s.film.showing(&s.race);
    let cars = &s.cars;
    let tray = r.stage == Phase::Box;
    let props = r.course_toys();
    let close = [r.cockpit(0), r.cockpit(1)];
    for (e, i) in &items {
        let mut b = shown.of(e);
        let id = i.0 as usize;
        match id {
            0..600 if r.stage == Phase::Bench && id % 100 == 0 => b.hide(),
            800..860 if r.stage == Phase::Bench && (id - 800) / 10 == cars[0].toy => {
                let car = cars[0];
                let pose = match id % 10 {
                    0 => car.body(),
                    part => car.panel(&r.bench, part - 1),
                };
                car::in_panes(&mut b, 0, &s.coverage);
                pose.apply(&mut b, V::ONE);
            }
            0..600 | 900..crate::rules::GUEST_END
                if tray || r.stage == Phase::Bench || r.course < 3 =>
            {
                car::show_part(cars, id, &mut b, close, &s.coverage)
            }
            753..=754 if close[id - 753] => {
                car::in_panes(&mut b, id - 753, &s.coverage);
                let c = cars[id - 753];
                c.steering().apply(&mut b, V::splat(c.spec().grip));
            }
            600 if tray => {
                b.offset(BOX_AT.to_array());
            }
            601..=604 if tray => {}
            740 if r.stage == Phase::Bench => {}
            741..=752 if r.stage == Phase::Bench => {
                let spec = cars[0].spec();
                let cradle = id < 745;
                let corner = if cradle { id - 741 } else { (id - 745) / 2 };
                let (x, z) = spec.location(corner);
                let separation = 0.179;
                let radius = spec.radius(corner);
                let centre = radius - ((radius + 0.141).powi(2) - separation * separation).sqrt();
                let offset = if cradle {
                    0.
                } else if id % 2 == 1 {
                    -separation
                } else {
                    separation
                };
                let at = v(x, centre + r.bench.platforms[corner], z + offset);
                let q = if cradle {
                    Q::IDENTITY
                } else {
                    Q::from_rotation_x(r.bench.spin)
                };
                Pose { at, q, size: 1. }.apply(&mut b, V::ONE);
            }
            _ if tray || r.stage == Phase::Bench => b.hide(),
            870..883 if r.course == 0 => {
                let stick = r.pencils.0[id - 870];
                let size = crate::race::bodies::pencils::PENCILS[id - 870][3];
                let p = Pose {
                    at: v(stick.centre.x, stick.height(), stick.centre.y),
                    q: Q::from_rotation_y(stick.angle)
                        * Q::from_rotation_x(stick.pitch(size))
                        * Q::from_rotation_z(stick.roll),
                    size: 1.,
                };
                clear_lens(
                    &mut b,
                    p,
                    v(0.734, 0.734, size * 0.5 + 1.66),
                    &s.sight,
                    0.52,
                );
                p.apply(&mut b, V::ONE);
            }
            860..866 if r.course == 0 => {
                let base = r.track().frame(0., 0.);
                let e = r.letters.0[id - 860];
                let piece = Pose {
                    at: base.p(e.at.x, e.at.y, e.at.z),
                    q: Q::from_rotation_y(base.yaw()) * e.q,
                    size: 1.,
                };
                clear_lens(&mut b, piece, V::splat(1.527), &s.sight, 1.31);
                piece.apply(&mut b, V::ONE);
            }
            760..800 if r.course == 0 && !tray && r.stage != Phase::Bench => {
                let j = id - 760;
                let [x, z, yaw, _, _] = crate::race::cards::FOLDS[j];
                let card = Pose {
                    at: v(x, 0.109, z),
                    q: Q::from_rotation_y(yaw) * Q::from_rotation_x(r.cards[j].angle),
                    size: 1.,
                };
                let head = Pose {
                    at: card.p(V::Y * 3.65),
                    ..card
                };
                clear_lens(&mut b, head, v(1.72, 1.82, 0.058), &s.sight, 1.31);
                card.apply(&mut b, V::ONE);
            }
            700..=723 if r.course == 3 + (id - 700) / 12 => {
                let k = (id - 700) % 12 / 2;
                if let Some((seat, car)) = cars
                    .iter()
                    .enumerate()
                    .filter(|(_, c)| c.active && c.toy == k)
                    .nth(id % 2)
                {
                    car::in_panes(&mut b, seat, &s.coverage);
                    car.root.apply(&mut b, V::ONE);
                } else {
                    b.hide();
                }
            }
            724..=735 if r.course == (if id < 732 { 3 } else { 4 }) && cars[id % 4].active => {
                let idx = id % 4;
                car::in_panes(&mut b, idx, &s.coverage);
                let c = cars[idx];
                let p = r.players[idx];
                let s = if r.stage == Phase::Map { 0. } else { p.d };
                let pose = match id {
                    724..728 => c.root.joint(
                        v(0., 0.311, -1.376),
                        Q::from_rotation_z(r.clock * 4.4 + s * 2.39),
                    ),
                    728..732 => c
                        .root
                        .joint(v(0., 0.341, 1.174), Q::from_rotation_y(-p.steer * 0.514)),
                    _ => c
                        .root
                        .joint(v(0., 0.782, 0.966), Q::from_rotation_y(s * 0.356)),
                };
                pose.apply(&mut b, V::ONE);
            }
            630..=636 if !tray && r.stage != Phase::Bench => {
                if let Some(piece) = props[id - 630] {
                    let f = r.track().frame(piece.d, piece.x);
                    Pose {
                        at: f.at + f.up * piece.y,
                        q: Q::from_rotation_y(f.yaw())
                            * Q::from_rotation_x(f.pitch())
                            * Q::from_rotation_y(piece.yaw)
                            * Q::from_rotation_x(piece.pitch)
                            * Q::from_rotation_z(piece.roll),
                        size: piece.size,
                    }
                    .apply(&mut b, V::ONE);
                } else {
                    b.hide();
                }
            }
            618..=621 if r.course == id - 617 => {}
            601..=604 | 640..=642 | 653..=655 if r.course == 0 => {}
            656..=657 if r.course == 0 => {
                let tape = r.track().frame(REWIND, 0.);
                let side = if id == 656 { -1. } else { 1. };
                let at = tape.p(side * 5.6, 14.03, 2.21);
                let angle = -r.clock * if side < 0. { 2.8 } else { 2.16 }
                    + r.morning
                        .rewind_age(side, r.elapsed)
                        .map_or(0., |age| smooth(1. - age / 0.368))
                        * std::f32::consts::TAU;
                let q = Q::from_rotation_y(tape.yaw()) * Q::from_rotation_z(angle);
                Pose { at, q, size: 1. }.apply(&mut b, V::ONE);
            }
            643..=652 if r.course == 0 => {
                let train = r.train;
                let unit = if id < 645 { id - 643 } else { (id - 645) / 4 };
                if !train.visible(unit) {
                    b.hide();
                    continue;
                }
                let f = r.track().frame(RAIL, 0.);
                let pose = Pose {
                    at: f.p(train.along(unit, 0.), 0., 0.),
                    q: Q::from_rotation_y(
                        f.yaw()
                            + if train.sign() < 0. {
                                std::f32::consts::PI
                            } else {
                                0.
                            },
                    ),
                    size: 1.,
                };
                if id < 645 {
                    pose.apply(&mut b, V::ONE)
                } else {
                    let wheel = (id - 645) % 4;
                    let rear = wheel >= 2;
                    let x = if unit == 0 { 1.39 } else { 1.28 } * if rear { -1. } else { 1. };
                    let turn = -train.time * train.speed() / 0.572;
                    let far = wheel % 2 == 1;
                    let offset = v(x, 0.704, if far { -0.658 } else { 0.658 });
                    pose.joint(
                        offset,
                        Q::from_rotation_z(turn)
                            * Q::from_rotation_y(if far { std::f32::consts::PI } else { 0. }),
                    )
                    .apply(&mut b, V::ONE);
                }
            }
            605 if r.course == 0 => paw_pose(r).apply(&mut b, V::ONE),
            606 if r.course == 0 => {}
            607 if r.course == 0 => {
                let w = r.track();
                let f = w.route(w.bridge + 32., 3.8, true);
                let progress = if r.players[..r.active()].iter().any(|p| p.shortcut) {
                    1.
                } else {
                    crate::race::fold(r.bridge_clock)
                };
                Pose {
                    at: f.at,
                    q: Q::from_rotation_y(f.yaw()) * Q::from_rotation_x(1.43 * (1. - progress)),
                    size: 1.,
                }
                .apply(&mut b, V::ONE);
            }
            608..=617 if r.course == 0 => {
                let piece = (id - 608) as f32;
                let w = r.track();
                let base = w.frame(w.bridge + 1.12 + piece * 2.08, 9.37);
                let angle = smooth((r.bridge_clock - 0.046 * piece) / 0.174)
                    * (1. - smooth((r.bridge_clock - 5.67) / 0.41))
                    * 1.333;
                let at = base.at + base.up * 0.25 * angle.sin();
                Pose {
                    at,
                    q: Q::from_rotation_y(base.yaw()) * Q::from_rotation_x(angle),
                    size: 1.,
                }
                .apply(&mut b, V::ONE);
            }
            _ => b.hide(),
        }
    }
}
fn twilight(r: &Race) -> f32 {
    if r.stage != Phase::Bench {
        return 0.;
    }
    let x = r.bench.dim;
    x * x * (3. - 2. * x)
}

pub const AFTERNOON: Sky = Sky::clear().sun(30.7, 276.).haze(0.09);

fn workroom(dim: f32) -> Sky {
    AFTERNOON.sun(AFTERNOON.sun_height - 34.8 * dim, AFTERNOON.sun_bearing)
}

pub fn bench_sky(s: Screen<Session>, mut sky: Screen<Sky>) {
    *sky = if s.race.stage == Phase::Box || (s.race.course == 0 && s.race.stage != Phase::Bench) {
        AFTERNOON.sun(21.8, 294.5)
    } else {
        workroom(twilight(&s.race))
    };
}

pub fn fort_lamps(
    state: Screen<Session>,
    lights: Query<Entity, With<crate::rules::Fairy>>,
    mut shown: Shown<Light3d>,
) {
    let race = &state.race;
    if race.course != 0 || matches!(race.stage, Phase::Box | Phase::Bench) {
        for e in &lights {
            shown.of(e).hide();
        }
    }
}

// Four lights per car plus a boost light and two fill lights per human.
pub const EFFECT_LIGHTS: u32 = crate::race::SLOTS as u32 * 4 + 2 * 3;
// The box sits in the same patch of morning light as the rest of the
// bedroom. Let the bounce off its walls open up the dark side of every toy.
// Keep each source within the renderer's per-channel intensity range so the
// warm card and cooler window stay different colours.
fn box_light(d: &mut Draw3d, cars: &[Car]) {
    for (colour, p, bounce) in [
        (0xffdfbe, [3.32, 3.98, 5.46], 1_175_000),
        (0xfecc96, [6.4, 4.24, 2.4], 1_135_000),
        (0xfff8d7, [-0.113, 3.48, 6.11], 1_216_000),
        (0xffbb78, [-6.3, 5.6, -6.31], 1_175_000),
        (0xfde5cb, [-6.53, 5.15, 3.18], 1_175_000),
        (0xc8ddff, [5.47, 4.16, -3.12], 1_135_000),
        (0xffc672, [1.83, 4.45, -4.32], 1_175_000),
    ] {
        d.light(
            Light3d::point(Color::hex(colour), 20).lumens(bounce),
            (V::from_array(p) + BOX_AT).to_array(),
        );
    }
    // Long edges of the window in the glass and chrome.
    for x in [-5., -2.5, 0., 2.5, 5.] {
        for (c, a, reach, lumens) in [
            (0xd5e9ff, v(x - 5.3, 4.92, 4.78), 20, 361_000),
            (0xffedcd, v(x + 6.9, 3.52, 3.7), 19, 366_000),
        ] {
            d.light(
                Light3d::point(Color::hex(c), reach).lumens(lumens),
                (a + BOX_AT).to_array(),
            );
        }
    }

    // One soft-edged pool per slot. The enamel catches a moving edge as
    // the player changes their pick. The level settles and stays still.
    // 17 returns + 6 * (5 spots + up to 4 car lights) fit in EFFECT_LIGHTS.
    for c in cars.iter().filter(|c| c.active) {
        let t = c.picked;
        let aim = c.root.at + V::Y * 0.702;
        let bright = [1., 0.793, 1.14, 1.01, 0.878, 0.94][c.toy];
        let key = bright * (0.193 + 0.746 * t);
        let edge = bright * (0.125 + 0.875 * t);
        let mut spot = |tint, side: V, angle, lm: f32, offset: V| {
            let beam = Light3d::cone(Color::hex(tint), 16, Angle::degrees(angle)).lumens(lm);
            d.light(beam, (aim + side).to_array())
                .toward((offset - side).normalize().to_array());
        };
        // A wide key, a little return from behind and the warm pool inside
        // the divider. Place the two narrow catches clear of the glass.
        spot(
            0xfff1d8,
            v(-0.45, 2.677, 1.638),
            85,
            81_000. * key,
            v(-0.15, 0., 0.09),
        );
        spot(0xffcc79, v(-1.35, 4.87, -3.15), 45, 10_200. * key, V::ZERO);
        spot(
            0xffe6bc,
            v(0.55 + 1.15 * (1. - t), 2.697, -0.75),
            81,
            72_300. * edge,
            v(0.125, -0.05, 0.12),
        );
        spot(
            0xe4f0ff,
            v(-1.364, 2.775, -1.471),
            76,
            46_700. * edge,
            V::ZERO,
        );
        spot(
            0xfff0d7,
            v(1.988, 2.375, 2.019),
            86,
            60_950. * edge,
            V::ZERO,
        );
    }
}

pub fn illuminate(d: &mut Draw3d, r: &Race, cars: &[Car]) {
    let mut spare = EFFECT_LIGHTS as usize;
    let dim = twilight(r);
    let daylight = if dim == 0. {
        1.
    } else {
        workroom(dim).daylight_lux() / AFTERNOON.daylight_lux()
    };
    for c in cars.iter().filter(|c| c.active) {
        spare -= c.light(
            d,
            r.course >= 3 && !matches!(r.stage, Phase::Box | Phase::Bench),
            daylight * (1. + 2.45 * dim),
        );
    }
    if r.stage == Phase::Bench {
        for (c, p, l) in [
            (0xffdeb2, [-2.4, 3.65, -2.9], 1_209_000),
            (0xffbf79, [1.09, 3.69, 3.313], 1_236_000),
            (0xd4eaff, [3.216, 2.686, -1.34], 1_076_000),
        ] {
            let channel = |shift: u32, blue: f32| {
                let base = ((c >> shift) & 255u32) as f32;
                (base + (blue - base) * dim) / 255.
            };
            let tint = Color::srgb(channel(16, 172.), channel(8, 197.), channel(0, 255.));
            let energy = l as f32 * daylight * (1. - 0.38 * dim);
            d.light(Light3d::point(tint, 12).lumens(energy as i32), p);
        }
        return;
    }
    if r.stage == Phase::Box {
        box_light(d, cars);
        return;
    }
    if r.stage == Phase::Map && r.course == 0 {
        let f = r.track().frame(2.46, 0.);
        for (c, p, l) in [
            (0xffdfb1, [2.8, 4.87, -4.88], 2_994_000),
            (0xdfeaff, [-5.65, 4.17, -1.47], 1_841_000),
            (0xffcb78, [-2.65, 4.42, 3.54], 2_676_000),
        ] {
            d.light(
                Light3d::point(Color::hex(c), 16).lumens(l),
                f.p(p[0], p[1], p[2]).to_array(),
            );
        }
        return;
    }
    let players = &cars[..r.humans()];
    for c in cars.iter().filter(|c| c.active && c.boost) {
        if spare == 0 {
            break;
        }
        // Let the moving casting carry the light with the outlets. Top Dog
        // has nothing in the middle and the post van fires over the roof.
        let (tint, energy, source) = if r.course >= 3 {
            (0xff7416, 579_000, c.root.p(v(0., 0.58, 2.172)))
        } else if !c.guest && c.toy == 5 && spare >= 2 {
            for port in c.spec().exhaust {
                let glow = v(port[0].signum() * 0.52, 0.086, 0.79);
                d.light(
                    Light3d::point(Color::hex(0xff8a26), 5).lumens(81_000),
                    c.body().p(V::from(*port) + glow).to_array(),
                );
            }
            spare -= 2;
            continue;
        } else {
            let outlets = c.spec().exhaust;
            let bell = !c.guest && c.toy == 1;
            let center = if bell {
                V::from(outlets[1])
            } else {
                outlets.iter().copied().map(V::from).sum::<V>() / outlets.len() as f32
            };
            let tint = if bell {
                0xaba8ff
            } else if !c.guest && c.toy == 4 {
                0xffc180
            } else {
                0xff7416
            };
            (tint, 174_000, c.body().p(center + v(0., 0.139, 0.891)))
        };
        d.light(
            Light3d::point(Color::hex(tint), 6).lumens(energy),
            source.to_array(),
        );
        spare -= 1;
    }
    // Each player gets the same two returns, even on a full grid.
    // Keep the window in the room as the car slides. The second light picks
    // out the paint above the rear wheels, where the boards throw light back.
    if spare < 2 * players.len() {
        return;
    }
    for (i, c) in players.iter().enumerate() {
        let at = c.root.at;
        if r.course == 0 {
            let sun = crate::sunlight::visibility(at + V::Y * 1.1);
            let night = planetarium(r.track(), r.players[i].d);
            let window = Color::srgb(0.82 - 0.41 * night, 0.913 - 0.086 * night, 1.);
            let bounce = Color::srgb(
                1. - night * 0.16,
                0.841 + night * 0.046,
                0.626 + night * 0.374,
            );
            let edge = 1_177_000. - 535_000. * sun;
            let fill = 1_021_000. - 780_000. * sun + 165_000. * night;
            d.light(
                Light3d::point(window, 9).lumens(edge as i32),
                (at + v(-2.51, 2.85, -1.32)).to_array(),
            );
            d.light(
                Light3d::point(bounce, 7).lumens(fill as i32),
                c.root.p(v(1.235, 2.33, 2.59)).to_array(),
            );
        } else {
            for (p, colour) in [
                (v(1.91, 3.37, 3.2), 0xffdaae),
                (v(-2.482, 3.239, -1.62), 0xffe6bd),
            ] {
                d.light(
                    Light3d::point(Color::hex(colour), 11).lumens(1_245_000),
                    c.root.p(p).to_array(),
                );
            }
        }
    }
}

fn planetarium(w: &Track, distance: f32) -> f32 {
    band(w.wrap(distance), MOON[0] - 6., MOON[1] + 35., 19.8)
}
// The film gate is inside each toy. Keep both windows, seats and the actual
// steering wheel in the draw. There is no pasted dashboard on this camera.
fn drivers_eye(
    car: Car,
    room: usize,
    look: [f32; 2],
    span: f32,
    garage: bool,
    crest: f32,
) -> (V, V, f32, f32, f32, f32, f32) {
    // Height and longitudinal station above the front of the driver's seat.
    let [y, z] = [
        [1.194, 0.126],
        [1.149, -0.127],
        [1.082, 0.46],
        [1.899, -0.079],
        [0.796, 0.217],
        [1.451, 0.831],
    ][car.toy];
    let chassis = car.body();
    let mut origin = v(
        if car.toy == 4 {
            -0.151
        } else {
            car.spec().steering[0]
        },
        y,
        z,
    );
    let mut q = chassis.q;
    let mut inclination = [-0.074, -0.075, -0.11, -0.106, -0.071, -0.115][car.toy];
    if garage {
        // With the rollers stopped you can lower your eyes to the instruments.
        inclination -= [0.222, 0.338, 0.23, 0.394, 0.199, 0.267][car.toy];
    }
    let mut angle = 60.4;
    if !garage && room < 3 {
        // Lean towards the glass at a crest. Each envelope is measured
        // inside that cabin, keeping the lens behind the windscreen.
        let k = car.toy;
        let rise = [0.039, 0.011, 0.121, 0.007, 0.011, 0.073][k];
        let lean = [0.09, 0.046, 0.087, 0.032, 0.015, 0.073][k];
        origin.y += [0.013, 0., 0.046, -0.01, 0., 0.02][k] + rise * crest;
        origin.z -= [0.016, 0.025, 0.02, 0.123, 0.011, 0.023][k] + lean * crest;
        // Subtle head inertia from real brake dive, squat, and heave stays inside glazing.
        let head_pitch = (car.springs.pitch * 0.18).clamp(-0.025, 0.025);
        inclination += [0.014, 0.015, 0.027, 0.058, 0.032, 0.021][k] - 0.068 * crest + head_pitch;
        angle += 2. * crest;
    }
    if room >= 3 {
        // Wind-up craft have no driver. Put the lens on the prow or cowling,
        // with a stable horizon even while the toy is doing a barrel roll.
        // The propeller sits at z=-1.376 and has a 0.651 blade radius.
        // Look over the hub from just beyond the spinner, even at full bank.
        origin = if room == 3 {
            v(0., 0.764, -1.585)
        } else {
            v(0., 0.744, -0.973)
        };
        let nose = car.root.q * (-V::Z);
        q = Q::from_rotation_y((-nose.x).atan2(-nose.z)) * Q::from_rotation_x(nose.y.asin());
        inclination = -0.092;
        angle = 69.8;
    }
    let eye = if room >= 3 {
        car.root.at + q * (origin * car.root.size)
    } else {
        chassis.p(origin)
    };
    let direction =
        q * Q::from_rotation_y(-look[0]) * Q::from_rotation_x(inclination + look[1]) * (-V::Z);
    let roll = if room >= 3 {
        0.
    } else {
        car.springs.roll * 0.661
    };
    let fov = angle + (812. / span - 1.).clamp(0., 0.91) * 15.;
    (
        eye,
        eye + direction,
        fov,
        roll,
        if garage { 0.02 } else { -0.05 },
        if garage { 28. } else { 82. },
        1.0,
    )
}

// Near clipping can take the lid off a truck as it overtakes the lens.
// Project an enclosing box onto this eye's axis. Delay the reveal until
// even its rearmost wheel and the tip of the roof rocket are past the clip.
// When a toy drafts along the eye-to-bumper line let us still see our toy.
fn traffic_coverage(
    g: &Canvas,
    cars: &[Car],
    owner: usize,
    course: usize,
    onboard: bool,
) -> [f32; crate::race::SLOTS] {
    let own = cars[owner].root.p(v(0., 0.64, 0.)) - g.eye;
    let toward = own.normalize_or(g.forward);
    std::array::from_fn(|seat| {
        let car = cars[seat];
        if seat == owner || !car.active {
            return 1.;
        }
        let (centre, bounds) = match course {
            3 => (0.36, v(1.95, 0.78, 1.68)),
            4 => (0.54, v(1.12, 0.91, 1.69)),
            _ => {
                let half = if car.guest {
                    [
                        0.845, 1.237, 0.77, 1.08, 0.698, 1.052, 0.847, 0.849, 0.841, 0.945, 0.852,
                        0.852, 0.89, 0.628,
                    ][car.toy]
                } else {
                    [0.83, 1.10, 0.67, 1.14, 0.56, 0.84][car.toy]
                };
                (
                    half,
                    v(car.spec().x + car.spec().h + 0.13, half + 0.12, 1.65),
                )
            }
        };
        let delta = car.root.p(v(0., centre, 0.)) - g.eye;
        let extent = (car.root.q.conjugate() * g.forward).abs().dot(bounds);
        let front = delta.dot(g.forward) - g.near - extent;
        let clear = smooth(front / if onboard { 0.48 } else { 0.463 });
        if onboard || clear == 0. {
            return clear;
        }
        // Judge overlap in the silhouette of this eye's own toy. A car
        // close behind a bumper must yield the view. A side-by-side pass
        // can fill half a pane without crossing that sightline.
        let along = delta.dot(toward);
        let lateral = g.up.cross(toward).normalize_or(g.right);
        let up = toward.cross(lateral);
        let margin = |axis: V| {
            let radius = (car.root.q.conjugate() * axis).abs().dot(bounds);
            radius - delta.dot(axis).abs()
        };
        let over = margin(lateral).min(margin(up));
        let hidden = smooth((over + 0.06) / 0.71) * smooth((own.length() - along + 0.05) / 1.12);
        clear * (1. - hidden * 0.84)
    })
}

pub fn camera(
    d: &mut Draw3d,
    g: &mut Canvas,
    r: &Race,
    cars: &[Car],
    i: usize,
    area: [f32; 4],
    clean: bool,
    clearance: f32,
    finish: Option<(&Race, f32)>,
) -> [f32; crate::race::SLOTS] {
    let w = r.track();
    let p = r.players[i];
    let bench = r.stage == Phase::Bench;
    let inside = r.seated(i);
    let rear = r.looking_back(i);
    // A repeatable tracking lens for comparing body and tyre movement.
    // Components are camera right / up / back, vertical FOV, look-at right / up / back.
    // Keep the frame road-relative so a fault in a suspension joint cannot move the lens.
    let rig = if cfg!(debug_assertions) && r.stage == Phase::Run {
        std::env::var("FLOOR_LENS").ok().and_then(|v| {
            let p: Vec<f32> = v
                .split(',')
                .filter_map(|s| s.parse::<f32>().ok().filter(|v| v.is_finite()))
                .collect();
            <[f32; 7]>::try_from(p).ok()
        })
    } else {
        None
    };
    let (eye, target, angle, roll, ev, reach, lens) = if let Some([x, y, z, angle, h, t, f]) = rig {
        let mut frame = p.frame(w);
        frame.at += frame.up * p.rise(w);
        let point = frame.p(x, y, z);
        let aim = frame.p(h, t, f);
        (
            point,
            aim,
            angle.clamp(10., 110.),
            0.,
            -0.037,
            70.,
            (aim - point).length() - 0.35,
        )
    } else if rear {
        // A brief look back also shows what the other driver sees of our toy.
        // Look back along the same bearing as the chase lens.
        let f = p.camera_frame(w);
        let at = cars[i].root.at;
        // Keep the reverse lens clear when the nose of a book ramp comes
        // between the car and the camera.
        let rise = w
            .jumps
            .iter()
            .map(|j| {
                let to = w.delta(p.d, j.lip);
                let across = 1. - smooth(((p.x - j.x).abs() - j.half + 0.12) / 1.06);
                across * band(to, -0.5, 12., 3.2) * (j.h - p.height).max(0.)
            })
            .fold(0., f32::max);
        let y = if w.id == 3 { 3.8 } else { 3.13 + rise * 1.1 };
        (
            at + f.forward * 7.23 + f.up * y,
            at - f.forward * 3.48 + f.up * 0.68,
            61.,
            0.,
            -0.127,
            78.,
            7.14,
        )
    } else if inside {
        let landing = w.route(p.d + 13.41, p.x, p.shortcut).at;
        let sight = (landing - cars[i].root.at).normalize_or(-V::Z);
        let nose = cars[i].body().q * (-V::Z);
        let crest = smooth((nose.y - sight.y - 0.012) / 0.191);
        drivers_eye(
            cars[i],
            if bench { 0 } else { w.id },
            if bench { r.bench.glance } else { [0.; 2] },
            g.span,
            bench,
            crest,
        )
    } else if r.stage == Phase::Bench {
        let k = cars[0].toy;
        let y = [0.581, 0.691, 0.406, 0.766, 0.42, 0.508][k];
        let b = r.bench;
        let open = b.opening();
        let t = v(0., y + open * [0.17, 0.12, 0.27, 0.25, 0.33, 0.42][k], 0.);
        let arm = 5.56 + open * [0.44, 0.62, 0.24, 0.72, 0.68, 0.86][k];
        let eye = t + v(
            b.yaw.sin() * b.pitch.cos(),
            b.pitch.sin(),
            -b.yaw.cos() * b.pitch.cos(),
        ) * arm;
        let fov = 2. * (0.332_f32.max(480. / g.span)).atan().to_degrees();
        // Meter the painted side facing the window. Keep shadow detail as
        // the eye travels behind the toy, and the same dusk setting all round.
        let lit_side = smooth((-b.yaw.sin() + 0.134) / 1.068) * (1. - twilight(r));
        (eye, t, fov, 0., 0.089 - 1.12 * lit_side, 28., arm - 0.42)
    } else if r.stage == Phase::Box {
        // See over the truck to Button's front tyre, with room for
        // both paper arrows above a shared pick at the back of the box.
        let angle = 0.64_f32;
        let yaw = -0.148_f32;
        let s = if clean { 39.7 } else { 36.4 };
        let span = if clean {
            15.16
        } else {
            (g.span * 0.01057).max(15.47)
        };
        let target = BOX_AT
            + v(
                0.036,
                if clean { -0.114 } else { -0.558 },
                if clean { 0. } else { 0.246 },
            );
        let eye = target
            + v(
                yaw.sin() * angle.cos(),
                angle.sin(),
                yaw.cos() * angle.cos(),
            ) * s;
        let fov = 2. * (span * 500. / (g.span * s)).atan().to_degrees();
        (eye, target, fov, 0., 0.475, 50., s - 0.85)
    } else if r.shared_finish() {
        // Compose a still of the real winning instant. Use both vehicles'
        // swept dimensions in lens space so even the van's rocket and
        // the truck's tyres clear the caption and score strips.
        let (last, age) = finish.unwrap_or((r, crate::race::flag::DURATION));
        let freeze = crate::race::flag::FREEZE;
        let slide = smooth((age - freeze) / (crate::race::flag::DURATION - freeze));
        let reveal = smooth(age / freeze);
        let first = if last.humans() == 1 {
            0
        } else {
            last.duel_winner().unwrap_or(0)
        };
        let other = if last.humans() == 2 {
            1 - first
        } else {
            (1..last.active())
                .min_by(|&a, &b| {
                    let separation = |j: usize| (last.players[first].d - last.players[j].d).abs();
                    separation(a).total_cmp(&separation(b))
                })
                .unwrap_or(1)
        };
        let near = cars[first].root.at;
        let far = cars[other].root.at;
        let a = last.players[first].frame(w);
        let b = last.players[other].frame(w);
        let both = a.at.distance(b.at) < 8.6;
        let origin = if both { (near + far) * 0.5 } else { near };
        let line = w.frame(last.players[first].d, 0.);
        let side = if (if both { a.at - b.at } else { a.at - line.at }).dot(line.right) > 0. {
            -1.
        } else {
            1.
        };
        let arm = (line.right * (side * (6.14 - 0.94 * reveal))
            + V::Y * (3.3 + 1.56 * reveal)
            + line.forward * (3.56 + 3.1 * reveal))
            .normalize();
        let right = (-arm).cross(V::Y).normalize();
        let up = arm.cross(right);
        let focal = 500. / (19.0f32.to_radians()).tan();
        let space = if g.span >= 1180. {
            g.span - slide * (crate::display::finish_width(g.span, r.active()) + 47.)
        } else {
            g.span
        };
        let left = (46. - 0.5 * g.span) / focal;
        let rightmost = (space - 46. - 0.5 * g.span) / focal;
        let high = (500. - 230.) / focal;
        let low = (500. - 801.) / focal;
        let mut points = [V::ZERO; 16];
        let mut n = 0;
        for i in [first, other] {
            if i != first && !both {
                break;
            }
            let [mut x, mut nose, mut rear] = r.kit[i].footprint();
            let (mut y0, mut y1) = (0., r.kit[i].roof(w.id));
            if w.id == 3 {
                (x, nose, rear, y0, y1) = (1.68, 1.51, 1.55, -0.41, 0.68);
            }
            if w.id == 4 {
                (x, nose, rear, y0, y1) = (1.01, 1.55, 1.58, -0.08, 1.66);
            }
            for a in [-x, x] {
                for b in [y0, y1] {
                    for z in [-nose, rear] {
                        let v0 = cars[i].root.p(v(a, b, z)) - origin;
                        points[n] = v(v0.dot(right), v0.dot(up), v0.dot(arm));
                        n += 1;
                    }
                }
            }
        }
        // Each corner constrains a range of possible optical centres.
        // Intersect those ranges to get an off-centre shot without
        // skewing the castings, cropping the image or changing the race.
        let range = |d: f32| {
            let mut x0 = -1.0e3f32;
            let mut x1 = 1.0e3f32;
            let mut y0 = x0;
            let mut y1 = x1;
            for a in &points[..n] {
                let depth = d - a.z;
                x0 = x0.max(a.x - rightmost * depth);
                x1 = x1.min(a.x - left * depth);
                y0 = y0.max(a.y - high * depth);
                y1 = y1.min(a.y - low * depth);
            }
            (x0 <= x1 && y0 <= y1, 0.5 * (x0 + x1), 0.5 * (y0 + y1))
        };
        let (mut a, mut b) = (6.3, 36.);
        for _ in 0..11 {
            let m = (a + b) * 0.5;
            if range(m).0 { b = m } else { a = m }
        }
        let (_, dx, dy) = range(b);
        let aim = origin + right * dx + up * dy;
        (aim + arm * b, aim, 38., 0., -0.027, 65., b)
    } else if r.stage == Phase::Map && r.course == 0 {
        // Look along the course, leaving space in front of both cars to
        // see the first bend. Shift in the image plane as the lens settles.
        let base = w.frame(2.46, 0.);
        let solo = r.humans() == 1;
        let edge = crate::display::route_edge(g.span);
        let room = (g.span - edge).max(g.span * 0.49);
        let ease = 1. - smooth(r.focus / 0.76);
        let available = room.min(if solo { 1047. } else { 1126. });
        let wide = if solo { 6.93 } else { 9.69 } * (1. + 0.08 * ease) * room / available;
        let shift = edge * wide / (2. * room);
        let arm = base.right * (0.39 + 0.57 * ease)
            + base.up * (if solo { 1.22 } else { 1.52 } + 0.67 * ease)
            - base.forward * (if solo { 5.09 } else { 6.63 } + 0.46 * ease);
        let side = (-arm).cross(base.up).normalize();
        let aim = base.at - side * shift + base.up * (if solo { 1.19 } else { 1.39 });
        let distance = arm.length();
        let angle = 2. * (wide * 500. / (room * distance)).atan().to_degrees();
        (aim + arm, aim, angle, 0., 0.181, 86., distance)
    } else if r.stage == Phase::Map {
        let base = w.frame(9.72, 0.);
        let theta = 1.986 + 0.19 * (r.clock * 0.52).sin();
        let eye = base.p(
            9.7 * theta.cos() + 4.09,
            4.493 + 0.67 * (r.clock * 0.72).cos(),
            -10.72 * theta.sin(),
        );
        (eye, base.p(3.008, 1.084, 0.617), 45., 0., -0.371, 74., 10.)
    } else if r.spectating(i) {
        // The driver over the line can watch their opponent, who still
        // has their own unobstructed view and normal controls.
        let view = r.from_the_rail(i, cars[1 - i].root.at, g.span * 0.001);
        (
            view.eye,
            view.target,
            view.field,
            0.,
            -0.02,
            89.,
            view.focus,
        )
    } else if w.id == 0 {
        let view = r.bedroom_view(i, g.span * 0.001, clearance);
        let tunnel = if p.x > 0. {
            band(w.wrap(p.d), w.fork, w.merge, 13.)
        } else {
            0.
        };
        (
            view.eye,
            view.target,
            view.field,
            view.roll,
            -0.072 + 0.10 * tunnel,
            83.,
            view.focus,
        )
    } else {
        let base = p.frame(w);
        let road = w.id < 3;
        let cam = p.follow;
        let speed = (if road && cam.ready {
            cam.speed
        } else {
            p.speed
        } / 37.)
            .clamp(0., 1.);
        let pull = if road {
            (cam.thrust * 0.041).clamp(-1., 1.)
        } else {
            0.
        };
        let turn = if road {
            cam.loose * 0.62 + cam.arc * 0.32 + cam.side * 0.062
        } else {
            0.
        };
        let alt = p.height;
        let fly = if w.id == 3 { 1. } else { 0. };
        let wet = if w.id == 4 { 1. } else { 0. };
        let surge = smooth(p.surge);
        let grid = if r.stage == Phase::Grid {
            smooth(r.countdown / 3.22)
        } else {
            0.
        };
        let shake = (p.stun * 0.134 + p.land * 0.231) * (r.clock * 94.).cos();
        let point = base.at + base.up * (p.rise(w) * 0.642 + fly * 0.22);
        let arm = 5.568
            + if road {
                -0.399 + 0.858 * speed + 0.545 * pull + 0.182 * cam.loose.abs()
            } else {
                speed * 0.637
            }
            + surge * 0.49
            + grid * 2.374
            + fly * 2.375
            + wet * 0.984;
        let offset = if road {
            cam.offset * 0.71 - turn
        } else {
            -p.dx * 0.057
        } + grid * (if i == 0 { 1.41 } else { -1.41 });
        let ramp = w
            .jumps
            .iter()
            .map(|j| {
                let x = (p.x - j.x).abs();
                let after = w.delta(j.lip, p.d);
                band(after, -3., 12., 6.74)
                    * (1. - smooth((x - j.half) / 1.07))
                    * (j.h - p.height).max(0.)
            })
            .fold(0., f32::max);
        let lift = 2.574
            + if road {
                0.086 + speed * 0.714 - pull * 0.268 + cam.loose.abs() * 0.36
            } else {
                speed * 0.84
            }
            + grid * 2.493
            + fly * 1.37
            + wet * 0.524
            + clearance
            + ramp * 0.612;
        let soft = w.route(p.d + 5.33, p.x, p.shortcut);
        let dir = base
            .forward
            .lerp(soft.forward, if road { 0.339 } else { 0.276 })
            .normalize_or(base.forward);
        let eye = point - dir * arm + base.up * (lift + shake) + base.right * offset;
        let target = point
            + dir * 3.06
            + base.up
                * (1.207 - clearance * 0.207 - ramp * 0.135
                    + alt * 0.104
                    + grid * 0.095
                    + fly * 0.14
                    + wet * 0.19)
            + base.right * (shake + turn * 0.519);
        let angle =
            55.8 + if road {
                -4.03 + speed * 11.46 + pull * 3.42
            } else {
                speed * 3.41
            } + 8.86 * surge
                + fly * 4.25
                + (820. / g.span - 1.).clamp(0., 0.65) * 16.;
        let roll = if road {
            (-cam.side * 0.00167 - cam.arc * 0.0105 - cam.loose * 0.019).clamp(-0.032, 0.032)
        } else {
            -p.dx * 0.0032 + p.bank * 0.076
        };
        (eye, target, angle, roll, -0.18, 83., arm + 1.)
    };
    let angle = angle.clamp(10.03, 149.5);
    g.aim(eye, target, roll);
    g.horizon = 500.;
    g.focus = 500. / (angle.to_radians() * 0.5).tan();
    g.haze = 0.00164;
    g.fog = v(0.914, 0.67, 0.462);
    let tray = matches!(r.stage, Phase::Box | Phase::Bench);
    g.near = if rig.is_some() {
        0.064
    } else if rear {
        if w.id == 3 { 3.08 } else { 1.46 }
    } else if inside {
        0.025
    } else if tray || r.stage == Phase::Map || r.shared_finish() {
        0.06
    } else if w.id == 3 {
        4.16
    } else {
        // Clear toys to either side as soon as the whole casting fits.
        // Leave extra room when the eye passes the underside of a jump.
        1.24 + 1.80 * smooth((p.height - 1.71) / 1.94)
    };
    // White paper reads warm under the bedroom window, cooler on the water.
    // These are linear camera gains. All UI paint is applied afterwards.
    let on_floor = r.stage == Phase::Box;
    let bedroom = on_floor || (!tray && w.id == 0);
    let (white, saturation, shade) = if on_floor {
        ([1.123, 1.008, 0.938], 1.145, 0.345)
    } else if bench {
        ([1.14, 0.99, 0.838], 1.15, 0.33)
    } else if bedroom {
        ([1.11, 1.014, 0.93], 1.135, 0.158)
    } else if w.id == 4 {
        ([1.046, 1.0, 0.951], 1.097, 0.233)
    } else if w.id == 2 {
        ([1.087, 1., 0.9], 1.154, 0.227)
    } else {
        ([1.13, 0.978, 0.831], 1.153, 0.327)
    };
    let night = if !tray && w.id == 0 {
        planetarium(w, p.d)
    } else {
        0.
    };
    let white = std::array::from_fn(|j| white[j] + night * [-0.212, 0.02, 0.318][j]);
    // Stop down toward the window. Use a broad angle and the distance
    // to the sill so that a passing chair leg cannot pump the exposure.
    // The two seats meter their own views, including the rear camera.
    let window = if bedroom && !tray {
        let facing = g.forward.dot(v(-0.91, 0., -0.415));
        let near = smooth((158. - eye.x) / 118.);
        smooth((facing - 0.4) / 0.57) * near * (1. - night)
    } else {
        0.
    };
    let ev = ev + night * 0.297 - window * 0.531;
    g.fog = g.fog.lerp(v(0.113, 0.158, 0.331), night);
    // Spend the shadow map on the road ahead during play. The bedroom's
    // daylight field and reflection grid already cover the whole room.
    let photo = crate::photo();
    let shadow_reach = if bedroom {
        if photo { reach.max(174.) } else { 64. }
    } else {
        reach
    };
    let mut camera = thrum::Pane3d::looking_at(eye.to_array(), target.to_array())
        .up(g.up.to_array())
        .fov(angle)
        .clip(g.near, 414.)
        .surfaces(
            if inside {
                0.411
            } else if on_floor {
                0.989
            } else {
                0.86
            },
            if bench {
                0.19
            } else if bedroom {
                0.
            } else if w.id == 4 {
                0.176
            } else {
                0.044
            },
        )
        // The boards top out 3 mm below the tyre contact datum. The
        // bevels fade into each seam, leaving the raised tape uncoated.
        .polished_floor(-0.003, 0.008, 0.447, if bedroom { 0.775 } else { 0. })
        .floor_grain(17, [8.14, 14.233], if bedroom { 0.424 } else { 0. })
        .integrate_sun(photo && bedroom)
        .daylight(
            if bedroom { 1. } else { 0. },
            if bedroom { 0.641 } else { 0. },
        )
        .smooth_edges(if bedroom { 0.82 } else { 0.416 })
        .shadows(shadow_reach)
        .sun_cascades(if photo && (tray || bedroom) { 2 } else { 1 })
        .exposure(
            ev + if tray {
                0.156
            } else if bedroom {
                0.607
            } else {
                0.129
            } - twilight(r) * 0.96,
        )
        .colour_balance(white, saturation)
        .highlight_rolloff(if bench {
            0.605
        } else if tray {
            0.612
        } else if bedroom {
            0.969
        } else {
            0.774
        })
        .vignette(shade)
        .focus(
            lens,
            if inside {
                0.00032
            } else if r.stage == Phase::Bench {
                0.0135
            } else if tray {
                0.0088
            } else {
                if w.id == 0 && r.stage == Phase::Map {
                    0.0084
                } else if w.id == 0 {
                    0.00289
                } else {
                    0.0071
                }
            },
        )
        .mist(
            [0.56, 0.355, 0.167],
            if tray {
                0.0
            } else if bedroom {
                0.000159
            } else {
                0.00052
            },
        );
    if !inside && !tray && r.stage != Phase::Map && !r.shared_finish() && !r.spectating(i) {
        let k = p.speed / 41.;
        camera = camera.zoom_blur((0.152 + smooth(p.surge) * 0.641) * k * k);
    }
    if !tray && w.id == 4 {
        camera = camera.water(0., r.clock, 289.)
    }
    let ok = d.pane(area, camera);
    debug_assert!(ok);
    let coverage = if tray
        || r.shared_finish()
        || r.stage == Phase::Map
        || (clean && rig.is_some() && p.speed == 0.)
    {
        [1.; crate::race::SLOTS]
    } else {
        traffic_coverage(
            g,
            cars,
            if r.spectating(i) { 1 - i } else { i },
            w.id,
            inside,
        )
    };
    car::glass_in_view(
        d,
        cars,
        eye,
        if tray || bench { 0 } else { w.id },
        coverage,
        bench.then_some(&r.bench),
    );
    coverage
}

pub fn preview(r: &mut Race, v: &str) -> bool {
    let mut params = v.split(',');
    let mode = params.next().unwrap_or("");
    // Every scripted two-seat scene opts in, just as a second driver does.
    r.cpu = matches!(
        mode,
        "" | "box" | "tapes" | "bench" | "toy" | "drive" | "album"
    );
    let mut num = |base: f32| params.next().and_then(|p| p.parse().ok()).unwrap_or(base);
    if mode == "bench" || mode == "toy" {
        r.stage = Phase::Bench;
        r.bench = crate::race::Bench::open(0);
        r.kit[0] = Kit::new(num(0.) as usize % 6);
        r.bench.yaw = num(0.83);
        r.bench.pitch = num(0.327);
        r.bench.lights = num(0.) > 0.5;
        let bump = num(0.);
        r.bench.inside = num(0.) > 0.5;
        r.bench.springs.lift = if r.bench.lights { 1. } else { 0. };
        if bump > 0. {
            r.bench.lifted = (bump - 1.) as usize;
            r.bench.bump = 1.;
            for _ in 0..57 {
                r.bench.tick(
                    r.kit[0].toy,
                    crate::race::Input::default(),
                    crate::race::Input::default(),
                );
            }
        }
        r.bench.dim = num(0.).clamp(0., 1.);
        r.bench.evening = r.bench.dim > 0.5;
        r.bench.springs.brake = num(0.).clamp(0., 1.);
        let amount = num(0.).clamp(0., 1.);
        for j in 0..Bench::panel_count(r.kit[0].toy) {
            r.bench.stroke[j] = num(amount).clamp(0., 1.);
            r.bench.latches[j] = r.bench.stroke[j] > 0.5;
        }
        return mode == "toy";
    }
    if mode == "box" {
        return true;
    }
    if mode.is_empty() {
        return false;
    }
    if mode == "tapes" {
        r.radio.open();
        r.radio.record = num(0.) as usize % 7;
        r.radio.row = num(0.) as usize % 5;
        return false;
    }
    if mode == "select" {
        r.kit[0] = Kit::new(num(3.) as usize % 6);
        r.kit[1] = Kit::new(num(4.) as usize % 6);
        r.kit[0].ready = true;
        return false;
    }
    if matches!(mode, "family" | "portrait" | "paddock") {
        // Still photographs of the real road mesh and rigged game cars.
        // No HUD, camera occlusion fade, or substitutions from the authoring set.
        r.course = 0;
        r.cpu = true;
        r.field = crate::race::SLOTS;
        r.extras = mode != "portrait";
        r.start(true);
        r.stage = Phase::Run;
        let toy = |t: usize| {
            if t >= 6 {
                Kit::guest((t - 6) % 14)
            } else {
                Kit::new(t)
            }
        };
        let featured = num(0.) as usize;
        let at = num(16.);
        let lane = num(0.);
        let scale = num(1.);
        let second = num(1.) as usize;
        let behind = num(-52.);
        let side = num(3.14);
        r.clock = 1.718;
        r.elapsed = 6.71;
        r.paw_clock = num(1.088);
        r.paw_lap = 0;
        let w = r.track();
        let card = [
            0, 3, 4, 19, 16, 1, 6, 2, 11, 13, 9, 10, 7, 17, 5, 8, 12, 15, 14, 18,
        ];
        for i in 0..r.active() {
            let (id, delta, x) = if mode == "portrait" {
                if i == 0 {
                    (featured, 0., lane)
                } else {
                    (second, behind, side)
                }
            } else {
                let row = i / 5;
                let x = [0., -5.22, 5.22, -2.61, 2.61][i % 5];
                (
                    card[(i + featured) % 20],
                    -(row as f32) * 3.925 * scale,
                    lane + x,
                )
            };
            let k = toy(id);
            r.kit[i] = k;
            let p = &mut r.players[i];
            p.d = at + delta;
            p.x = x;
            p.height = w.ramp(w.wrap(p.d), p.x);
            p.climbing = p.height > 0.;
            p.place = i + 1;
            p.speed = 0.;
            if w.inside(w.wrap(p.d)) {
                p.route = p.x.signum() as i8
            }
            p.repose(w, k);
        }
        return true;
    }

    r.course = (num(0.) as usize) % 5;
    if matches!(mode, "results20" | "grid20" | "map20") {
        r.field = crate::race::SLOTS;
    }
    let mode = match mode {
        "results20" => "results",
        "grid20" => "grid",
        "map20" => "map",
        _ => mode,
    };
    r.map = r.course;
    r.kit[0] = Kit::new(num(0.) as usize % 6);
    r.kit[1] = Kit::new(num(1.) as usize % 6);
    r.start(true);
    if mode == "map" {
        r.stage = Phase::Map;
        return false;
    }
    r.stage = Phase::Run;
    r.clock = 1.78;
    r.elapsed = 8.67;
    let at = num(7.);
    let lane = num(-1.78);
    let other = num(at - 2.85);
    let right = num(2.);
    r.paw_clock = num(0.803);
    r.bridge_clock = num(1.753);
    r.paw_release = num(-1.);
    r.leader = 1;
    r.paw_lap = 0;
    r.bridge_lap = 0;
    let w = r.track();
    let field = r.active();
    for (i, p) in r.players[..field].iter_mut().enumerate() {
        if i >= 8 {
            p.place = i + 1;
            continue;
        }
        p.d = [
            at,
            other,
            at + 11.04,
            at + 15.353,
            at - 24.,
            at - 34.,
            at - 27.,
            at - 31.,
        ][i];
        p.x = [lane, right, 1.11, -2.899, 3.8, -1.7, -3.3, 1.3][i];
        // Even posed screenshots should touch the course at their four contact patches.
        p.height = w.ramp(w.wrap(p.d), p.x);
        p.climbing = p.height > 0.;
        if p.climbing {
            let slope = (p.height - w.ramp(w.wrap(p.d - 0.178), p.x)) / 0.178;
            p.angle = slope.atan();
        }
        p.speed = 25.;
        p.fuel = 0.768;
        p.place = i + 1;
        if w.inside(w.wrap(p.d)) {
            p.route = p.x.signum() as i8
        }
        if mode == "boost" && i == 0 {
            p.fuel = 0.;
            p.bursts = 1;
            p.burn = true;
            p.boost_age = 0.9;
            p.surge = 1.;
            p.speed = 40.51;
        }
        if mode == "lamps" {
            p.springs.brake = 1.;
        }
        if mode == "lit" || mode == "lamps" || p.x > 0. && p.route != 0 {
            p.lights = true;
            p.springs.lift = 1.
        }
        if mode == "launch" && i == 0 {
            p.height = 3.7;
            p.angle = 0.18;
            p.vy = 9.;
            p.air = 0.31;
        }
        p.repose(w, r.kit[i]);
    }
    if mode == "snooze" {
        r.morning.snoozed = Some(r.elapsed - 0.21);
        r.paw_clock = -1.;
    }
    if mode == "train" {
        r.train.lap = num(0.) as i32;
        r.train.time = num(2.12);
    }
    if mode == "drive" {
        // A tracking take uses the actual race update, including controller
        // samples and tyre marks. Only the starting point and camera are staged.
        r.extras = false;
        r.leader = 0;
        let _ = num(1.); // Keep the reserved field in historical camera takes.
        r.kit[0].firm = num(0.) > 0.5;
        let speed = num(22.).clamp(0., 41.);
        for (j, p) in r.players[..2].iter_mut().enumerate() {
            p.speed = speed;
            p.fuel = 1.;
            p.repose(w, r.kit[j]);
        }
        return true;
    }
    if mode == "dash" || mode == "dashcam" {
        r.onboard = [true; 2];
    }
    if mode == "rear" || mode == "reverse" {
        for seat in &mut r.prev {
            seat.rear = true;
        }
    }
    if mode == "grid" {
        r.start(true);
        r.countdown = 2.415;
    }
    if mode == "pause" || mode == "music" {
        r.pause();
        if mode == "music" {
            r.radio.open();
            r.radio.row = 1;
        }
    }
    if mode == "results" {
        r.stage = Phase::Results;
        r.wins = [2, 1];
        r.hold = 1.0;
        r.winner = Some(0);
        r.players[0].finish = Some(42.617);
        r.players[1].finish = Some(42.874);
        r.players[2].finish = Some(43.071);
        r.players[3].finish = Some(43.495);
        r.total[..4].copy_from_slice(&[5, 3, 2, 1]);
        for i in 4..r.active() {
            r.players[i].finish = Some(43.6 + 0.294 * (i - 4) as f32);
        }
    }
    matches!(
        mode,
        "album" | "photo" | "lit" | "lamps" | "dash" | "reverse"
    )
}
