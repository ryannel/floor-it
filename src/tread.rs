//! Shadows, trails and thrown material share actual suspension contact points.
use super::{UV, blob, line, puff, spot};
use crate::{
    car::Car,
    marks::{self, Marks, Strip},
    paint::*,
    race::{Driver, Kit, road::Surface},
    track::*,
};
use glam::{Vec3 as V, vec3 as v};

// The suspension probes reach only as far as the tyres can droop. During
// a jump, project a separate soft footprint onto the floor underneath.
// Passing the takeoff edge moves the footprint to the lower deck.
fn landing(g: &mut Canvas, w: &Track, k: Kit, c: Car, dark: V, loose: bool) -> f32 {
    let origin = c.root.at;
    let Some(ground) = crate::race::road::mesh(w) else {
        return 0.;
    };
    let Some(hit) = ground.contact(
        (origin + V::Y * 0.067).to_array(),
        V::Y.to_array(),
        V::NEG_Z.to_array(),
        0.044,
        0.019,
        -14.0..=0.11,
        |_| true,
    ) else {
        return 0.;
    };
    let up = V::from(hit.normal);
    let at = V::from(hit.point) + up * 0.024;
    let height = (origin - at).dot(up).max(0.);
    let side = (c.root.q * V::Z).cross(up).normalize_or(-V::X);
    let along = side.cross(up);
    let [half, front, rear] = k.footprint();
    let centre = at + along * (0.5 * (front - rear));
    let spread = 0.16 * height.min(4.);
    let weight = if loose {
        1.
    } else {
        smooth((height - 0.13) / 0.83)
    };
    // Preserve the silhouette of the pan, even at the top of the arc.
    // The penumbra grows on the receiving surface as the car pulls away.
    let fade = weight / (1. + 0.21 * height);
    let half_len = 0.5 * (front + rear);
    spot(
        g,
        centre,
        side * (half * 2.45 + spread),
        along * (half_len * 2.12 + spread),
        dark,
        fade * 0.68,
    );
    puff(
        g,
        centre + up * 0.002,
        side * (half * 1.51 + spread),
        along * (half_len * 1.47 + spread),
        dark,
        fade * 0.83,
        15,
    );
    let tire = c.spec();
    for i in 0..4 {
        let (x, z) = tire.location(i);
        spot(
            g,
            at - side * x - along * z + up * 0.004,
            side * (tire.h * 2.57 + spread),
            along * (tire.radius(i) * 1.6 + spread),
            dark,
            fade * fade * 0.72,
        );
    }
    weight
}

pub fn shadow(g: &mut Canvas, w: &Track, k: Kit, p: &Driver, c: Car) {
    let tire = c.spec();
    let dark = v(0.013, 0.005, 0.002);
    let known = p
        .ground
        .iter()
        .filter(|f| f.material != Surface::Air)
        .count();
    let mut contact = 1.;
    if w.id == 0 && !p.climbing && (!p.grounded() || known == 0) {
        contact -= landing(g, w, k, c, dark, known == 0);
        if known == 0 || contact < 0.001 {
            return;
        }
    }
    // In a high jump the short sweep deliberately misses the floor. Keep
    // a diffuse landing cue on the lower route, never attached to the car.
    if known == 0 {
        let f = p.frame(w);
        let fade = 0.516 / (1. + 0.34 * p.height);
        spot(
            g,
            f.at + f.up * 0.024,
            f.right * (1.44 + 0.06 * p.height),
            f.forward * 1.95,
            dark,
            fade,
        );
        return;
    }
    let corners: [marks::Print; 4] = std::array::from_fn(|i| marks::print(p, k, w, i));
    if known == 4 {
        let air = corners.iter().map(|t| t.gap).sum::<f32>() * 0.25;
        let fade = 1. / (1. + 0.94 * air);
        // The soft outer shadow spreads beyond the casting. The dark core
        // belongs under the pan. Neither should turn with the front rims.
        // On a crest each corner is extended along its own contact tangent.
        let axis = c.root.q * V::X;
        let size = k.footprint();
        let pan = 1. - 0.34 * smooth((tire.radius(1) - 0.44) / 0.42);
        for (extent, opacity, layer) in [(1.37, 0.64, 8), (0.94, 0.95 * pan * fade, 15)] {
            let pts = [0, 1, 3, 2].map(|i| {
                let a = corners[i];
                let along = a.up.cross(axis).normalize_or(-V::Z);
                let across = along.cross(a.up);
                let sign = if i < 2 { 1. } else { -1. };
                let side = if i % 2 == 0 { -1. } else { 1. };
                let (x, z) = tire.location(i);
                let dx = (size[0] * 1.58 - x.abs()).max(0.23);
                let dz = (size[1 + i / 2] * 1.53 - z.abs()).max(0.42);
                a.at + extent * (across * side * dx + along * sign * dz)
            });
            g.alpha = contact * opacity * fade;
            g.tile(pts, UV, layer, 1., [dark; 4]);
        }
        g.alpha = 1.;
    } else {
        // When the front wheels clear the edge of a book keep contact
        // under the rear axle. Never stretch a shadow across empty air.
        for (axle, patches) in corners.chunks_exact(2).enumerate() {
            if p.ground[2 * axle..2 * axle + 2]
                .iter()
                .any(|f| f.material == Surface::Air)
            {
                continue;
            }
            let [a, b] = [patches[0], patches[1]];
            let axis = (b.at - a.at).normalize_or(c.root.q * V::X);
            let across = axis * (0.66 + tire.x);
            let along = a.up.cross(axis);
            spot(
                g,
                (a.at + b.at) * 0.5,
                across,
                along * 1.41,
                dark,
                contact * 0.82 / (1. + a.gap + b.gap),
            );
        }
    }
    for (i, f) in corners.into_iter().enumerate() {
        if p.ground[i].material == Surface::Air || f.gap > 0.59 {
            continue;
        }
        let y = f.up.cross(f.across);
        let load = c.springs.load[i].min(1.33);
        let fade = 1. - smooth(f.gap / 0.55);
        let x = f.across * tire.h;
        let z = y * tire.radius(i);
        spot(
            g,
            f.at,
            x * (2.73 + f.gap),
            z * (1.75 + f.gap),
            dark,
            fade * 0.94,
        );
        spot(
            g,
            f.at + f.up * 0.002,
            x * 2.08,
            z * (0.87 + load * 0.23),
            dark,
            fade * (0.63 + 0.27 * load),
        );
    }
}

fn rubber(g: &mut Canvas, traces: &Marks, time: f32) {
    // At most a fifth of a pane even if a full grid goes round in
    // circles. Submit a single stroke at distance and two ribs up close.
    let stop = g.data.len() + VIEW_VERTICES / 5;
    let eye = g.eye;
    traces.rubber.near(eye, time, |s| {
        let d = s.end - eye;
        let z = g.forward.dot(d);
        let half = z.max(0.) / g.focus;
        if z < g.near - 1.5
            || d.dot(g.right).abs() > half * (g.span * 0.5) + 2.
            || d.dot(g.up).abs() > half * 500. + 2.
        {
            return true;
        }
        let shade = if s.pile {
            v(0.022, 0.030, 0.046)
        } else {
            v(0.021, 0.014, 0.012)
        };
        let distance = d.length();
        let opacity = s.density * (1. - smooth((distance - 27.) / 11.));
        let ink = smooth((17. - distance) / 5.);
        let (a, b) = (s.start, s.end);
        let (x, y) = (s.start_width, s.end_width);
        // Keep the average tone continuous when the grooves get
        // smaller than a pixel. Only range affects contrast.
        g.alpha = opacity * (0.95 - 0.21 * ink);
        g.quad(a - x, a + x, b + y, b - y, shade);
        if ink > 0. && s.density > 0.072 {
            g.alpha = opacity * ink * 0.81;
            for (lo, hi) in [(-0.88, -0.56), (0.21, 0.73)] {
                g.quad(a + lo * x, a + hi * x, b + hi * y, b + lo * y, shade);
            }
        }
        g.data.len() + 18 <= stop
    });
    g.alpha = 1.;
}

pub fn tracks(g: &mut Canvas, traces: &Marks, t: f32) {
    use Surface::*;
    rubber(g, traces, t);
    for s in traces.trail.iter().rev() {
        let age = t - s.step;
        if !(0.0..4.5).contains(&age) {
            continue;
        }
        let dist = s.b.at - g.eye;
        if dist.length_squared() > 39. * 39. || g.forward.dot(dist) < -0.8 {
            continue;
        }
        if s.lasting {
            if age < 0.56 && s.fling > 0.05 && dist.length_squared() < 26. * 26. {
                scatter(g, s, age);
            }
            continue;
        }
        let (col, duration, density) = match s.tint {
            Turf => (v(0.051, 0.077, 0.013), 1.76, 0.69),
            Soil => (v(0.07, 0.033, 0.009), 3.12, 0.49),
            Shag | Fleece | Quilt => (v(0.099, 0.053, 0.122), 1.25, 0.89),
            Cloth => (v(0.012, 0.042, 0.068), 0.81, 0.31),
            Milk => (v(1.94, 1.77, 1.5), 1.1, 0.67),
            _ => (v(0.026, 0.017, 0.019), 4.5, 0.48),
        };
        if age >= duration {
            continue;
        }
        let x = s.a.across * s.half;
        let y = s.b.across * s.half;
        let pos = s.a.at;
        let end = s.b.at;
        let amount = density * s.force * (1. - smooth(age / duration));
        g.alpha = amount * 0.77;
        g.quad(pos - x, pos + x, end + y, end - y, col);
        if dist.length_squared() < 22. * 22. {
            g.alpha = amount;
            if s.truck && (matches!(s.tint, Turf | Soil) || s.tint.pile()) {
                // Wide alternating lugs leave a short chevron on soft ground.
                let a = pos.lerp(end, 0.39);
                let b = pos.lerp(end, 0.72);
                let edge = x.lerp(y, 0.55);
                let knee = (end - pos) * 0.18;
                for u in [-edge, edge] {
                    g.quad(a + knee, b + knee, b + u, a + u, col);
                }
            } else if s.force > 0.14 {
                for (a, b) in [(-0.88, -0.61), (0.18, 0.66)] {
                    g.quad(pos + a * x, pos + b * x, end + b * y, end + a * y, col);
                }
            }
        }
        g.alpha = 1.;
        if age < 0.56 && s.fling > 0.05 && dist.length_squared() < 26. * 26. {
            scatter(g, s, age);
        }
    }
    g.alpha = 1.;
}

fn scatter(g: &mut Canvas, s: &Strip, t: f32) {
    use Surface::*;
    let (tint, bits, size, speed) = match s.tint {
        Milk => (v(1.98, 2.01, 1.93), 7, 0.068, 1.21),
        Soil => (v(0.397, 0.169, 0.057), 6, 0.061, 1.15),
        Turf => (v(0.47, 0.732, 0.094), 4, 0.046, 0.798),
        Shag => (v(0.676, 1.1, 1.96), 5, 0.053, 1.19),
        Quilt => (v(1.39, 0.81, 1.48), 4, 0.048, 0.98),
        Fleece => (v(1.94, 0.47, 0.22), 5, 0.049, 1.06),
        Cloth => (v(0.988, 0.85, 0.58), 2, 0.037, 0.62),
        _ => (v(0.678, 0.61, 0.542), 1, 0.032, 0.49),
    };
    let p = s.b;
    let back = p.across.cross(p.up);
    let out = p.across * s.side;
    if (s.heat > 0.21 || s.tint == Soil) && s.tint != Milk && s.seed % 3 == 0 {
        let gain = if s.tint == Soil { 0.20 } else { 0.163 * s.heat };
        let at = p.at + (back * 1.83 + out * 0.87 + p.up * 0.74) * t + p.up * 0.056;
        let col = if s.tint == Soil {
            v(0.64, 0.398, 0.154)
        } else {
            v(0.988, 1.018, 1.184)
        };
        g.vapor(
            at,
            0.22 + t * 1.31,
            0.17 + t * 0.97,
            col,
            (1. - smooth(t / 0.56)) * gain,
        );
    }
    if t > 0.49 || bits == 1 && s.heat < 0.53 {
        return;
    }
    for j in 0..bits {
        let seed = s.seed + j * 137;
        if noise(seed + 8) > s.fling {
            continue;
        }
        let life = t / (0.187 + 0.279 * noise(seed + 1));
        if life > 1. {
            continue;
        }
        let h = life * (1. - life) * (0.556 + 2.314 * noise(seed + 2)) * speed;
        let a = p.at
            + (back * (0.681 + noise(seed + 5) * 3.54) + out * (0.52 + noise(seed + 4) * 3.7))
                * t
                * speed
            + p.up * (h + 0.035);
        let r = size * (0.45 + noise(seed + 7));
        let color = tint * (0.78 + 0.71 * noise(seed + 3));
        if s.tint.pile() {
            let (sin, cos) = (seed as f32 * 2.7 + t * 9.73).sin_cos();
            let axis = 1.47 * r * (sin * out + cos * p.up);
            let curl = r * (cos * out - sin * p.up);
            let wool = if j % 3 == 0 {
                v(1.84, 1.42, 0.8)
            } else {
                color
            };
            g.alpha = 1. - life * life;
            line(g, a - axis, a, r * 0.46, wool * 0.67, wool * 1.23);
            if j % 2 == 0 {
                line(g, a, a + 0.4 * axis + curl, r * 0.36, wool * 1.23, wool);
            }
            g.alpha = 1.;
        } else if s.tint == Turf || s.tint == Soil {
            let (sin, cos) = (seed as f32 * 2.7 + t * 23.73).sin_cos();
            let e = a + r * (sin * out + cos * p.up) * if s.tint == Turf { 2.52 } else { 1.19 };
            g.alpha = 1. - life * 0.83;
            line(g, a, e, r * 0.46, color * 0.56, color * 1.27);
            g.alpha = 1.;
        } else {
            blob(g, a, r, color, 0.87 * (1. - life));
            if s.tint == Milk {
                blob(
                    g,
                    a + g.up * r * 0.228,
                    r * 0.57,
                    v(3.21, 2.96, 2.68),
                    0.84 * (1. - life),
                );
            }
        }
    }
}
