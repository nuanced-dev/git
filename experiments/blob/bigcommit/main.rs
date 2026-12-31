use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(10267).read_to_end(&mut b).unwrap();
    if b.len() < 124 || b[0] > 80 || b[1] > 63 { std::process::exit(2); }
    let h = 2+b[0] as usize;
    let n = h+b[1] as usize;
    if b.len() < n+122 { std::process::exit(2); }
    let who = b"Test <test@example.org> 1117148400 +0000";
    let mut buf = vec![0u8;10000];
    let mut out = vec![0u8;9999];
    let (ok,body) = bigcommit::checked(&b[2..h],&b[n..n+41],&b[h..n],
        &b[n+41..n+82],&b[n+82..n+122],who,&b[n+122..],&mut buf,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
