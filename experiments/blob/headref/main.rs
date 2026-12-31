use std::io::{self, Read, Write};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes).unwrap();
    let (ok, symbolic, target) = headref::decode(&bytes);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(&[symbolic as u8]).unwrap();
    out.write_all(target).unwrap();
}
