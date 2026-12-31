use std::io::{self, Read};

fn main() {
    let mut packet = Vec::new();
    io::stdin().take(65537).read_to_end(&mut packet).unwrap();
    if packet.len() > 65536 { std::process::exit(2); }
    let mut data = &packet[..];
    let mut paths = Vec::new();
    while !data.is_empty() {
        if data.len() < 2 { std::process::exit(2); }
        let n = u16::from_be_bytes([data[0],data[1]]) as usize;
        if data.len() < 2+n { std::process::exit(2); }
        paths.push(indexsequence::Entry::Item(b"", &data[2..2+n]));
        data = &data[2+n..];
    }
    if !stagebatch::valid(&paths) { std::process::exit(2); }
}
