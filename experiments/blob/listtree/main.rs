use std::io::{self, Read, Write};

fn main() {
    let mut body = Vec::new();
    io::stdin().read_to_end(&mut body).unwrap();

    // At least six mode bytes including space, one name byte, a NUL
    // and twenty ID bytes. No count or name lengths come from a sidecar.
    let mut entries = Vec::new();
    while entries.len() < 9999 / 28 {
        entries.push(trees::Entry::Item(false, b"", b""));
    }
    let mut scratch = vec![0u8; 9999];
    let mut out = vec![0u8; 357*309];
    let (ok, n) = listtree::checked(&body, &mut entries, &mut scratch, &mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
