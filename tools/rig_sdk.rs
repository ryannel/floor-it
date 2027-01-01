//! The command-line pose tools use the same Thrum solver as the running game.
//! Keep Blender bakes independent of the window, renderer and controller backends.
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/suspension.rs"]
mod suspension;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/tyre.rs"]
mod tyre;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/beam.rs"]
mod beam;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/barriers.rs"]
mod barriers;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/path_velocity.rs"]
mod path_velocity;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/chassis.rs"]
mod chassis;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/contact.rs"]
mod contact;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/drivetrain.rs"]
mod drivetrain;
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/arms.rs"]
mod arms;
#[cfg(tracks)]
#[path = "../../../thrum-studio/engine/crates/thrum-game/src/ride/road.rs"]
mod road;
pub mod ride {
    pub use super::suspension::*;
    pub use super::tyre::*;
    pub use super::beam::*;
    pub use super::barriers::*;
    pub use super::path_velocity::*;
    pub use super::chassis::*;
    pub use super::contact::*;
    pub use super::drivetrain::*;
    pub use super::arms::*;
    #[cfg(tracks)]
    pub use super::road::*;
}
