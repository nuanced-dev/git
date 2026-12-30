use std::io::{self, Read, Write};

fn main() {
    let mut x = Vec::new();
    io::stdin().read_to_end(&mut x).unwrap();
    let mut scratch = vec![0u8; 10009];
    let (valid, b) = decode::checked(&x, &mut scratch);
    if !valid { std::process::exit(2); }
    io::stdout().write_all(b).unwrap();
}
