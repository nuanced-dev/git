use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    if input.len() < 2 { std::process::exit(2); }
    let mut scratch = vec![0u8;9999];
    let (ok, kind, oid) = commitlink::checked(input[0],input[1],&input[2..],&mut scratch);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(&[kind]).unwrap();
    out.write_all(oid).unwrap();
}
