use std::io::{self,Read};

fn field<'a>(data: &mut &'a [u8]) -> &'a [u8] {
    if data.len()<2 { std::process::exit(2); }
    let n = u16::from_be_bytes([data[0],data[1]]) as usize;
    if n>4160 || data.len()<2+n { std::process::exit(2); }
    let (field,tail) = data[2..].split_at(n);
    *data = tail;
    field
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(4194305).read_to_end(&mut data).unwrap();
    if data.len()>4194304 { std::process::exit(2); }
    let mut packet = &data[..];
    while !packet.is_empty() {
        let d = field(&mut packet);
        let observed = field(&mut packet);
        let old = field(&mut packet);
        let target = field(&mut packet);
        let out = field(&mut packet);
        if !statmixed::verify(d,observed,old,target,out) { std::process::exit(2); }
    }
}
