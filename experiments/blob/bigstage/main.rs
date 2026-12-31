use std::io::{self, Read, Write};

fn rows(data: &[u8]) -> Option<Vec<u8>> {
    if data.len() < 12 || data.len() > 1048556 { return None; }
    let (header, mut body) = data.split_at(12);
    let (valid, mut remaining) = indexheader::decode(header);
    if !valid { return None; }
    let mut prev: &[u8] = &[];
    let mut rows = Vec::new();
    let mut buf = vec![0u8; 530560];
    while remaining > 0 {
        let k = remaining.min(128);
        let (ok, n, last, tail) = bigstage::checked(k,prev,body,&mut buf);
        if !ok { return None; }
        rows.extend_from_slice(&buf[..n]);
        prev = last;
        body = tail;
        remaining -= k;
    }
    if !body.is_empty() {
        if body.len() < 8 || &body[..4] != b"TREE" { return None; }
        let n = u32::from_be_bytes([body[4],body[5],body[6],body[7]]);
        if n as usize != body.len()-8 { return None; }
    }
    Some(rows)
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(1048557).read_to_end(&mut data).unwrap();
    match rows(&data) {
        Some(output) => io::stdout().write_all(&output).unwrap(),
        None => std::process::exit(2)
    }
}
