use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(100000).read_to_end(&mut input).unwrap();
    let mut output = vec![0; 100010];
    let frame = largewrite::checked(&input, &mut output);
    if frame.is_empty() { std::process::exit(2); }
    io::stdout().write_all(frame).unwrap();
}
