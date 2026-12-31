use std::io::{self,Read};
fn main() {
    let mut data = Vec::new();
    io::stdin().take(128*81+1).read_to_end(&mut data).unwrap();
    if data.len()%81 != 0 { std::process::exit(2); }
    let mut items = Vec::new();
    for row in data.chunks_exact(81) {
        items.push(rebuild::Entry::Item(&row[..40],&row[40..]));
    }
    if !presenttree::checked(&items) { std::process::exit(2); }
}
