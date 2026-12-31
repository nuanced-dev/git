use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().read_to_end(&mut b).unwrap();
    if b.len() < 41 || b[0] > 2 { std::process::exit(2); }
    let n = 41+40*(b[0] as usize);
    if b.len() < n { std::process::exit(2); }
    let k = if b[0] == 0 { 41 } else { 81 };
    let who = b"Test <test@example.org> 1117148400 +0000";
    let mut buf = vec![0u8;10000];
    let mut out = vec![0u8;9999];
    let (ok,body) = makecommit::checked(&b[1..41],&b[41..k],&b[k..n],who,&b[n..],&mut buf,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
