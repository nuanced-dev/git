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
    io::stdin().take(1200001).read_to_end(&mut data).unwrap();
    if data.len() < 22 || data.len() > 1200000 { std::process::exit(2); }
    let end = 22 + u16::from_be_bytes([data[20],data[21]]) as usize;
    if end > data.len() { std::process::exit(2); }
    let mut packet = &data[end..];
    let old = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    if packet.len() < 4 { std::process::exit(2); }
    let mode = u32::from_be_bytes([packet[0],packet[1],packet[2],packet[3]]);
    let mut out = vec![0u8;100010];
    if packet.len()<8 { std::process::exit(2); }
    let n = u32::from_be_bytes(packet[4..8].try_into().unwrap()) as usize;
    if n > packet.len()-8 || !linkedinsert::checked(&data[22..end],mode,&packet[8..8+n],&packet[8+n..],&data[..20],&old,&new,&mut out) {
        std::process::exit(2);
    }
}
