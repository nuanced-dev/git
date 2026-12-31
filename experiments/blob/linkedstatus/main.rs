use std::io::{self,Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(12458).read_to_end(&mut input).unwrap();
    if input.len()<83 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[81],input[82]]) as usize;
    if n==0 || n>4094 || input.len()!=175+3*n { std::process::exit(2); }
    let (path,tail) = input[83..].split_at(n);
    let (request,row) = tail.split_at(41+n);
    if !linkedstatus::bound(&input[..41],path,request,&input[41..81],row) { std::process::exit(2); }
}
