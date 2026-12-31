use std::io::{self, Read};

fn snapshot<'a>(data: &mut &'a [u8]) -> Vec<trees::Entry<'a>> {
    let mut items = Vec::new();
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    for _ in 0..count {
        let b = *data;
        if b.len() < 43 || b[0] > 1 { std::process::exit(2); }
        let end = 43 + u16::from_be_bytes([b[41],b[42]]) as usize;
        if end > b.len() { std::process::exit(2); }
        items.push(trees::Entry::Item(b[0] == 1,&b[43..end],&b[1..41]));
        *data = &b[end..];
    }
    items
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(48278).read_to_end(&mut data).unwrap();
    if data.len() < 122 || data.len() > 48277 { std::process::exit(2); }
    let mut frame = &data[121..];
    let children = snapshot(&mut frame);
    let mut entries = Vec::new();
    while entries.len() < 128 {
        entries.push(trees::Entry::Item(false,b"",b""));
    }
    if !subtreecheck::checked(&data[..40],&data[40..81],&data[81..121],frame,
                              &children,&mut entries,&mut [0;41],
                              &mut vec![0;10009],&mut vec![0;10011]) {
        std::process::exit(2);
    }
}
