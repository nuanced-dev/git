use std::io::{self, Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(20134).read_to_end(&mut input).unwrap();
    if input.len() < 123 || input.len() > 20133 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[121],input[122]]) as usize;
    if n > 9999 || input.len() < 123+n { std::process::exit(2); }
    if !commitmessage::checked(&input[123..123+n],&input[..40],&input[40..81],
                              &input[81..121],&input[123+n..],&mut [0;41],
                              &mut vec![0;10009],&mut vec![0;10011]) {
        std::process::exit(2);
    }
}
