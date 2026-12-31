use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(10307).read_to_end(&mut b).unwrap();
    if b.len()<2 || b[0]>80 || b[1]>63 { std::process::exit(2); }
    let n = 2+b[0] as usize;
    let end = n+b[1] as usize;
    if b.len()<end { std::process::exit(2); }
    let (sym,branch,b) = (&b[2..n],&b[n..end],&b[end..]);
    if b.len()<162 || b.len()>=10162 { std::process::exit(2); }
    let who = b"Test <test@example.org> 1117148400 +0000";
    let mut buf = vec![0u8;10000];
    let mut out = vec![0u8;9999];
    let (ok,body) = linkededitcommit::checked(sym,branch,&b[..41],&b[41..82],&b[82..122],&b[122..162],who,&b[162..],&mut buf,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
