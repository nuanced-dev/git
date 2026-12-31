use std::io::{self, Read, Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(1069825).read_to_end(&mut data).unwrap();
    let mut rows = Vec::new();
    let mut packet = &data[..];
    while !packet.is_empty() {
        if packet.len() < 5 || rows.len() >= 256 { std::process::exit(2); }
        let i = 5 + packet[0] as usize;
        let j = i + packet[1] as usize;
        let end = j + u16::from_be_bytes([packet[3],packet[4]]) as usize;
        if packet.len() < end { std::process::exit(2); }
        rows.push(treediff::Entry::Item(&packet[5..i],&packet[i..j],packet[2],&packet[j..end]));
        packet = &packet[end..];
    }
    let mut scratch = vec![0u8;4097];
    let mut out = vec![0u8;1048832];
    let (ok,n) = treediff::checked(&rows,&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
