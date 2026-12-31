use std::io::{self,Read,Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(10008281).read_to_end(&mut input).unwrap();
    if input.len()<2 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[0],input[1]]) as usize;
    if n>4094 || input.len()<93+n+n { std::process::exit(2); }
    let (path,tail) = input[2..].split_at(n);
    let (oid,rest) = tail.split_at(40);
    let (row,body) = rest.split_at(51+n);
    let mut dst = vec![0;n];
    let mut data = vec![0;body.len()];
    if !linkedall::checked(path,oid,row,body,&mut dst,&mut data) {
        std::process::exit(2);
    }
    let mut out = io::stdout().lock();
    out.write_all(&dst).unwrap();
    out.write_all(&data).unwrap();
}
