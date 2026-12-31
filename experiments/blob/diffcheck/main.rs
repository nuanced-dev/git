use std::io::{self, Read, Write};

fn snapshot<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    let mut items = Vec::new();
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    for _ in 0..count {
        let b = *data;
        if b.len() < 42 { std::process::exit(2); }
        let end = 42 + u16::from_be_bytes([b[40],b[41]]) as usize;
        if end > b.len() { std::process::exit(2); }
        items.push(rebuild::Entry::Item(&b[42..end],&b[..40]));
        *data = &b[end..];
    }
    items
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(2128643).read_to_end(&mut data).unwrap();
    let mut rows = Vec::new();
    let mut packet = &data[..];
    let old = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    while !packet.is_empty() {
        if packet.len() < 5 || rows.len() >= 256 { std::process::exit(2); }
        let i = 5 + packet[0] as usize;
        let j = i + packet[1] as usize;
        let end = j + u16::from_be_bytes([packet[3],packet[4]]) as usize;
        if packet.len() < end { std::process::exit(2); }
        rows.push(treediff::Entry::Item(&packet[5..i],&packet[i..j],packet[2],&packet[j..end]));
        packet = &packet[end..];
    }
    let mut scratch = vec![0u8;4097];
    let mut out = vec![0u8;1048832];
    let (ok,n) = diffcheck::checked(&old,&new,&rows,&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
