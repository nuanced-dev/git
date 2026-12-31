use std::io::{self, Read};

fn snapshot<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    let mut items = Vec::new();
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    for _ in 0..count {
        let b = *data;
        if b.len() < 42 { std::process::exit(2); }
        let end = 42 + u16::from_be_bytes([b[40],b[41]]) as usize;
        if end > b.len() { std::process::exit(2); }
        items.push(rebuild::Entry::Item(&b[42..end],&b[..40]));
        *data = &b[end..];
    }
    items
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(48017).read_to_end(&mut data).unwrap();
    if data.len() > 48016 { std::process::exit(2); }
    let mut body = &data[..];
    let files = snapshot(&mut body);
    let mut entries = Vec::new();
    while entries.len() < 128 {
        entries.push(trees::Entry::Item(false,b"",b""));
    }
    if !flatsnapshot::checked(body,&files,&mut entries,&mut vec![0;9999]) {
        std::process::exit(2);
    }
}
