use std::io::{self, Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(10645).read_to_end(&mut input).unwrap();
    if input.len() < 123 || input.len() > 10644 { std::process::exit(2); }
    let mid = 123 + input[121] as usize;
    let end = mid + input[122] as usize;
    if end > input.len() { std::process::exit(2); }
    if !commitidentity::checked(&input[123..mid],&input[mid..end],&input[..40],
                               &input[40..81],&input[81..121],&input[end..],
                               &mut [0;41],&mut vec![0;10009],&mut vec![0;10011]) {
        std::process::exit(2);
    }
}
