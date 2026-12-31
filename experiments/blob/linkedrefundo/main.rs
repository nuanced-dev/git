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
    io::stdin().take(2300001).read_to_end(&mut data).unwrap();
    if data.len()>2300000 { std::process::exit(2); }
    let mut packet = data.as_slice();
    let [branch,line,a,p,r,h,b,q,s,k]: [&[u8];10] = std::array::from_fn(|_| field(&mut packet));
    if packet.is_empty() { std::process::exit(2); }
    let count = packet[0];
    packet = &packet[1..];
    let tree = snapshot(&mut packet);
    let old = snapshot(&mut packet);
    let mid = snapshot(&mut packet);
    let new = snapshot(&mut packet);
    if !packet.is_empty() || !linkedrefundo::check(branch,line,a,p,r,h,b,q,s,k,count,&tree,&old,&mid,&new) {
        std::process::exit(2);
    }
}
