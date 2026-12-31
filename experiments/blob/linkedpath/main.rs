use std::io::{self,Read,Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(8277).read_to_end(&mut input).unwrap();
    if input.len()<43 || input.len()>8276 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[41],input[42]]) as usize;
    if len==0 || len>4096 || input.len()<43+len { std::process::exit(2); }
    let (path,request) = input[43..].split_at(len);
    if !linkedpath::selected(&input[..41],path,request) { std::process::exit(2); }
    io::stdout().write_all(request).unwrap();
}
