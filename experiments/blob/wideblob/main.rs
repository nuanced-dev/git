use std::io::{self,Read,Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().take(10000134).read_to_end(&mut packet).unwrap();
    if packet.len()<121 { std::process::exit(2); }
    let (id,rest) = packet.split_at(40);
    let (name,rest) = rest.split_at(41);
    let (digest,raw) = rest.split_at(40);
    let (ok,body) = wideblob::checked(id,name,digest,raw);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(body).unwrap();
}
