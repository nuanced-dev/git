use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    let mut data = &packet[..];
    let mut entries = Vec::new();
    while !data.is_empty() {
        if data.len() < 22 || data[0] > 1 { std::process::exit(2); }
        let n = data[1] as usize;
        if data.len() < 22+n { std::process::exit(2); }
        entries.push(trees::Entry::Item(data[0] == 1, &data[22..22+n], &data[2..22]));
        data = &data[22+n..];
    }
    let mut out = vec![0u8;9999];
    let (ok,n) = nestedtree::checked(&entries,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
