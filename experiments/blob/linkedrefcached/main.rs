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

fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<2 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[0],input[1]]) as usize;
    if len>4096 || input.len()<2+len { std::process::exit(2); }
    let (value,tail) = input[2..].split_at(len);
    *input = tail;
    value
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(2910001).read_to_end(&mut data).unwrap();
    let mut data = data.as_slice();
    let request = field(&mut data);
    let name = field(&mut data);
    let mut rows = Vec::new();
    if data.len() < 83 || data.len() > 2900081 { std::process::exit(2); }
    let (prefix,data) = data.split_at(81);
    let end = 2 + u16::from_be_bytes([data[0],data[1]]) as usize;
    if end > data.len() { std::process::exit(2); }
    let mut packet = &data[end..];
    let old = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    if packet.len() < 4 { std::process::exit(2); }
    let size = u32::from_be_bytes([packet[0],packet[1],packet[2],packet[3]]) as usize;
    if size > packet.len()-4 { std::process::exit(2); }
    let raw = &packet[4..4+size];
    packet = &packet[4+size..];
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
    let (ok,n) = linkedrefcached::checked(request,name,&prefix[..41],&prefix[41..],&data[2..end],&old,&new,raw,&rows,&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
