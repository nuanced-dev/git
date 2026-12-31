use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    if input.len() < 20 { std::process::exit(2); }
    let (digest, index) = input.split_at(20);
    let (ok,count,content) = indexfile::parse(index,digest);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(&count.to_be_bytes()).unwrap();
    out.write_all(content).unwrap();
}
