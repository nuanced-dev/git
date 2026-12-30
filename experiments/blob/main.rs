use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().read_to_end(&mut b).unwrap();
    if b.len() >= 10000 { std::process::exit(2); }
    let mut out = vec![0u8; 10009];
    let bytes = blob::checked(&b, &mut out);
    io::stdout().write_all(bytes).unwrap();
}
