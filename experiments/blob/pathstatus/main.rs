use std::io::{self, Read, Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    if data.len() < 2 || data.len() > 4096 { std::process::exit(2); }
    let mut out = vec![0u8;data.len()+2];
    let (ok,emit) = pathstatus::checked(data[0],data[1],&data[2..],&mut out);
    if !ok { std::process::exit(2); }
    if emit { io::stdout().write_all(&out).unwrap(); }
}
