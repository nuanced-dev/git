use std::io::{self, Read};

fn snapshot<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    let mut items = Vec::new();
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    for _ in 0..count {
        let b = *data;
        if b.len() < 22 { std::process::exit(2); }
        let end = 22 + u16::from_be_bytes([b[20],b[21]]) as usize;
        if end > b.len() { std::process::exit(2); }
        items.push(rebuild::Entry::Item(&b[22..end],&b[..20]));
        *data = &b[end..];
    }
    items
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(3200001).read_to_end(&mut data).unwrap();
    if data.len()>3200000 { std::process::exit(2); }
    if data.len()<2 { std::process::exit(2); }
    let n = u16::from_be_bytes([data[0],data[1]]) as usize;
    if n==0 || n>4094 || data.len()<2+n { std::process::exit(2); }
    let mut packet = &data[2+n..];
    let drops = snapshot(&mut packet);
    let requests = snapshot(&mut packet);
    let work = snapshot(&mut packet);
    let old = snapshot(&mut packet);
    let mid = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    if !packet.is_empty() || !trackedupdate::check(&data[2..2+n],&drops,&requests,&work,&old,&mid,&new) {
        std::process::exit(2);
    }
}
