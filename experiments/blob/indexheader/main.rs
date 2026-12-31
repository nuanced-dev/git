use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    if input.first() == Some(&0) && input.len() == 5 {
        let n = u32::from_le_bytes(input[1..].try_into().unwrap());
        let mut header = vec![0u8;12];
        indexheader::checked(n,&mut header);
        io::stdout().write_all(&header).unwrap();
    } else if input.first() == Some(&1) {
        let (ok,n) = indexheader::decode(&input[1..]);
        if !ok { std::process::exit(2); }
        io::stdout().write_all(&n.to_le_bytes()).unwrap();
    } else {
        std::process::exit(2);
    }
}
