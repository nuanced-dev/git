use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(10122).read_to_end(&mut b).unwrap();
    if b.len()<122 || b.len()>=10122 { std::process::exit(2); }
    let who = b"Test <test@example.org> 1117148400 +0000";
    let mut buf = vec![0u8;10000];
    let mut out = vec![0u8;9999];
    let (ok,body) = linkedcommit::checked(&b[..41],&b[41..82],&b[82..122],who,&b[122..],&mut buf,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
