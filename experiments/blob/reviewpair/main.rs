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

fn field<'a>(data: &mut &'a [u8]) -> &'a [u8] {
    let b = *data;
    if b.len() < 4 { std::process::exit(2); }
    let n = u32::from_be_bytes([b[0],b[1],b[2],b[3]]) as usize;
    if n > b.len()-4 { std::process::exit(2); }
    *data = &b[4+n..];
    &b[4..4+n]
}

fn main() {
    let mut b = Vec::new();
    io::stdin().take(8400001).read_to_end(&mut b).unwrap();
    if b.is_empty() || b.len() > 8400000 { std::process::exit(2); }
    let mut data = &b[1..];
    let old = unpack(&mut data);
    let left = unpack(&mut data);
    let before = field(&mut data);
    let new = unpack(&mut data);
    let right = unpack(&mut data);
    let after = field(&mut data);
    if !reviewpair::check(b[0],&old,&left,before,&new,&right,after,data) { std::process::exit(2); }
}
