use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(10133).read_to_end(&mut input).unwrap();
    if input.len() < 121 || input.len() > 10132 { std::process::exit(2); }
    let (ok,tree) = readhead::checked(&input[..40],&input[40..81],&input[81..121],&input[121..],
                                       &mut [0;41],&mut vec![0;10009],&mut vec![0;10011]);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(tree).unwrap();
}
