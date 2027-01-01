//! A child has folded the corner warnings out of old cereal boxes. The two
//! strips of tape on each foot are the hinge. Once under a bumper the card
//! stays pressed until the very last wheel has run over it, in either seat.
use super::{Driver, Kit, Race, STEP};
use crate::track::Track;
use glam::Vec2;
#[path = "rules/folds.rs"]
mod places;
pub use places::FOLDS;

#[derive(Clone, Copy, Default, Debug)]
pub struct Card {
    pub angle: f32,
    angular: f32,
    hold: f32,
    direction: f32,
}

impl Card {
    fn fold(&mut self, from: f32, speed: f32) -> bool {
        let fresh = self.hold <= 0. && self.angle.abs() < 0.78;
        if fresh || self.direction == 0. {
            self.direction = -from.signum();
            self.angular = self.direction * (speed * 0.9 + 10.).clamp(12., 32.);
        }
        self.hold = 0.11;
        fresh
    }
    fn step(&mut self) {
        if self.hold > 0. {
            self.hold = (self.hold - STEP).max(0.);
            self.angular +=
                STEP * (295. * (self.direction * 1.562 - self.angle) - 14. * self.angular);
        } else {
            if self.direction == 0. {
                return;
            }
            // The doubled-over fold is springy and a little lossy. The paper
            // rebounds once then settles. Avoid a frame-rate dependent kick.
            self.angular -= STEP * (108. * self.angle + 8.9 * self.angular);
            if self.angle.abs() < 0.002 && self.angular.abs() < 0.01 {
                *self = Self::default();
                return;
            }
        }
        self.angle += STEP * self.angular;
        if self.angle.abs() >= 1.562 {
            self.angle = 1.562 * self.angle.signum();
            self.angular = 0.;
        }
    }
}

fn press(p: &mut Driver, k: Kit, w: &Track, cards: &mut [Card; FOLDS.len()]) {
    let f = p.frame(w);
    let at = Vec2::new(f.at.x, f.at.z);
    let [radius, nose, tail] = k.footprint();
    let y = f.at.y + p.rise(w);
    if y > 5.47 {
        return;
    }
    let heading = f.yaw() + p.yaw;
    let (a, b) = heading.sin_cos();
    let forward = Vec2::new(-a, -b);
    let reach = (nose.max(tail) + 8.).powi(2);
    for (state, [x, z, yaw, _, _]) in cards.iter_mut().zip(FOLDS) {
        let diff = at - Vec2::new(x, z);
        if diff.length_squared() > reach {
            continue;
        }
        let (s, c) = yaw.sin_cos();
        let normal = Vec2::new(s, c);
        let right = Vec2::new(c, -s);
        let across = diff.dot(right);
        let along = diff.dot(normal);
        let span = forward.dot(normal);
        let back = forward.dot(right);
        let width = (if y > 1.3 { 1.72 } else { 0.88 }) + radius;
        let over = [(nose - radius).max(0.), 0., -(tail - radius).max(0.)]
            .iter()
            .any(|arm| {
                (across + back * arm).abs() < width && (along + span * arm).abs() < radius + 0.13
            });
        let flat = state.angle.abs() > 0.72
            && y < 1.6
            && across.abs() < 1.6 + radius
            && (along - 2.67 * state.direction).abs() < 2.69 + radius;
        if !over && !flat {
            continue;
        }
        if state.fold(along, p.speed) {
            // A soft whisk under the wheels. Keep the direction, the line
            // and the boost. Slower toys can push the card away at a crawl.
            let fraction = 1. - 0.014 * (p.speed / 15.).min(1.);
            p.speed *= fraction;
            p.dx *= fraction;
            p.cards += 1;
        }
    }
}

impl Race {
    pub(super) fn turn_cards(&mut self, w: &Track) {
        if w.id != 0 {
            return;
        }
        for i in 0..self.active() {
            press(&mut self.players[i], self.kit[i], w, &mut self.cards)
        }
        for state in &mut self.cards {
            state.step()
        }
    }
}
