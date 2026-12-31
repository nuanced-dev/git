use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let (ok, path) = headfile::parse(&input);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(path).unwrap();
}
