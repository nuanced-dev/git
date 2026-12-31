use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    let mut data = &packet[..];
    let mut entries = Vec::new();
    while !data.is_empty() {
        if data.len() < 22 { std::process::exit(2); }
        let n = u16::from_be_bytes([data[20],data[21]]) as usize;
        if data.len() < 22+n { std::process::exit(2); }
        entries.push(trees::Entry::Item(false, &data[22..22+n], &data[..20]));
        data = &data[22+n..];
    }
    let mut out = vec![0u8;9999];
    let (ok,n) = flattree::checked(&entries,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
