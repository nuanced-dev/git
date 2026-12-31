use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    if packet.len() < 22 { std::process::exit(2); }
    let n = u16::from_be_bytes([packet[20],packet[21]]) as usize;
    if packet.len() < 22+n { std::process::exit(2); }
    let (path,tail) = packet[22..].split_at(n);
    let mut scratch = vec![0u8;4160];
    let mut buf = vec![0u8;4160+tail.len()];
    let (ok,id,name,rest) = indexround::checked(&packet[..20],path,tail,&mut scratch,&mut buf);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(id).unwrap();
    out.write_all(name).unwrap();
    out.write_all(&[0]).unwrap();
    out.write_all(rest).unwrap();
}
