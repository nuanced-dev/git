use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let mut scratch = vec![0u8; 10009];
    let mut out = vec![0u8; 10011];
    let (ok, kind, body) = unframe::checked(&input, &mut scratch, &mut out);
    if !ok { std::process::exit(2); }
    let mut stdout = io::stdout();
    stdout.write_all(&[kind]).unwrap();
    stdout.write_all(body).unwrap();
}
