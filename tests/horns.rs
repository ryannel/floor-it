use super::*;
use powertrain::horns::{self, Horns};

#[test]
fn both_horns_can_sound_at_once_even_for_two_copies_of_a_car() {
    let mut r = Race::two_players();
    let mut h = Horns::default();
    for toy in 0..6 {
        r.clock += 1.;
        r.kit[0] = Kit::new(toy);
        r.kit[1] = Kit::new(toy);
        let b = h.listen(&r, &r, [true; 2]);
        assert_eq!(b[0].unwrap().toy, toy);
        assert_eq!(b[1].unwrap().toy, toy);
        assert_eq!(b[1].unwrap().listener, 1);
        assert!(b[2].is_none());
        r.clock += 2.;
        assert_eq!(h.listen(&r, &r, [true; 2]), [None; 3]);
        assert_eq!(h.listen(&r, &r, [false; 2]), [None; 3]);
    }
    r.stage = Phase::Bench;
    r.bench.owner = 1;
    let b = h.listen(&r, &r, [true; 2]);
    assert!(b[0].is_none() && b[1].is_some());
    h.listen(&r, &r, [false; 2]);
    r.stage = Phase::Pause;
    r.clock += 1.;
    assert_eq!(h.listen(&r, &r, [true; 2]), [None; 3]);
    let paused = r;
    r.stage = Phase::Run;
    assert_eq!(h.listen(&r, &paused, [true; 2]), [None; 3]);
    assert_eq!(h.listen(&r, &r, [true; 2]), [None; 3]);
}

#[test]
fn every_rival_can_answer_once_and_only_within_earshot() {
    for k in 0..RIVALS.len() {
        let mut r = go(0, true);
        let mut h = Horns::default();
        for p in &mut r.players[2..] {
            p.d += 90.;
        }
        r.players[1].d += 100.;
        r.players[2] = r.players[0];
        r.players[2].x += 2.;
        r.kit[2] = Kit::guest(k);
        r.elapsed = 6.;
        let first = h.listen(&r, &r, [true, false]);
        assert_eq!(first[0].unwrap().source, 0);
        assert!(first[2].is_none());
        r.elapsed += 0.95;
        assert_eq!(h.listen(&r, &r, [false; 2]), [None; 3]);
        r.elapsed += 0.15;
        let reply = h.listen(&r, &r, [false; 2])[2].unwrap();
        assert_eq!((reply.toy, reply.source, reply.listener), (6 + k, 2, 0));
        assert!(reply.pan > 0.);
        r.elapsed += 1.;
        r.clock += 1.;
        h.listen(&r, &r, [true, false]);
        r.elapsed += 1.2;
        assert_eq!(h.listen(&r, &r, [false; 2]), [None; 3]);
        r.clock += 20.;
        r.elapsed += 20.;
        h.listen(&r, &r, [true, false]);
        r.players[2].route = -1;
        r.players[0].route = 1;
        r.elapsed += 1.2;
        assert_eq!(h.listen(&r, &r, [false; 2]), [None; 3]);
    }
}
#[test]
fn one_honk_for_a_close_overtake_across_both_screens() {
    let mut r = go(0, true);
    let mut h = Horns::default();
    r.players[1] = r.players[0];
    r.players[2] = r.players[0];
    r.kit[2] = Kit::guest(10);
    r.players[2].speed += 5.;
    r.players[2].d -= 0.02;
    let before = r;
    r.players[2].d += 0.04;
    r.elapsed = 12.;
    let event = h.listen(&r, &before, [false; 2])[2].unwrap();
    assert_eq!(event.toy, 16);
    r.elapsed += 7.;
    assert_eq!(h.listen(&r, &before, [false; 2]), [None; 3]);
}
#[test]
fn a_rubber_skirt_sounds_once_and_rebounds_without_adding_speed() {
    let mut r = go(0, false);
    r.kit[1] = Kit::guest(10);
    r.players[1] = r.players[0];
    for i in 0..2 {
        r.players[i].d = 28.;
        r.players[i].x = if i == 0 { -0.41 } else { 0.41 };
        r.players[i].dx = if i == 0 { 4.68 } else { -4.68 };
        r.players[i].speed = 20.;
    }
    let before = r;
    let mut hard = r;
    hard.kit[1] = Kit::new(1);
    r.tick([Input::default(); 2]);
    hard.tick([Input::default(); 2]);
    assert_eq!(r.players[1].skirt.count, 1);
    assert_eq!(hard.players[1].skirt.count, 0);
    assert!(r.players[1].skirt.strength > 0.53);
    assert!(r.players[0].dx < hard.players[0].dx);
    assert!(r.players[0].speed <= hard.players[0].speed + 0.001);
    let b = horns::rubber(&r, &before).unwrap();
    assert_eq!(b.toy, 16);
    for _ in 0..27 {
        let then = r;
        for i in 0..2 {
            r.players[i].x = before.players[i].x;
            r.players[i].dx = before.players[i].dx;
        }
        r.tick([Input::default(); 2]);
        assert_eq!(horns::rubber(&r, &then), None);
    }
}
