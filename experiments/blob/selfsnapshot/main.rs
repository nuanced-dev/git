use std::io::{self,Read};

fn main() {
    let mut b = Vec::new();
    io::stdin().read_to_end(&mut b).unwrap();
    if b.len() < 42 || b[1] > 1 { std::process::exit(2); }
    let k = 42+40*(b[1] as usize);
    let mut scratch = vec![0u8;9999];
    if b.len() < k || !selfsnapshot::checked(b[0],&b[2..42],&b[42..k],&b[k..],&mut scratch) {
        std::process::exit(2);
    }
}
