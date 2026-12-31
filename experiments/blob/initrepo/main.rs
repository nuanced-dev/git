use std::io::{self,Read,Write};

fn main() {
    let mut name = Vec::new();
    io::stdin().take(64).read_to_end(&mut name).unwrap();
    let mut head = vec![0u8;17+name.len()];
    let mut cfg = vec![0u8;93];
    if !initrepo::checked(&name,&mut head,&mut cfg) { std::process::exit(2); }
    io::stdout().write_all(&cfg).unwrap();
    io::stdout().write_all(&head).unwrap();
}
