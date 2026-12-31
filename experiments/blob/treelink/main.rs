use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    if packet.len() < 2 { std::process::exit(2); }
    let end = 2 + packet[1] as usize;
    if end > packet.len() { std::process::exit(2); }
    let mut entries = Vec::new();
    while entries.len() < 9999 / 28 {
        entries.push(trees::Entry::Item(false, b"", b""));
    }
    let mut scratch = vec![0u8;9999];
    let (ok,dir,oid) = treelink::checked(packet[0], &packet[end..], &packet[2..end],
                                         &mut entries, &mut scratch);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    out.write_all(&[dir as u8]).unwrap();
    out.write_all(oid).unwrap();
}
