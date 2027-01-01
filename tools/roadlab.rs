//! Full-pace motion log in the actual game. Used for pickup clearances and
//! detecting implausible movements at ramp sides, breakovers and landings.
#![allow(dead_code)]
#[path = "../src/race.rs"]
mod race;
#[path = "../src/suspension.rs"]
mod suspension;
#[path = "../src/track.rs"]
mod track;

mod roads;
fn main() {
    println!(
        "room,car,run,t,d,x,v,dx,grounded,climbing,air,angle,rise,roll,pitch,mask,heave,fl,fr,bl,br,yfl,yfr,ybl,ybr,gfl,gfr,gbl,gbr,nfl,nfr,nbl,nbr,mfl,mfr,mbl,mbr,rack,yaw,sideforce,spin,scrub,locking,lfl,lfr,lbl,lbr,ax,ay,wt,dh,bank"
    );
    roads::exercise(4, |room, k, mode, tick, r, seat| {
        let p = r.players[seat];
        let s = p.springs;
        let d = r.kit[seat].spec();
        print!(
            "{room},{k},{mode},{tick},{},{},{},{},{},{},{},{},{},{},{},{},{}",
            p.d,
            p.x,
            p.speed,
            p.dx,
            p.grounded() as u8,
            p.climbing as u8,
            p.air,
            p.angle,
            p.height,
            s.roll,
            s.pitch,
            s.contacts,
            s.heave
        );
        for x in s.travel {
            print!(",{x}");
        }
        for j in 0..4 {
            print!(",{}", s.wheel(d, j) - d.radius(j));
        }
        for x in p.ground {
            print!(",{}", x.height);
        }
        for x in s.load {
            print!(",{x}");
        }
        for x in p.ground {
            print!(",{}", x.material as u32);
        }
        let steps = p.tyres;
        print!(
            ",{},{},{},{},{},{}",
            s.rack, p.yaw, steps.side_force, steps.spin, steps.scrub, steps.locking
        );
        for tyre in steps.wheel {
            print!(",{}", tyre.slip());
        }
        let (root, q) = p.chassis(r.track(), r.clock);
        let body = q * glam::Quat::from_rotation_x(s.pitch) * glam::Quat::from_rotation_z(s.roll);
        let (_, pitch, roll) = body.to_euler(glam::EulerRot::YXZ);
        println!(
            ",{},{},{},{},{}",
            pitch,
            roll,
            root.y + s.heave,
            steps.drag,
            p.bank
        );
    });
}
