use std::io::{self,Read,Write};
use rebuild::Entry;

fn main() {
    let mut data = Vec::new();
    io::stdin().take(331486).read_to_end(&mut data).unwrap();
    if data.len() < 162 || data.len() > 331485 || data[0] >= 32 { std::process::exit(2); }
    let (tip,mut rest) = data[1..].split_at(40);
    let mut xs = Vec::new();
    for _ in 0..=data[0] {
        if rest.len() < 42 { std::process::exit(2); }
        let end = 42+u16::from_be_bytes([rest[40],rest[41]]) as usize;
        if end > rest.len() { std::process::exit(2); }
        xs.push(Entry::Item(&rest[..40],&rest[42..end]));
        rest = &rest[end..];
    }
    if rest.len() < 121 || rest.len() > 10132 { std::process::exit(2); }
    let (ok,tree) = readancestor::checked(tip,data[0],&xs,&rest[..40],&rest[40..81],
        &rest[81..121],&rest[121..]);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(tree).unwrap();
}
