use std::io::{self, Read, Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    let Some((op, rest)) = data.split_first() else { std::process::exit(2); };
    let mut path = vec![0u8;41];
    let mut stdout = io::stdout();
    if *op == 0 {
        if !loosepath::checked(true, rest, &mut path) { std::process::exit(2); }
        stdout.write_all(&path).unwrap();
        return;
    }
    if *op != 1 || rest.len() < 121 { std::process::exit(2); }
    let (id, rest) = rest.split_at(40);
    let (name, rest) = rest.split_at(41);
    let (digest, raw) = rest.split_at(40);
    let mut scratch = vec![0u8;10009];
    let mut out = vec![0u8;10011];
    let (ok, kind, body) = looseread::checked(id,name,digest,raw,&mut path,&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    stdout.write_all(&[kind]).unwrap();
    stdout.write_all(body).unwrap();
}
