use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let Some((&width, data)) = input.split_first() else { std::process::exit(2); };
    if data.len() < width as usize { std::process::exit(2); }
    let (id, name) = data.split_at(width as usize);
    let mut out = vec![0u8; 4160];
    let (ok,n) = indexencode::checked(id,name,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
