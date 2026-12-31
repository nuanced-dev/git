use std::io::{self, Read, Write};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes).unwrap();
    if bytes.len() < 2 || bytes.len() > 4351 { std::process::exit(2); }
    let len = u16::from_be_bytes([bytes[0],bytes[1]]) as usize;
    if len > bytes.len()-2 { std::process::exit(2); }
    let (parent,name) = bytes[2..].split_at(len);
    let mut out = vec![0u8;bytes.len()-usize::from(len == 0)];
    if !treefiles::checked(parent,name,&mut out) { std::process::exit(2); }
    io::stdout().write_all(&out).unwrap();
}
