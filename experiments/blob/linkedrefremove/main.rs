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

fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<2 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[0],input[1]]) as usize;
    if len>4200 || input.len()<2+len { std::process::exit(2); }
    let (value,tail) = input[2..].split_at(len);
    *input = tail;
    value
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(1710001).read_to_end(&mut data).unwrap();
    let mut data = data.as_slice();
    let arg = field(&mut data);
    let branch = field(&mut data);
    if data.len()<83 || data.len()>1700000 { std::process::exit(2); }
    let n = u16::from_be_bytes([data[81],data[82]]) as usize;
    if n==0 || n>4094 || data.len()<124+2*n { std::process::exit(2); }
    let (path,tail) = data[83..].split_at(n);
    let (request,mut packet) = tail.split_at(41+n);
    if packet.is_empty() { std::process::exit(2); }
    let count = packet[0];
    packet = &packet[1..];
    let tree = snapshot(&mut packet);
    let old = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    if !packet.is_empty() || !linkedrefremove::check(arg,branch,&data[..41],path,request,&data[41..81],count,&tree,&old,&new) {
        std::process::exit(2);
    }
}
