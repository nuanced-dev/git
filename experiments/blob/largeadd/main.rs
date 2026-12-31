use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().take(104101).read_to_end(&mut packet).unwrap();
    if packet.first() == Some(&0) {
        if !addfile::literal(&packet[1..]) { std::process::exit(2); }
        return;
    }
    if packet.len() < 7 || packet[0] != 1 { std::process::exit(2); }
    let mode = u32::from_be_bytes(packet[1..5].try_into().unwrap());
    let n = u16::from_be_bytes([packet[5],packet[6]]) as usize;
    if packet.len() < 7+n { std::process::exit(2); }
    let (path,body) = packet[7..].split_at(n);
    let mut out = vec![0u8;100010];
    let (ok,frame) = largeadd::checked(path,mode,body,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(frame).unwrap();
}
