use std::io::{self,Read};

fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<2 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[0],input[1]]) as usize;
    if len>4096 || input.len()<2+len { std::process::exit(2); }
    let (value,tail) = input[2..].split_at(len);
    *input = tail;
    value
}

fn main() {
    let mut bytes = Vec::new();
    io::stdin().take(17000).read_to_end(&mut bytes).unwrap();
    let mut data = bytes.as_slice();
    let head = field(&mut data);
    let branch = field(&mut data);
    let tip = field(&mut data);
    let detached = field(&mut data);
    if !linkedsetup::check(head,branch,tip,detached,data) {
        std::process::exit(2);
    }
}
