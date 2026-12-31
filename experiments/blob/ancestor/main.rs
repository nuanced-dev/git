use std::io::{self,Read,Write};
use rebuild::Entry;

fn main() {
    let mut data = Vec::new();
    io::stdin().take(321354).read_to_end(&mut data).unwrap();
    if data.len() < 41 { std::process::exit(2); }
    let (tip,mut rest) = data[1..].split_at(40);
    let mut xs = Vec::new();
    while !rest.is_empty() {
        if rest.len() < 42 || xs.len() == 32 { std::process::exit(2); }
        let end = 42+u16::from_be_bytes([rest[40],rest[41]]) as usize;
        if end > rest.len() { std::process::exit(2); }
        xs.push(Entry::Item(&rest[..40],&rest[42..end]));
        rest = &rest[end..];
    }
    let mut out = vec![0;41];
    if !ancestor::checked(tip,data[0],&xs,&mut vec![0;9999],&mut out) { std::process::exit(2); }
    io::stdout().write_all(&out).unwrap();
}
