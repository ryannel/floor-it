//! The two tickets under the tray belong to the people holding the toys.
//! Each seat shows its own controls. Ready is a state, always visible and
//! easy to undo without cancelling the other person's choice.
use super::*;

fn instruction(g: &mut Canvas, x: f32, y: f32, z: f32, key: &str, label: &str) {
    let h = 35. * z;
    let wide = (g.width(key, h * 0.443) + h * 0.43).max(h);
    stamp(g, x + wide * 0.5, y, h, key, NAVY);
    word(g, x + wide + 11. * z, y - 10.2 * z, 20.4 * z, label, NAVY);
}

fn ticket(g: &mut Canvas, r: &Race, i: usize, pad: bool) {
    let k = r.kit[i];
    let w = (g.span * 0.5 - 54.).min(815.);
    let z = (w / 688.).min(1.09);
    let cx = g.span * 0.5;
    let x = if i == 0 { cx - w - 14. } else { cx + 14. };
    let y = 802.;
    let right = x + w;
    let c = TRIM[i];
    paper(g, x + 5., y + 7., w, 172., 14., INK, INK);
    paper(g, x, y, w, 172., 13., PAPER * 1.1, PAPER * 0.88);
    // Top half is a two-colour enamel label, the bottom is warm card.
    paper(g, x + 5., y + 5., w - 10., 70., 10., c * 1.11, c * 0.73);
    let centre = y + 40.;
    paper(
        g,
        x + 17. * z,
        centre - 23. * z,
        65. * z,
        46. * z,
        6. * z,
        PAPER,
        PAPER * 0.81,
    );
    mid(g, x + 49. * z, centre - 12.5 * z, 25. * z, PLAYERS[i], NAVY);
    let (pick, edit, browse, horn, bench) = if pad {
        ("A", "B", "Stick", "LT", "RT")
    } else if i == 0 {
        ("F", "R", "WASD", "Z", "Space")
    } else {
        ("Enter", "N", "Arrows", "X", "U")
    };
    let caption = if k.ready { "Ready!" } else { "Ready" };
    let kw = if k.ready {
        0.
    } else if pick == "Enter" {
        82.
    } else {
        46.
    };
    let bw = (g.width(caption, 24.) + kw + 37.) * z;
    let bx = right - bw - 14. * z;
    let sx = x + 99. * z;
    let title = TOYS[k.toy];
    let h = (37. * z).min((bx - sx - 21. * z) / g.width(title, 1.));
    heavy(g, sx, centre - h * 0.5, h, title, LIGHT);
    paper(
        g,
        bx,
        centre - 24. * z,
        bw,
        48. * z,
        7. * z,
        if k.ready { LIME } else { NAVY },
        if k.ready { LIME * 0.77 } else { INK },
    );
    if !k.ready {
        stamp(g, bx + (10. + kw * 0.5) * z, centre, 37. * z, pick, LIME);
    }
    mid(
        g,
        bx + (bw + kw * z) * 0.5,
        centre - 12. * z,
        24. * z,
        caption,
        if k.ready { INK } else { PAPER },
    );
    let start = x + 23. * z;
    fit(
        g,
        start,
        y + 85.,
        24. * z,
        w - 167. * z,
        TALENT[k.toy],
        NAVY,
    );
    checkers(g, right - 105. * z, y + 86., 10. * z, 8, c * 0.638);
    let row = y + 140.;
    let (key, verb) = if k.ready {
        (edit, "Change")
    } else {
        (browse, "Pick")
    };
    instruction(g, start, row, z, key, verb);
    instruction(g, x + w * 0.372, row, z, horn, "Horn");
    instruction(g, x + w * 0.64, row, z, bench, "Test bench");
}

pub(super) fn show(g: &mut Canvas, r: &Race, cars: &[Car], pads: [bool; 2]) {
    let w = g.span;
    let logo_size = (w * 0.053).clamp(64., 97.);
    logo(g, 54., 28., logo_size);
    let y = 55.;
    let mut end = w - 31.;
    if !r.kit[1].ready {
        tag(g, end - 230., y - 28., 230., 56., NAVY);
        stamp(g, end - 196., y, 41., "Y", BUTTER);
        word(g, end - 161., y - 12., 24., "Solo race", PAPER);
        end -= 244.;
    }
    let sound = if pads.contains(&true) { "Menu" } else { "P" };
    let radius = if sound == "P" { 34. } else { 51. };
    let length = radius * 2. + 108.;
    tag(g, end - length, y - 28., length, 56., NAVY);
    stamp(g, end - length + radius, y, 39., sound, PAPER);
    word(g, end - 101., y - 11., 22., "Sound", PAPER);
    let same = r.kit[0].toy == r.kit[1].toy;
    for i in 0..2 {
        let k = r.kit[i];
        let car = cars[k.toy];
        let h = [1.761, 2.03, 1.38, 2.16, 1.164, 1.428][k.toy];
        let still = if k.ready {
            0.
        } else {
            0.084 * (r.clock * 3.43 + i as f32).sin()
        };
        let at = car.root.at + V::Y * (h + still);
        pin(
            g,
            at,
            i,
            k.ready,
            if same { (i as f32 - 0.5) * 80. } else { 0. },
        );
        ticket(g, r, i, pads[i]);
    }
}
