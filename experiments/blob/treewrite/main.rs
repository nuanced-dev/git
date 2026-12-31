use std::io::{self, Read, Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let Some((op, rest)) = input.split_first() else { std::process::exit(2); };
    let mut scratch = vec![0u8;10009];
    let mut buf = vec![0u8;10011];
    let mut stdout = io::stdout();
    if *op == 0 {
        let raw = frames::checked(1,rest,&mut scratch,&mut buf);
        if raw.is_empty() { std::process::exit(2); }
        stdout.write_all(raw).unwrap();
        return;
    }
    if *op > 2 || rest.len() < 42 { std::process::exit(2); }
    let (id, data) = rest.split_at(40);
    let n = (data[0] as usize) * 256 + data[1] as usize;
    if data.len() < n + 2 { std::process::exit(2); }
    let (body, old) = data[2..].split_at(n);
    if *op == 1 && !old.is_empty() { std::process::exit(2); }
    let mut path = vec![0u8;41];
    let mut entries = Vec::new();
    while entries.len() < 9999 / 28 {
        entries.push(trees::Entry::Item(false, b"", b""));
    }
    let (ok, raw) = treewrite::checked(id,body,&mut entries,*op == 2,old,&mut path,&mut scratch,&mut buf);
    if !ok { std::process::exit(2); }
    stdout.write_all(&path).unwrap();
    stdout.write_all(raw).unwrap();
}
