use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().take(540001).read_to_end(&mut packet).unwrap();
    if packet.len() < 2 || packet.len() > 540000 { std::process::exit(2); }
    let end = 2 + u16::from_be_bytes([packet[0],packet[1]]) as usize;
    if end > packet.len() { std::process::exit(2); }
    let mut data = &packet[end..];
    let mut entries = Vec::new();
    while !data.is_empty() {
        if entries.len() >= 128 || data.len() < 22 { std::process::exit(2); }
        let n = u16::from_be_bytes([data[20],data[21]]) as usize;
        if entries.len() >= 128 || data.len() < 22+n { std::process::exit(2); }
        entries.push(indexsequence::Entry::Item(&data[..20], &data[22..22+n]));
        data = &data[22+n..];
    }
    let mut buf = vec![0u8;4160];
    let mut out = vec![0u8;532480];
    let (ok,n) = bigindex::checked(&packet[2..end],&entries,&mut buf,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
