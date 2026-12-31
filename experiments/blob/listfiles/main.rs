use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    if packet.len() < 20 { std::process::exit(2); }
    let (digest, index) = packet.split_at(20);
    let mut out = vec![0u8; 524160];
    let (ok, n) = listfiles::checked(index, digest, &mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
