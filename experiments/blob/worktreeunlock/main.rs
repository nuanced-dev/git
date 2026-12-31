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
    io::stdin().take(34000).read_to_end(&mut bytes).unwrap();
    let mut data = bytes.as_slice();
    let file = field(&mut data);
    let back = field(&mut data);
    let admin = field(&mut data);
    let marker = field(&mut data);
    let common = field(&mut data);
    let dst = field(&mut data);
    let reason = field(&mut data);
    let saved = field(&mut data);
    if !worktreeunlock::check(file,back,admin,marker,common,dst,!reason.is_empty(),reason,saved,data) {
        std::process::exit(2);
    }
}
