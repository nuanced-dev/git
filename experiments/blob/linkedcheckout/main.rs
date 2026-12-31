use std::io::{self,Read,Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(112378).read_to_end(&mut input).unwrap();
    if input.len()<5 { std::process::exit(2); }
    let m = u16::from_be_bytes([input[0],input[1]]) as usize;
    let n = u16::from_be_bytes([input[2],input[3]]) as usize;
    if m>4094 || n>4094 || input.len()<96+m+n+n { std::process::exit(2); }
    let (path,tail) = input[5+m..].split_at(n);
    let (oid,rest) = tail.split_at(40);
    let (row,body) = rest.split_at(51+n);
    let mut dst = vec![0;4+n];
    let mut data = vec![0;body.len()];
    if !linkedcheckout::checked(&input[4..4+m],input[4+m],path,oid,row,body,&mut dst,&mut data) {
        std::process::exit(2);
    }
    let mut out = io::stdout().lock();
    out.write_all(&dst).unwrap();
    out.write_all(&data).unwrap();
}
