//! Which pair of hands goes with which car. Keep pad identity separate
//! from the last set of buttons used. A pad lying on the table shouldn't
//! hide the keys you are driving with or inherit your friend's toy.
use crate::race::{Phase, Race};

pub struct Players<I> {
    ids: [Option<I>; 2],
    keys: [bool; 2],
    lost: [bool; 2],
}

impl<I> Default for Players<I> {
    fn default() -> Self {
        Self {
            ids: [None, None],
            keys: [false; 2],
            lost: [false; 2],
        }
    }
}

impl<I: Copy + Eq> Players<I> {
    pub fn pad(&self, i: usize) -> Option<I> {
        self.ids[i].filter(|_| !self.keys[i])
    }
    pub fn labels(&self) -> [bool; 2] {
        std::array::from_fn(|i| self.pad(i).is_some())
    }
    pub fn seat(&self, id: I) -> Option<usize> {
        self.ids.iter().position(|v| *v == Some(id))
    }
    pub fn pad_used(&mut self, i: usize) {
        self.keys[i] = false;
    }
    pub fn missing(&self, i: usize) -> bool {
        self.lost[i]
    }
    /// Return true when this sample has just paused a live race.
    /// A pad that comes back has a new device ID. Its old *seat* is
    /// reserved until it is replaced or someone takes over on keys.
    pub fn arrange<Devices: Iterator<Item = I>>(
        &mut self,
        r: &mut Race,
        devices: impl Fn() -> Devices,
        typed: [bool; 2],
    ) -> bool {
        let phase = r.stage;
        for (i, pressed) in typed.into_iter().enumerate() {
            if pressed {
                self.keys[i] = true;
                self.lost[i] = false;
            }
            if self.ids[i].is_some_and(|id| !devices().any(|d| d == id)) {
                self.ids[i] = None;
                if !self.keys[i] && i < r.humans() {
                    self.lost[i] = true;
                    if phase == Phase::Box {
                        r.kit[i].ready = false;
                    } else if r.players[i].finish.is_none() {
                        r.pause();
                    }
                }
            }
        }
        // In the box a sole pad starts on P1. Either keyboard cluster can
        // claim its car first. Once someone is ready, keep the arrangement.
        if phase == Phase::Box
            && !r.radio.open
            && !r.kit[..2].iter().any(|k| k.ready)
            && devices().count() == 1
            && let Some(id) = devices().next()
        {
            let wants = if r.cpu || typed == [false, true] {
                Some(0)
            } else if typed == [true, false] || self.keys == [true, false] {
                // The keyboard may have picked a car before inviting a friend.
                Some(1)
            } else {
                None
            };
            if let Some(i) = wants {
                self.ids = [None; 2];
                self.ids[i] = Some(id);
                self.lost[i] = false;
            }
        }
        for id in devices() {
            if self.seat(id).is_some() {
                continue;
            }
            let next = (0..2)
                .filter(|&i| self.ids[i].is_none())
                .min_by_key(|&i| (i >= r.humans(), !self.lost[i], self.keys[i], i));
            if let Some(i) = next {
                self.ids[i] = Some(id);
                self.lost[i] = false;
            }
        }
        phase != Phase::Pause && r.stage == Phase::Pause
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::race::Input;

    const NONE: [bool; 2] = [false; 2];
    fn join(r: &mut Race, p: &mut Players<u8>, ids: &[u8], keys: [bool; 2]) -> bool {
        p.arrange(r, || ids.iter().copied(), keys)
    }

    #[test]
    fn inviting_a_friend_after_solo_browsing_gives_them_the_spare_pad() {
        let mut r = Race::default();
        let mut seats = Players::default();
        join(&mut r, &mut seats, &[9], [true, false]);
        assert_eq!(seats.seat(9), Some(0));
        r.tick([
            Input {
                north: true,
                ..Default::default()
            },
            Input::default(),
        ]);
        join(&mut r, &mut seats, &[9], NONE);
        assert_eq!(seats.pad(1), Some(9));
        assert_eq!(seats.labels(), [false, true]);
        r.tick([Input::default(); 2]);
        r.tick([
            Input {
                north: true,
                ..Default::default()
            },
            Input::default(),
        ]);
        join(&mut r, &mut seats, &[9], NONE);
        assert_eq!(seats.seat(9), Some(0));
        seats.pad_used(0);
        assert_eq!(seats.labels(), [true, false]);
    }
    #[test]
    fn one_controller_can_race_either_keyboard_cluster_and_come_back_to_its_toy() {
        for seat in 0..2 {
            let keys = [seat == 1, seat == 0];
            let mut r = Race::two_players();
            let mut p = Players::default();
            join(&mut r, &mut p, &[], keys);
            join(&mut r, &mut p, &[8], NONE);
            assert_eq!(p.pad(seat), Some(8));
            assert_eq!(p.pad(1 - seat), None);
            r.start(true);
            assert!(join(&mut r, &mut p, &[], keys));
            assert!(p.missing(seat));
            assert!(!p.missing(1 - seat));
            assert_eq!(r.stage, Phase::Pause);
            assert!(!join(&mut r, &mut p, &[12], NONE));
            assert_eq!(p.pad(seat), Some(12));
            assert_eq!(p.seat(12), Some(seat));
            assert!(!p.missing(seat));
            assert_eq!(r.stage, Phase::Pause);
            r.tick([
                Input {
                    pause: true,
                    ..Default::default()
                },
                Input::default(),
            ]);
            assert_eq!(r.stage, Phase::Grid);
        }
    }

    #[test]
    fn a_new_pad_or_changing_the_device_order_cannot_swap_people() {
        let mut r = Race::two_players();
        let mut p = Players::default();
        join(&mut r, &mut p, &[1, 2], NONE);
        join(&mut r, &mut p, &[2, 3, 1], NONE);
        assert_eq!(p.pad(0), Some(1));
        assert_eq!(p.pad(1), Some(2));
        r.start(true);
        assert!(join(&mut r, &mut p, &[2], NONE));
        assert!(p.missing(0));
        join(&mut r, &mut p, &[2], [true, false]);
        assert!(!p.missing(0));
        assert_eq!(p.labels(), [false, true]);
        join(&mut r, &mut p, &[3, 2], NONE);
        assert_eq!(p.labels(), [false, true]);
        p.pad_used(0);
        assert_eq!(p.pad(0), Some(3));
        assert_eq!(p.pad(1), Some(2));
    }

    #[test]
    fn lose_only_an_active_drivers_controller() {
        let mut r = Race::two_players();
        let mut p = Players::default();
        join(&mut r, &mut p, &[7, 8], NONE);
        r.start(true);
        // P1 has switched to the keyboard.
        join(&mut r, &mut p, &[7, 8], [true, false]);
        assert!(!join(&mut r, &mut p, &[8], NONE));
        assert_eq!(p.pad(1), Some(8));
        r.players[1].finish = Some(73.2);
        r.stage = Phase::Run;
        assert!(!join(&mut r, &mut p, &[], NONE));
        assert_eq!(r.stage, Phase::Run);
        r.cpu = true;
        r.players[1].finish = None;
        join(&mut r, &mut p, &[4, 5], NONE);
        assert!(!join(&mut r, &mut p, &[4], NONE));
        assert_eq!(r.stage, Phase::Run);
    }

    #[test]
    fn the_first_person_to_ready_keeps_their_car() {
        let mut r = Race::two_players();
        let mut p = Players::default();
        join(&mut r, &mut p, &[1], NONE);
        join(&mut r, &mut p, &[1], [true, false]);
        r.kit[0].ready = true;
        join(&mut r, &mut p, &[1], [false, true]);
        assert_eq!(p.seat(1), Some(1));
        p.pad_used(1);
        assert_eq!(p.labels(), [false, true]);
        r.kit[1].ready = true;
        join(&mut r, &mut p, &[], NONE);
        assert!(r.kit[0].ready && !r.kit[1].ready);
    }
}
