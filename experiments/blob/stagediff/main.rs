use std::io::{self, Read, Write};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes).unwrap();
    if bytes.is_empty() || bytes.len()-1 < bytes[0] as usize { std::process::exit(2); }
    let (old,new) = bytes[1..].split_at(bytes[0] as usize);
    let (valid,status) = stagediff::classify(old,new);
    if !valid { std::process::exit(2); }
    io::stdout().write_all(&[status]).unwrap();
}
