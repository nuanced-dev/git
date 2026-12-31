use std::io::{self,Read,Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(12498).read_to_end(&mut input).unwrap();
    if input.len()<123 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[81],input[82]]) as usize;
    if n==0 || n>4094 || input.len()!=215+3*n { std::process::exit(2); }
    let (old,rest) = input[83..].split_at(40);
    let (path,tail) = rest.split_at(n);
    let (request,row) = tail.split_at(41+n);
    let mut out = vec![0;n+3];
    let (ok,code) = linkeddiff::checked(&input[..41],path,request,old,&input[41..81],row,&mut out);
    if !ok { std::process::exit(2); }
    if code!=0 { io::stdout().write_all(&out).unwrap(); }
}
