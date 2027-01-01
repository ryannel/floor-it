//! Measured from the hinged cars in their resting pose by tools/bumpers.py.
//! Half width, front reach, rear reach, in game metres.
pub const DRIVERS: [[f32; 3]; 6] = [
    [0.805, 1.425, 1.403], // button
    [0.725, 1.438, 1.442], // parcel
    [0.803, 1.491, 1.463], // comet
    [1.063, 1.527, 1.524], // grape
    [0.706, 1.491, 1.483], // tango
    [0.940, 1.442, 1.491], // frank
];
pub const GUESTS: [[f32; 3]; 14] = [
    [1.077, 1.435, 1.382], // skipper
    [0.927, 1.391, 1.390], // scoops
    [0.777, 1.499, 1.496], // orbit
    [1.040, 1.579, 1.578], // chomp
    [0.652, 1.542, 1.542], // cabbie
    [0.895, 1.438, 1.242], // whistle
    [0.785, 1.576, 1.566], // alarm
    [0.999, 1.486, 1.503], // static
    [0.916, 1.501, 1.486], // matchstick
    [0.708, 1.361, 1.361], // kickflip
    [0.927, 1.396, 1.415], // dodgem
    [0.761, 1.609, 1.609], // sunset
    [0.810, 1.451, 1.627], // soapbox
    [0.775, 1.537, 1.535], // rally
];
/// Tallest point including the roof load, roll bar or spoiler.
pub const HEIGHT: [f32; 20] = [
    1.599, // button
    1.920, // parcel
    1.393, // comet
    2.113, // grape
    1.020, // tango
    1.630, // frank
    1.861, // skipper
    2.428, // scoops
    1.392, // orbit
    1.970, // chomp
    1.234, // cabbie
    1.910, // whistle
    1.684, // alarm
    1.956, // static
    1.714, // matchstick
    1.693, // kickflip
    1.821, // dodgem
    1.659, // sunset
    1.765, // soapbox
    1.249, // rally
];
