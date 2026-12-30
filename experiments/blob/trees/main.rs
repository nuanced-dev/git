use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();

    // Predict allocation sizes only. The verified driver independently
    // consumes the complete wire input and checks both buffer sizes.
    let mut ops = Vec::new();
    let mut size = 0usize;
    let mut data = &input[..];
    while !data.is_empty() {
        if data.len() < 2 { std::process::exit(2); }
        let n = data[1] as usize;
        size += n + if data[0] == 1 { 27 } else { 28 };
        if size > 9999 || data.len() < 22+n { std::process::exit(2); }
        ops.push(trees::Entry::Item(false, b"", b""));
        data = &data[22+n..];
    }
    let mut body = vec![0u8;size];
    if !trees::serialize(&input, &mut ops, &mut body) { std::process::exit(2); }
    io::stdout().write_all(&body).unwrap();
}
