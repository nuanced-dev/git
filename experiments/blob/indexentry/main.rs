use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let (ok, id, name, rest) = indexentry::parse(&input);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(id).unwrap();
    out.write_all(name).unwrap();
    out.write_all(&[0]).unwrap();
    out.write_all(rest).unwrap();
}
