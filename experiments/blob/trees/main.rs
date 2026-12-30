use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let mut data = &input[..];
    let mut ops = Vec::new();
    let mut size = 0usize;
    let mut names: Vec<&[u8]> = Vec::new();
    let mut prev = Vec::new();
    while !data.is_empty() {
        if data.len() < 22 || data[0] > 1 { std::process::exit(2); }
        let n = data[1] as usize;
        if n == 0 || data.len() < 22+n { std::process::exit(2); }
        let name = &data[2..2+n];
        if name.contains(&0) || name.contains(&47) || names.contains(&name) { std::process::exit(2); }
        names.push(name);
        let mut sort = vec![0u8;256];
        let dir = data[0] == 1;
        let key = trees::checked_key(dir,name,&mut sort);
        if trees::order(&prev[..], key) != std::cmp::Ordering::Less { std::process::exit(2); }
        prev.clear();
        prev.extend_from_slice(key);
        ops.push(trees::Entry::Item(dir,name,&data[2+n..22+n]));
        size += n + if dir { 27 } else { 28 };
        if size > 9999 { std::process::exit(2); }
        data = &data[22+n..];
    }
    let mut body = vec![0u8;size];
    trees::checked(&ops, &mut body);
    io::stdout().write_all(&body).unwrap();
}
