use std::io::{self, Read, Write};

fn main() {
    let mut head = Vec::new();
    io::stdin().take(81).read_to_end(&mut head).unwrap();
    let (ok,_,line) = currentbranch::current(&head);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(line).unwrap();
}
