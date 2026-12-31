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
    io::stdin().take(45000).read_to_end(&mut bytes).unwrap();
    let mut data = bytes.as_slice();
    let head = field(&mut data);
    let source = field(&mut data);
    let reference = field(&mut data);
    let dest = field(&mut data);
    let proposed = field(&mut data);
    let sibling = field(&mut data);
    let name = field(&mut data);
    let digest = field(&mut data);
    let (ok,line) = linkedfull::checked(head,source,reference,dest,proposed,sibling,name,digest,data);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&line).unwrap();
}
