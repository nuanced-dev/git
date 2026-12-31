use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(104096).read_to_end(&mut input).unwrap();
    if input.len() < 2 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[0],input[1]]) as usize;
    if input.len() < 2+n { std::process::exit(2); }
    let (path,body) = input[2..].split_at(n);
    let mut dst = vec![0;4+n];
    let mut data = vec![0;body.len()];
    if !largecheckout::checked(path,body,&mut dst,&mut data) { std::process::exit(2); }
    let mut out = io::stdout().lock();
    out.write_all(&dst).unwrap();
    out.write_all(&data).unwrap();
}
