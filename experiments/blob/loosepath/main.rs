use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let Some((op, data)) = input.split_first() else { std::process::exit(2); };
    if *op > 1 { std::process::exit(2); }
    let mut out = vec![0u8; if *op == 0 { 41 } else { 40 }];
    if !loosepath::checked(*op == 0, data, &mut out) { std::process::exit(2); }
    io::stdout().write_all(&out).unwrap();
}
