use std::io::{self, Read};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().take(20134).read_to_end(&mut bytes).unwrap();
    if bytes.len() < 123 || bytes.len() > 20133 { std::process::exit(2); }
    let n = u16::from_be_bytes([bytes[121], bytes[122]]) as usize;
    if bytes.len() < 123+n { std::process::exit(2); }
    let (raw,captured) = bytes[123..].split_at(n);
    if !blobguard::checked(&bytes[..40],&bytes[40..81],&bytes[81..121],raw,captured,
                           &mut [0;41],&mut vec![0;10009],&mut vec![0;10011]) {
        std::process::exit(2);
    }
}
