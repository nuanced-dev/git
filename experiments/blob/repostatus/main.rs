use std::io::{self, Read, Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    let mut rows = Vec::new();
    let mut packet = &data[..];
    while !packet.is_empty() {
        if packet.len() < 4 { std::process::exit(2); }
        let n = u16::from_be_bytes([packet[2],packet[3]]) as usize;
        if packet.len() < n+4 { std::process::exit(2); }
        rows.push(repostatus::Entry::Item(packet[0],packet[1],&packet[4..4+n]));
        packet = &packet[4+n..];
    }
    let mut scratch = vec![0u8;4098];
    let mut out = vec![0u8;1049088];
    let (ok,n) = repostatus::checked(&rows,&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
