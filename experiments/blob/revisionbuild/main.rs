use std::io::{self,Read};

fn unpack<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    if data.is_empty() { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    let mut entries = Vec::new();
    for _ in 0..count {
        let b = *data;
        if b.len() < 4 { std::process::exit(2); }
        let k = 4 + u16::from_be_bytes([b[0],b[1]]) as usize;
        let end = k + u16::from_be_bytes([b[2],b[3]]) as usize;
        if b.len() < end { std::process::exit(2); }
        entries.push(rebuild::Entry::Item(&b[4..k],&b[k..end]));
        *data = &b[end..];
    }
    entries
}

fn main() {
    let mut b = Vec::new();
    io::stdin().take(3700001).read_to_end(&mut b).unwrap();
    if b.is_empty() || b.len() > 3700000 { std::process::exit(2); }
    let mut data = &b[1..];
    let x = unpack(&mut data);
    let y = unpack(&mut data);
    if !revisionbuild::check(b[0],&x,&y,data) { std::process::exit(2); }
}
