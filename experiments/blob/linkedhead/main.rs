use std::io::{self,Read,Write};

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
    io::stdin().take(16600).read_to_end(&mut bytes).unwrap();
    let mut data = bytes.as_slice();
    let file = field(&mut data);
    let back = field(&mut data);
    let admin = field(&mut data);
    let marker = field(&mut data);
    let common = field(&mut data);
    let head = field(&mut data);
    let branch = field(&mut data);
    if !linkedstage::check(file,back,admin,marker,common) { std::process::exit(2); }
    let (ok,line) = linkedhead::resolve(!branch.is_empty(),head,branch,data);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(line).unwrap();
}
