//! Keyboard input is sampled once, before controller assignment. In solo both
//! direction clusters belong to the same person. On the shared workbench the
//! arrows always operate the hinges, even if the second player opened it.
use crate::race::{Input, Phase, Race};

macro_rules! layout {
    ($declare:ident) => {
        $declare! {
            w W, a A, s S, d D, q Q, e E, f F, h H, r R, c C, v V, b B,
            up Up, left Left, down Down, right Right, j J, k K, l L, u U,
            i I, o O, y Y, m M, p P, g G, shift Shift, space Space, enter Enter,
            escape Escape, tab Tab, one Digit1, two Digit2
        }
    };
}
#[allow(unused_imports)]
pub(crate) use layout;

macro_rules! snapshot {
    ($($name:ident $binding:ident),*) => {
        #[derive(Default)]
        pub(crate) struct Keys { $(pub $name: Tap,)* }
    }
}
layout!(snapshot);

#[derive(Clone, Copy, Default)]
pub(crate) struct Tap {
    pub held: bool,
    pub pressed: bool,
}

impl Tap {
    fn down(self) -> bool {
        self.held || self.pressed
    }
    fn axis(self) -> f32 {
        f32::from(self.down())
    }
}

impl Keys {
    pub fn read(&self, r: &Race) -> ([Input; 2], [bool; 2], [bool; 2]) {
        let k = self;
        let racing = matches!(r.stage, Phase::Grid | Phase::Run);
        let bench = r.stage == Phase::Bench;
        let tray = r.stage == Phase::Box && !r.radio.open;
        let flying = r.course == 3 && racing;
        let solo = r.humans() == 1;
        // A held accelerator must not become a fresh "up" when a menu opens.
        let direction = |a: Tap| {
            if racing || bench {
                a.axis()
            } else {
                f32::from(a.pressed)
            }
        };
        let cluster = |left: Tap, right: Tap, up: Tap, down: Tap| {
            (
                direction(right) - direction(left),
                direction(up) - direction(down),
            )
        };
        let wasd = cluster(k.a, k.d, k.w, k.s);
        let arrows = cluster(k.left, k.right, k.up, k.down);
        let mut input = [Input::default(); 2];
        let mut horns = [false; 2];
        if bench {
            let owner = r.bench.owner;
            input[owner] = Input {
                x: wasd.0,
                y: wasd.1,
                digital: k.a.down() || k.d.down(),
                panel: [arrows.0 as i8, arrows.1 as i8],
                a: k.space.down() || k.enter.down() || owner == 1 && k.k.down(),
                setup: k.g.down(),
                lights: k.h.down(),
                view: k.c.down(),
                rear: k.v.down(),
                previous: k.q.down(),
                gear: k.e.down(),
                springs: k.shift.down(),
                inspect: k.b.down() || owner == 1 && k.i.down(),
                ..Default::default()
            };
            horns[owner] = k.f.down() || owner == 1 && k.l.down();
        } else {
            // Prefer a directional key over the neutral cluster. Opposite
            // directions cancel instead of doubling steering or the throttle.
            let both = |a: f32, b: f32| (a + if solo { b } else { 0. }).clamp(-1., 1.);
            let steer = both(wasd.0, arrows.0);
            let gas = if flying {
                k.e.axis()
            } else {
                both(k.w.axis(), k.up.axis())
            };
            let brake = if flying {
                k.g.axis()
            } else {
                both(k.s.axis(), k.down.axis()).max(k.shift.axis())
            };
            input[0] = Input {
                x: steer,
                digital: k.a.down() || k.d.down() || solo && (k.right.down() || k.left.down()),
                y: both(wasd.1, arrows.1),
                gas,
                brake,
                a: k.space.down() || solo && k.enter.down(),
                lights: k.h.down(),
                view: k.c.down(),
                rear: k.v.down(),
                previous: if racing { k.r.down() } else { k.q.down() },
                gear: !racing && k.e.down(),
                setup: !racing && k.tab.down(),
                inspect: tray && k.b.down(),
                north: tray && if solo { k.two.pressed } else { k.one.pressed },
                ..Default::default()
            };
            horns[0] = k.f.down();
            if !solo {
                input[1] = Input {
                    x: arrows.0,
                    y: arrows.1,
                    digital: k.left.down() || k.right.down(),
                    gas: if flying { k.l.axis() } else { k.up.axis() },
                    brake: if flying {
                        k.m.axis()
                    } else {
                        k.down.axis().max(k.j.axis())
                    },
                    a: k.enter.down() || k.k.down(),
                    lights: k.y.down(),
                    view: k.i.down(),
                    rear: k.o.down(),
                    previous: if racing { k.u.down() } else { k.j.down() },
                    gear: !racing && k.l.down(),
                    setup: !racing && k.m.down(),
                    inspect: tray && k.i.down(),
                    ..Default::default()
                };
                horns[1] = if flying { k.j.down() } else { k.l.down() };
            }
        }
        let typed = std::array::from_fn(|i| {
            let a = input[i];
            a.x != 0.
                || a.y != 0.
                || a.gas > 0.
                || a.brake > 0.
                || a.a
                || a.b
                || a.lights
                || a.inspect
                || a.setup
                || a.view
                || a.gear
                || a.previous
                || a.springs
                || a.rear
                || horns[i]
                || a.panel != [0, 0]
        });
        // These are shared, so neither should change a keyboard/pad pair.
        // One press only, even when held into the following menu.
        input[0].pause = k.p.down() || k.escape.pressed && racing;
        if k.escape.pressed && !racing {
            let second = tray && !solo && !r.kit[0].ready && r.kit[1].ready;
            input[usize::from(second)].b = true;
        }
        (input, horns, typed)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const KEY: Tap = Tap {
        pressed: true,
        held: true,
    };
    const HOLD: Tap = Tap {
        pressed: false,
        held: true,
    };

    fn tap(r: &mut Race, k: Keys) {
        r.tick(k.read(r).0);
        r.tick([Input::default(); 2]);
    }

    #[test]
    fn one_seat_owns_both_clusters_all_the_way_to_the_grid() {
        let mut r = Race::default();
        assert_eq!((r.humans(), r.active()), (1, 8));
        let other = r.kit[1];
        tap(
            &mut r,
            Keys {
                right: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.kit[0].toy, 1);
        tap(
            &mut r,
            Keys {
                s: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.kit[0].toy, 4);
        assert_eq!(r.kit[1], other);
        tap(
            &mut r,
            Keys {
                enter: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.stage, Phase::Map);
        tap(
            &mut r,
            Keys {
                escape: KEY,
                ..Default::default()
            },
        );
        assert_eq!((r.humans(), r.stage, r.kit[0].toy), (1, Phase::Box, 4));
        tap(
            &mut r,
            Keys {
                space: KEY,
                ..Default::default()
            },
        );
        tap(
            &mut r,
            Keys {
                enter: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.stage, Phase::Grid);
        for k in [
            Keys {
                w: HOLD,
                a: HOLD,
                space: HOLD,
                ..Default::default()
            },
            Keys {
                up: HOLD,
                left: HOLD,
                space: HOLD,
                ..Default::default()
            },
            Keys {
                up: HOLD,
                w: HOLD,
                left: HOLD,
                a: HOLD,
                space: HOLD,
                ..Default::default()
            },
        ] {
            let ([p, q], _, typed) = k.read(&r);
            assert_eq!(typed, [true, false]);
            assert_eq!(
                (p.x, p.gas, p.a, q.x, q.gas, q.a),
                (-1., 1., true, 0., 0., false)
            );
        }
    }

    #[test]
    fn an_idle_pad_cannot_interfere_and_join_does_not_confirm_a_car() {
        let mut r = Race::default();
        let z = Input::default();
        let other = Input {
            x: 1.,
            pause: true,
            inspect: true,
            ..z
        };
        let go = Input { a: true, ..z };
        let cars = [r.kit[0], r.kit[1]];
        r.tick([z, other]);
        assert_eq!(r.stage, Phase::Box);
        assert!(!r.radio.open);
        assert_eq!(cars, r.kit[..2]);
        r.tick([go, go]);
        assert_eq!((r.humans(), r.stage), (2, Phase::Box));
        for _ in 0..15 {
            r.tick([go, go]);
        }
        assert!(!r.kit[0].ready && !r.kit[1].ready);
        r.tick([z; 2]);
        r.tick([z, Input { b: true, ..z }]);
        assert_eq!(r.humans(), 1);
        r.tick([go, z]);
        r.tick([z, z]);
        r.tick([go, z]);
        r.tick([z, other]);
        assert_eq!(r.stage, Phase::Grid);
        r.tick([z, z]);
        for _ in 0..390 {
            r.tick([z, other]);
        }
        assert_eq!((r.stage, r.humans()), (Phase::Run, 1));
        assert!(r.players[0].speed < 0.1);
    }

    #[test]
    fn sharing_the_keyboard_separates_ready_pedals_horns_and_recovery() {
        let mut r = Race::default();
        tap(
            &mut r,
            Keys {
                two: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.humans(), 2);
        tap(
            &mut r,
            Keys {
                d: KEY,
                down: KEY,
                ..Default::default()
            },
        );
        assert_eq!((r.kit[0].toy, r.kit[1].toy), (1, 4));
        tap(
            &mut r,
            Keys {
                enter: KEY,
                ..Default::default()
            },
        );
        assert!(r.kit[1].ready && !r.kit[0].ready);
        tap(
            &mut r,
            Keys {
                escape: KEY,
                ..Default::default()
            },
        );
        assert!(!r.kit[1].ready);
        tap(
            &mut r,
            Keys {
                one: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.humans(), 1);
        tap(
            &mut r,
            Keys {
                two: KEY,
                ..Default::default()
            },
        );
        tap(
            &mut r,
            Keys {
                space: KEY,
                enter: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.stage, Phase::Map);
        tap(
            &mut r,
            Keys {
                enter: KEY,
                ..Default::default()
            },
        );
        assert_eq!(r.stage, Phase::Grid);
        for (seat, k) in [
            Keys {
                space: KEY,
                w: KEY,
                d: KEY,
                f: KEY,
                r: KEY,
                ..Default::default()
            },
            Keys {
                k: KEY,
                up: KEY,
                right: KEY,
                l: KEY,
                u: KEY,
                ..Default::default()
            },
        ]
        .into_iter()
        .enumerate()
        {
            let (a, h, t) = k.read(&r);
            assert_eq!(t, h);
            assert!(t[seat] && !t[1 - seat]);
            assert_eq!((a[seat].gas, a[seat].x, a[seat].brake), (1., 1., 0.));
            assert!(a[seat].a && a[seat].previous);
        }
        let k = Keys {
            escape: KEY,
            ..Default::default()
        };
        r.tick(k.read(&r).0);
        assert_eq!(r.stage, Phase::Pause);
        let held = Keys {
            escape: HOLD,
            ..Default::default()
        };
        for _ in 0..30 {
            r.tick(held.read(&r).0);
        }
        assert_eq!(r.stage, Phase::Pause);
        tap(&mut r, k);
        assert_eq!(r.stage, Phase::Grid);
    }

    #[test]
    fn the_shared_bench_has_one_layout_and_does_not_move_the_other_selector() {
        for seat in 0..2 {
            let mut r = Race::two_players();
            let other = r.kit[1 - seat];
            let key = if seat == 0 {
                Keys {
                    b: KEY,
                    ..Default::default()
                }
            } else {
                Keys {
                    i: KEY,
                    ..Default::default()
                }
            };
            tap(&mut r, key);
            assert_eq!((r.bench.owner, r.stage), (seat, Phase::Bench));
            let (a, _, t) = Keys {
                right: KEY,
                w: HOLD,
                ..Default::default()
            }
            .read(&r);
            assert_eq!((a[seat].x, a[seat].y, a[seat].panel), (0., 1., [1, 0]));
            assert!(t[seat] && !t[1 - seat]);
            tap(
                &mut r,
                Keys {
                    b: KEY,
                    ..Default::default()
                },
            );
            assert!(r.bench.all(r.kit[seat].toy));
            tap(
                &mut r,
                Keys {
                    e: KEY,
                    ..Default::default()
                },
            );
            tap(
                &mut r,
                Keys {
                    escape: KEY,
                    ..Default::default()
                },
            );
            assert_eq!((r.stage, r.kit[1 - seat]), (Phase::Box, other));
        }
    }
}
