use std::io::{self,Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(20706).read_to_end(&mut input).unwrap();
    if input.len()<2 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[0],input[1]]) as usize;
    if n==0 || n>4094 || input.len()!=235+5*n { std::process::exit(2); }
    let (p,tail) = input[2..].split_at(n);
    let (working,tail) = tail.split_at(n);
    let (ids,rows) = tail.split_at(80);
    let (before,tail) = rows.split_at(51+n);
    let (added,restored) = tail.split_at(51+n);
    if !linkededit::check(p,working,&ids[..40],&ids[40..],before,added,restored) {
        std::process::exit(2);
    }
}
