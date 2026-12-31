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

fn pairs<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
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

fn field<'a>(r: &mut &'a [u8]) -> &'a [u8] {
    if r.len() < 2 { std::process::exit(2); }
    let end = 2 + u16::from_be_bytes([r[0],r[1]]) as usize;
    if end > r.len() { std::process::exit(2); }
    let value = &r[2..end];
    *r = &r[end..];
    value
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(9800001).read_to_end(&mut data).unwrap();
    if data.len() < 124 || data.len() > 9800000 { std::process::exit(2); }
    let mut b = &data[..];
    let commit = field(&mut b);
    if commit.len() < 121 || b.len() < 81 { std::process::exit(2); }
    let (tree,rest) = b.split_at(81);
    b = rest;
    let rows = snapshot(&mut b);
    let dirs = pairs(&mut b);
    if b.is_empty() || b[0] > 128 { std::process::exit(2); }
    let count = b[0];
    b = &b[1..];
    let mut parts = Vec::new();
    for _ in 0..count {
        if b.len() < 84 { std::process::exit(2); }
        let i = 84 + b[0] as usize;
        let j = i + u16::from_be_bytes([b[1],b[2]]) as usize;
        if j > b.len() { std::process::exit(2); }
        let record = (&b[84..i],&b[3..44],&b[44..84],&b[i..j]);
        b = &b[j..];
        parts.push((record,snapshot(&mut b)));
    }
    let files = pairs(&mut b);
    let mut sources = Vec::new();
    let mut frames = Vec::new();
    for _ in 0..files.len() {
        sources.push(rebuild::Entry::Item(field(&mut b),field(&mut b)));
        frames.push(manifestguard::Frame::Item(field(&mut b),field(&mut b),field(&mut b)));
    }
    let cs = parts.iter().map(|((p,n,d,r),xs)| dircheck::Child::Item(p,n,d,r,xs)).collect::<Vec<_>>();
    let mut slots = (0..128).map(|_| trees::Entry::Item(false,b"",b"")).collect::<Vec<_>>();
    if !commitsources::checked(&commit[..40],&commit[40..81],&commit[81..121],&commit[121..],
                          &tree[..41],&tree[41..],b,&rows,&dirs,&cs,&files,&sources,&frames,&mut slots,&mut [0;41],
                          &mut vec![0;10009],&mut vec![0;10011]) {
        std::process::exit(2);
    }
}
