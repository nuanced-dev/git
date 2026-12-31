use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    if packet.len() < 20 { std::process::exit(2); }
    let (digest,mut data) = packet.split_at(20);
    let mut entries = Vec::new();
    while !data.is_empty() {
        if data.len() < 22 { std::process::exit(2); }
        let n = u16::from_be_bytes([data[20],data[21]]) as usize;
        if data.len() < 22+n { std::process::exit(2); }
        entries.push(indexsequence::Entry::Item(&data[..20], &data[22..22+n]));
        data = &data[22+n..];
    }
    let mut buf = vec![0u8;4160];
    let mut records = vec![0u8;532480];
    let mut out = vec![0u8;532512];
    let (ok,n) = indexwrite::checked(&entries,digest,&mut buf,&mut records,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
