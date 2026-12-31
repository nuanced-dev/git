use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let Some((kind, body)) = input.split_first() else { std::process::exit(2); };
    let mut scratch = vec![0u8; 10009];
    let mut out = vec![0u8; 10011];
    let frame = frames::checked(*kind, body, &mut scratch, &mut out);
    if frame.is_empty() { std::process::exit(2); }
    io::stdout().write_all(frame).unwrap();
}
