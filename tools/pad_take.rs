//! Encode stick travel after the same radial dead zone and rounding as
//! the Mac pad reader. The executable receives only hardware readings.
use crate::race::{Input, Race};
use std::fmt::Write;

fn stick(r: &Race, input: Input) -> ([f32; 2], Input) {
    let v = [input.x, input.y];
    let length = v[0].hypot(v[1]);
    let raw = if length == 0. {
        [0., 0.]
    } else {
        let scale = (0.15 + 0.85 * length.min(1.)) / length;
        v.map(|x| format!("{:.4}", x * scale).parse::<f32>().unwrap())
    };
    let length = raw[0].hypot(raw[1]);
    let scale = if length <= 0.15 {
        0.
    } else {
        ((length - 0.15) / (1. - 0.15)).min(1.) / length
    };
    let x = r.pad_x(raw[0] * scale);
    let y = raw[1] * scale;
    let y = if y.abs() > 0.05 { y.clamp(-1., 1.) } else { 0. };
    (raw, Input { x, y, ..input })
}

pub fn append(
    r: &Race,
    input: &mut [Input; 2],
    prev: &mut [String; 2],
    steps: &mut String,
    f: i32,
) {
    for (i, a) in input.iter_mut().enumerate() {
        let mut buttons = vec![];
        for (b, key) in [
            (a.a, "SOUTH"),
            (a.b, "EAST"),
            (a.setup, "WEST"),
            (a.north, "NORTH"),
            (a.gear, "RIGHT_SHOULDER"),
            (a.rear, "RIGHT_STICK_CLICK"),
        ] {
            if b {
                buttons.push(key)
            }
        }
        let ([sx, sy], keys) = stick(r, *a);
        *a = keys;
        let data = format!(
            r#""buttons":{buttons:?},"axes":{{"RIGHT_TRIGGER":{},"LEFT_STICK_X":{:.4},"LEFT_STICK_Y":{:.4}}}"#,
            a.gas, sx, sy
        );
        if data != prev[i] {
            if !steps.is_empty() {
                steps.push_str(",\n");
            }
            write!(steps, "{{\"frame\":{f},\"pad\":{},{data}}}", i + 1).unwrap();
            prev[i] = data;
        }
    }
}
