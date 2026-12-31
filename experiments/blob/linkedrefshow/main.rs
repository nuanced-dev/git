use std::io::{self,Read,Write};

fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<2 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[0],input[1]]) as usize;
    if len>4200 || input.len()<2+len { std::process::exit(2); }
    let (value,tail) = input[2..].split_at(len);
    *input = tail;
    value
}

fn main() {
    let mut bytes = Vec::new();
    io::stdin().take(22000).read_to_end(&mut bytes).unwrap();
    let mut data = bytes.as_slice();
    let arg = field(&mut data);
    let branch = field(&mut data);
    let path = field(&mut data);
    let line = field(&mut data);
    if data.len()>4137 || !linkedrefshow::check(arg,branch,path,line,data) {
        std::process::exit(2);
    }
    io::stdout().write_all(data).unwrap();
}
