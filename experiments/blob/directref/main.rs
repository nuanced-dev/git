use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let Some((op, data)) = input.split_first() else { std::process::exit(2); };
    let mut line = vec![0u8;41];
    let (ok, bytes) = match *op {
        0 => (directref::checked(data,&mut line), &line[..]),
        1 => directref::decode(data),
        2 => (directref::branch(data), data),
        _ => std::process::exit(2),
    };
    if !ok { std::process::exit(2); }
    io::stdout().write_all(bytes).unwrap();
}
