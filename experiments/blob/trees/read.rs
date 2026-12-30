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
    let (ok, count) = trees::decode(&body, &mut entries, &mut scratch);
    if !ok { std::process::exit(2); }

    // Expose the recovered records in the original serializer's input format.
    let mut out = io::stdout();
    for entry in &entries[..count] {
        match entry {
            trees::Entry::Item(dir, name, oid) => {
                out.write_all(&[if *dir { 1 } else { 0 }, name.len() as u8]).unwrap();
                out.write_all(name).unwrap();
                out.write_all(oid).unwrap();
            }
        }
    }
}
