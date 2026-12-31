use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    if packet.len() < 2 { std::process::exit(2); }
    let size = u16::from_be_bytes([packet[0],packet[1]]) as usize;
    if packet.len() < 2+size { std::process::exit(2); }
    let (p,mut data) = packet[2..].split_at(size);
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
    let mut out = Vec::new();
    while out.len() < 128 { out.push(indexsequence::Entry::Item(b"",b"")); }
    let (ok,n) = indexremove::checked(p,&entries,&mut out,&mut buf,&mut records);
    if !ok { std::process::exit(2); }
    let mut stdout = io::stdout();
    for indexsequence::Entry::Item(oid,name) in &out[..n] {
        stdout.write_all(oid).unwrap();
        stdout.write_all(&(name.len() as u16).to_be_bytes()).unwrap();
        stdout.write_all(name).unwrap();
    }
}
