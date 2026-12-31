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
    io::stdin().take(1100001).read_to_end(&mut data).unwrap();
    if data.len() < 22 || data.len() > 1100000 { std::process::exit(2); }
    let end = 22 + u16::from_be_bytes([data[20],data[21]]) as usize;
    if end > data.len() { std::process::exit(2); }
    let mut packet = &data[end..];
    let old = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    if packet.len() != 1 || !bigremove::check(&data[22..end],&data[..20],packet[0],&old,&new) {
        std::process::exit(2);
    }
}
