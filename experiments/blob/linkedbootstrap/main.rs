use std::io::{self,Read};

fn unpack<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    if data.is_empty() { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    let mut entries = Vec::new();
    for _ in 0..count {
        let b = *data;
        if b.len() < 6 { std::process::exit(2); }
        let k = 6 + u16::from_be_bytes([b[0],b[1]]) as usize;
        let end = u32::from_be_bytes([b[2],b[3],b[4],b[5]]) as usize;
        if end > 99999 { std::process::exit(2); }
        let end = k + end;
        if b.len() < end { std::process::exit(2); }
        entries.push(rebuild::Entry::Item(&b[6..k],&b[k..end]));
        *data = &b[end..];
    }
    entries
}

fn main() {
    let mut b = Vec::new();
    io::stdin().take(58000001).read_to_end(&mut b).unwrap();
    if b.len() > 58000000 { std::process::exit(2); }
    let mut data = &b[..];
    let x = unpack(&mut data);
    let y = unpack(&mut data);
    let z = unpack(&mut data);
    let r = unpack(&mut data);
    let original = unpack(&mut data);
    if !data.is_empty() || !linkedbootstrap::check(&x,&y,&z,&r,&original) { std::process::exit(2); }
}
