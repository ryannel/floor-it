//! The public Thrum scene owns every mesh. The screen only dresses their transforms.
use crate::art::{places::*, toys::*};
use thrum::prelude::*;
mod fleet;
mod folds;
mod guests;
pub const GUEST_STRIDE: usize = 36;
pub const GUEST_END: usize = 900 + GUEST_STRIDE * guests::CARS.len();
#[derive(Component)]
pub struct Item(pub u32);
#[derive(Component)]
pub struct Source(pub u32);
#[derive(Component)]
pub struct Fairy;
pub fn world(scene: &mut Scene) {
    scene.on_enter(init);
}
fn init(mut e: Entities) {
    use crate::art::motors::BUTTON_IDLE;
    // Fixed pools of light under the bed. These share the scenery, so a car
    // passing the other driver never takes its light away.
    for (tint, x, y, z) in [
        (0xffb867, 81.68, 6.31, -59.13),
        (0xff9933, 83.36, 8.82, -64.64),
        (0xffbf68, 81.93, 3.12, -65.83),
        (0xffca74, 84.92, 3.07, -68.42),
        (0xff9f4b, 91.66, 7.07, -59.67),
        (0xffc577, 75.21, 6.45, -62.49),
        (0xffb561, 63.39, 6.76, -65.31),
        (0xffb76b, 43.26, 6.53, -66.92),
        (0xffb557, 105.75, 6.62, -64.31),
        (0x4ab3ff, 124., 5.61, -32.4),
        (0x8ddfff, 103., 5.46, -32.9),
        (0x4f87ff, 87., 5.81, -31.89),
        (0xefa438, 116., 9.84, -14.1),
        (0x90f9ff, 93., 9.84, -12.98),
        (0x447edf, 67., 8.11, -16.73),
    ] {
        e.spawn((
            Transform3d::at(x, y, z),
            Light3d::point(Color::hex(tint), 14).lumens(1_244_000),
            Fairy,
        ));
    }
    // The local view assigns recordings, gains and positions to a small,
    // fixed pool, including when both drivers choose the very same chassis.
    for j in 0..18 {
        for seat in 0..2 {
            e.spawn((
                Transform3d::at(seat * 2 - 1, 0, -2),
                Source(2 * j as u32 + seat as u32),
                Sound::looping(BUTTON_IDLE).radius(15),
            ));
        }
    }
    // Seven shared motors cover an eight-car grid even in solo play.
    for j in 1..8 {
        e.spawn((
            Transform3d::at(0, 0, -2),
            Source(36 + j),
            Sound::looping(BUTTON_IDLE).radius(15),
        ));
    }
    // A single, unplaced stereo field around both players.
    e.spawn((
        Source(36),
        Sound::looping(crate::art::roomsound::BEDROOM).everywhere(),
    ));
    use crate::art::moving::{CRADLE, ROLLER, STAND};
    e.spawn((Transform3d::ORIGIN, Model::new(STAND), Item(740)));
    for k in 0..4 {
        e.spawn((Transform3d::ORIGIN, Model::new(CRADLE), Item(741 + k)));
        for j in 0..2 {
            e.spawn((
                Transform3d::ORIGIN,
                Model::new(ROLLER),
                Item(745 + 2 * k + j),
            ));
        }
    }
    // The two nearby wheels share a single model. The six small wheels remain
    // in the exterior casts and are hidden only for drivers in their seats.
    for seat in 0..2 {
        e.spawn((
            Transform3d::ORIGIN,
            Model::new(crate::art::moving::HANDWHEEL),
            Item(753 + seat),
        ));
    }
    // The two players can pick the very same toy. Guest cars fill distinct spare slots.
    // The rolling road has a single occupant. Spawn one copy of each detailed
    // body, and keep the two race copies merged for split screen.
    for (k, parts) in fleet::BENCH.iter().enumerate() {
        for (j, part) in parts.iter().enumerate() {
            e.spawn((
                Transform3d::ORIGIN,
                Model::new(*part),
                Item((800 + k * 10 + j) as u32),
            ));
        }
    }
    for (k, set) in guests::CARS.iter().enumerate() {
        let mut part = 0;
        let tandem = guests::TANDEM[k];
        for (&m, count) in set.iter().zip([
            1,
            4,
            4,
            4,
            4,
            1,
            1,
            1,
            if tandem || guests::RIM_PAIR[k] { 2 } else { 1 },
            // Upper wishbones, oil barrels and polished rods.
            4,
            4,
            4,
        ]) {
            for _ in 0..count {
                e.spawn((
                    Transform3d::ORIGIN,
                    Model::new(m),
                    Item((900 + k * GUEST_STRIDE + part) as u32),
                ));
                part += 1;
            }
        }
        if tandem {
            // The two trailing tyres reuse the mesh and the central spring mounts.
            for j in [22, 23] {
                e.spawn((
                    Transform3d::ORIGIN,
                    Model::new(set[1]),
                    Item((900 + k * GUEST_STRIDE + j) as u32),
                ));
            }
        }
    }
    for (k, set) in fleet::CARS.into_iter().enumerate() {
        for copy in 0..2 {
            let mut part = 0;
            for (m, how_many) in set.into_iter().zip([1, 4, 4, 4, 4, 1, 1, 1]) {
                for _ in 0..how_many {
                    e.spawn((
                        Transform3d::ORIGIN,
                        Model::new(m),
                        Item((k * 100 + copy * 24 + part) as u32),
                    ));
                    part += 1;
                }
            }
            if k == 4 {
                e.spawn((
                    Transform3d::ORIGIN,
                    Model::new(LIFT),
                    Item((k * 100 + copy * 24 + 20) as u32),
                ));
                e.spawn((
                    Transform3d::ORIGIN,
                    Model::new(LENS4),
                    Item((k * 100 + copy * 24 + 21) as u32),
                ));
            }
        }
    }
    for (k, m) in [
        TRAY,
        BEDROOM,
        FORT,
        MARMALADE,
        TEDDY,
        crate::art::moving::PAW,
        SHORTCUT,
        crate::art::moving::BRIDGE,
    ]
    .into_iter()
    .enumerate()
    {
        e.spawn((Transform3d::ORIGIN, Model::new(m), Item(600 + k as u32)));
    }
    for (k, m) in [KITCHEN, LAWN, SKYROOM, TUB].into_iter().enumerate() {
        e.spawn((Transform3d::ORIGIN, Model::new(m), Item(618 + k as u32)));
    }
    use crate::art::moving::{BEACHBALL, DUCKLING, GOLDRING, PINKLADY, SPRINKLER};
    // The slot order follows playthings::course_toys. A single real mesh
    // feeds lights and shadows for both cameras, even in a photo finish.
    let props = [
        PINKLADY, SPRINKLER, BEACHBALL, GOLDRING, DUCKLING, DUCKLING, DUCKLING,
    ];
    for (j, m) in props.into_iter().enumerate() {
        e.spawn((Transform3d::ORIGIN, Model::new(m), Item(630 + j as u32)));
    }
    use crate::art::moving::{CUBEI, CUBEN, CUBEW};
    for (i, m) in [CUBEN, CUBEI, CUBEW, CUBEN, CUBEI, CUBEW]
        .into_iter()
        .enumerate()
    {
        e.spawn((Transform3d::ORIGIN, Model::new(m), Item(860 + i as u32)));
    }
    use crate::art::moving::{FOLDLEFT, FOLDRIGHT};
    for (i, [_, _, _, turn, _]) in folds::FOLDS.into_iter().enumerate() {
        let card = if turn > 0. { FOLDRIGHT } else { FOLDLEFT };
        e.spawn((Transform3d::ORIGIN, Model::new(card), Item(760 + i as u32)));
    }
    use crate::art::moving::{LETTERS, PUFFER, RAILWHEEL};
    for (j, m) in [MOON, STATION, TOWN, PUFFER, LETTERS]
        .into_iter()
        .enumerate()
    {
        e.spawn((Transform3d::ORIGIN, Model::new(m), Item(640 + j as u32)));
    }
    for j in 0..8 {
        e.spawn((Transform3d::ORIGIN, Model::new(RAILWHEEL), Item(645 + j)));
    }
    for (i, m) in [
        ALARM,
        ARCADE,
        MIXTAPE,
        crate::art::moving::TAPEHUB,
        crate::art::moving::TAPEHUB,
    ]
    .into_iter()
    .enumerate()
    {
        e.spawn((Transform3d::ORIGIN, Model::new(m), Item(653 + i as u32)));
    }
    use crate::art::flight::*;
    // Each player may use the same paint. A shared axle pin keeps all the moving pieces interchangeable.
    let toys = [
        WING0, WING1, WING2, WING3, WING4, WING5, BOAT0, BOAT1, BOAT2, BOAT3, BOAT4, BOAT5,
    ];
    for (j, m) in toys.into_iter().enumerate() {
        for copy in 0..2 {
            e.spawn((
                Transform3d::ORIGIN,
                Model::new(m),
                Item(700 + 2 * j as u32 + copy),
            ));
        }
    }
    for (j, m) in [SPINNER, RUDDER, CLOCKWORK].into_iter().enumerate() {
        for seat in 0..4 {
            e.spawn((
                Transform3d::ORIGIN,
                Model::new(m),
                Item(724 + 4 * j as u32 + seat),
            ));
        }
    }
    for i in 0..10 {
        e.spawn((
            Transform3d::ORIGIN,
            Model::new(crate::art::moving::DOMINO),
            Item(608 + i),
        ));
    }
}
