use std::io::{self, Read, Write};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes).unwrap();
    if bytes.len() < 3 || bytes[0] > 1 { std::process::exit(2); }
    let n = u16::from_be_bytes([bytes[1],bytes[2]]) as usize;
    if n > bytes.len()-3 { std::process::exit(2); }
    let (a,b) = bytes[3..].split_at(n);
    let (valid,status) = workdiff::classify(a, bytes[0] == 1, b);
    if !valid { std::process::exit(2); }
    io::stdout().write_all(&[status]).unwrap();
}
