//! The crayon illustrations and one ruled scorebook.
use super::*;

const GRAIN: f32 = 18.;
pub(super) const CAT: f32 = 19.;
const PEN: f32 = 20.;
pub(super) const MEDAL: f32 = 21.;
pub(super) const CUP: f32 = 22.;
pub(super) const BUTTON: f32 = 23.;
pub(super) const FLAG: f32 = 24.;

fn swatch(
    g: &mut Canvas,
    layer: f32,
    at: [f32; 2],
    size: [f32; 2],
    angle: f32,
    repeat: [f32; 2],
    top: C,
    bottom: C,
) {
    let (s, c) = angle.sin_cos();
    let point = |u: f32, v: f32| {
        let dx = (u - 0.5) * size[0];
        let dy = (v - 0.5) * size[1];
        let mut a = g.p(
            at[0] + c * dx - s * dy,
            at[1] + s * dx + c * dy,
            top.lerp(bottom, v),
        );
        a[8..].copy_from_slice(&enamel::packed(layer, u * repeat[0], v * repeat[1]));
        a
    };
    let [a, b, c, d] = [point(0., 0.), point(1., 0.), point(1., 1.), point(0., 1.)];
    g.data.extend([a, b, c, a, c, d]);
}

pub(super) fn cut(g: &mut Canvas, tile: f32, x: f32, y: f32, size: f32, slant: f32) {
    let a = g.alpha;
    g.alpha *= 0.43;
    swatch(
        g,
        tile,
        [x + size * 0.031, y + size * 0.046],
        [size, size],
        slant,
        [1., 1.],
        INK,
        INK,
    );
    g.alpha = a;
    swatch(
        g,
        tile,
        [x, y],
        [size, size],
        slant,
        [1., 1.],
        LIGHT * 1.04,
        LIGHT * 0.82,
    );
}

pub(super) fn mark(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, color: C) {
    swatch(
        g,
        PEN,
        [x + w * 0.5, y + h * 0.5],
        [w * 1.038, h * 1.166],
        -0.005,
        [1., 1.],
        color * 1.12,
        color,
    );
}

pub(super) fn kitten(g: &mut Canvas, x: f32, y: f32, size: f32, ink: C) {
    swatch(
        g,
        CAT,
        [x, y],
        [size, size],
        -0.1,
        [1., 1.],
        ink * 1.12,
        ink,
    );
}

pub(super) fn stock(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, top: C, bottom: C) {
    swatch(
        g,
        GRAIN,
        [x + w * 0.5, y + h * 0.5],
        [w, h],
        0.,
        [1., 1.],
        top * 1.09,
        bottom * 1.11,
    );
}

pub(super) fn page(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32) {
    enamel::tin(g, [x - 9., y - 7., w + 18., h + 21.], 29., NAVY, PAPER);
    enamel::press(g, [x, y + 6., w, h], 18., PAPER * 0.69);
    enamel::press(g, [x, y, w, h], 18., PAPER * 1.13);
    stock(
        g,
        x + 6.,
        y + 8.,
        w - 12.,
        h - 16.,
        PAPER * 1.13,
        PAPER * 1.018,
    );
}

pub(super) fn ruled(g: &mut Canvas, x: f32, y: f32, w: f32, h: f32, spacing: f32) {
    let a = g.alpha;
    g.alpha *= 0.34;
    let mut at = y;
    while at <= y + h + 0.01 {
        g.rect(x, at, w, 2.1, SEA);
        at += spacing;
    }
    g.alpha = a * 0.53;
    g.rect(x + 12., y - 6., 1.84, h + 11., BERRY);
    g.rect(x + 16., y - 6., 1.12, h + 11., BERRY);
    g.alpha = a;
}
