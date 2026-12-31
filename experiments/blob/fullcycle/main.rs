use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(10256).read_to_end(&mut b).unwrap();
    if b.len()<244 || b.len()>=10256 { std::process::exit(2); }
    let who = b"Test <test@example.org> 1117148400 +0000";
    let mut out = vec![0u8;9999];
    let (ok,body) = fullcycle::checked(&b[..41],&b[41..82],&b[82..122],&b[244..],
        &b[122..163],&b[163..204],&b[204..244],who,b"Stage the linked decoder\n",
        &mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
