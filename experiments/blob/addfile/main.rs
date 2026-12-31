use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    if packet.first() == Some(&0) {
        if !addfile::literal(&packet[1..]) { std::process::exit(2); }
        return;
    }
    if packet.len() < 7 || packet[0] != 1 { std::process::exit(2); }
    let mode = u32::from_be_bytes(packet[1..5].try_into().unwrap());
    let n = u16::from_be_bytes([packet[5],packet[6]]) as usize;
    if packet.len() < 7+n { std::process::exit(2); }
    let (path,body) = packet[7..].split_at(n);
    let mut scratch = vec![0u8;10009];
    let mut out = vec![0u8;10011];
    let (ok,frame) = addfile::checked(path,mode,body,&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(frame).unwrap();
}
