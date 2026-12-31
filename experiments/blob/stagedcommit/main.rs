use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(10082).read_to_end(&mut b).unwrap();
    if b.len() < 42 || b[0] > 1 { std::process::exit(2); }
    let n = 42+40*(b[0] as usize);
    if b.len() < n { std::process::exit(2); }
    let who = b"Test <test@example.org> 1117148400 +0000";
    let mut buf = vec![0u8;10000];
    let mut out = vec![0u8;9999];
    let (ok,body) = stagedcommit::checked(&b[1..42],&b[42..n],who,&b[n..],&mut buf,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
