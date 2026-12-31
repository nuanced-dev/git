use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let (ok, count, tail) = indexrecords::parse(&input);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(&count.to_be_bytes()).unwrap();
    out.write_all(tail).unwrap();
}
