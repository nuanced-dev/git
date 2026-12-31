use std::io::{self, Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(100112).read_to_end(&mut input).unwrap();
    if input.len() < 101 { std::process::exit(2); }
    let (staged, rest) = input.split_at(20);
    let (name, rest) = rest.split_at(41);
    let (digest, raw) = rest.split_at(40);
    if !largelevel::checked(staged, name, digest, raw, &mut vec![0;10009], &mut vec![0;10011]) {
        std::process::exit(2);
    }
}
