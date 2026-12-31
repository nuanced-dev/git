use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(10134).read_to_end(&mut input).unwrap();
    if input.len() < 122 || input.len() > 10133 { std::process::exit(2); }
    let (ok,tree) = linkedtree::checked(&input[..41],&input[41..82],&input[82..122],&input[122..]);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&tree).unwrap();
}
