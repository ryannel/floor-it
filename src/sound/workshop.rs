//! A hand on one latch should never sound like the rest of the car has opened.
use super::{light_switch, one};
use crate::{
    art::contact::*,
    race::{Bench, Race},
    suspension::TOYS,
};
use thrum::prelude::*;

pub(super) fn listen(audio: &mut Audio, r: &Race, prior: &Race) {
    let a = r.bench;
    let b = prior.bench;
    let k = r.kit[a.owner].toy;
    let scale = [1.11, 0.985, 1.08, 0.847, 1.154, 1.34][k];
    if k != prior.kit[b.owner].toy {
        one(audio, SOFT, 0., 0.433, scale);
        return;
    }
    if a.lights != b.lights {
        light_switch(audio, k, a.lights, 0.);
    }
    if a.firm != b.firm {
        one(
            audio,
            TOGGLE,
            -0.15,
            0.28,
            if a.firm { 1.18 } else { 0.892 },
        );
    }
    if a.evening != b.evening {
        one(audio, TOGGLE, 0.214, 0.36, 0.932);
    }
    if a.lifted != b.lifted || a.bump > b.bump {
        one(audio, LIFT, 0., 0.217, scale);
        one(audio, super::banks::CARS[k].loose, 0.24, 0.198, 1.13);
    }
    if a.selected != b.selected {
        one(audio, PAWL, 0., 0.207, 1.237);
    }
    // When the whole set moves together let the spatially distinct catches
    // sum to the same approximate level as a solo panel.
    let panels = &TOYS[k].joints[..Bench::panel_count(k)];
    let count = panels
        .iter()
        .enumerate()
        .filter(|(j, _)| a.latches[*j] != b.latches[*j] || a.stroke[*j] != b.stroke[*j])
        .count()
        .max(1);
    let g = 1. / (count as f32).sqrt();
    for (j, panel) in panels.iter().enumerate() {
        let left = panel.name.starts_with("Left");
        let right = panel.name.starts_with("Right");
        let door = left || right;
        let cargo = panel.name.contains("cargo");
        let back = matches!(panel.name, "Drop boot" | "Tailgate");
        let scissors = panel.turns.len() > 1;
        let rate = scale * (1.015 - j as f32 * 0.041);
        let x = if left {
            -0.91
        } else if right {
            0.91
        } else {
            0.
        };
        let now = a.stroke[j];
        let was = b.stroke[j];
        if a.latches[j] && !b.latches[j] {
            let sound = if k == 5 {
                PAWL
            } else if cargo || back {
                GATE
            } else if door {
                OPEN
            } else {
                CATCH
            };
            one(audio, sound, x, 0.526 * g, rate);
            if cargo {
                one(audio, STRAP, x, 0.11 * g, rate);
            }
        }
        if now >= 0.25 && was < 0.25 && !scissors {
            one(
                audio,
                if k == 5 {
                    SPRING
                } else if cargo {
                    PAWL
                } else if door {
                    HINGE
                } else {
                    STRUT
                },
                x,
                0.142 * g,
                rate * 1.24,
            );
        }
        if scissors && ((now >= 0.278 && was < 0.278) || (was == 1. && now < 1.)) {
            one(audio, STRUT, x, 0.29 * g, rate * 1.32);
        }
        if now == 1. && was < 1. {
            one(
                audio,
                if back {
                    GATE
                } else if cargo {
                    PAWL
                } else {
                    SOFT
                },
                x,
                0.303 * g,
                rate,
            );
        }
        if now == 0. && was > 0. {
            let sound = if k == 5 {
                SOFT
            } else if cargo || back {
                LID
            } else if door {
                SHUT
            } else {
                LID
            };
            one(audio, sound, x, 0.539 * g, rate);
            one(
                audio,
                if cargo || back {
                    GATE
                } else if door {
                    SOFT
                } else {
                    PAWL
                },
                x,
                0.232 * g,
                rate * 0.893,
            );
            if cargo || back || k == 5 {
                one(audio, super::banks::CARS[k].loose, x, 0.153 * g, rate);
            }
        }
    }
}
