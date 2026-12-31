use std::io::{self, Read, Write};

fn main() {
    let mut raw = Vec::new();
    io::stdin().read_to_end(&mut raw).unwrap();
    if !showfile::valid(16,&raw) { std::process::exit(2); }
    let mut p = &raw[..];
    let mut out = io::stdout();
    loop {
        let (name,tail) = showfile::split(p);
        out.write_all(&[name.len() as u8]).unwrap();
        out.write_all(name).unwrap();
        if tail.is_empty() { break; }
        p = &tail[1..];
    }
}
