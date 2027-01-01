// Suspension geometry from the same pickup points as the editable rig.
fn linkage_for(id: usize) -> Option<Linkage> {
    match id {
        13 => Some(Linkage {
            inner: 0.133,
            half: 0.078,
            attachment: 0.69,
            stagger: [-0.228, 0.216],
            towers: [[0.342, 0.803, -0.921], [0.318, 1.22, 1.168]],
            barrels: [0.324316, 0.556615],
        }),
        _ => None,
    }
}
