use std::io::{self, Read, Write};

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

fn stage<'a>(data: &mut &'a [u8]) -> Vec<indexsequence::Entry<'a>> {
    let mut items = Vec::new();
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    for _ in 0..count {
        let b = *data;
        if b.len() < 22 { std::process::exit(2); }
        let end = 22 + u16::from_be_bytes([b[20],b[21]]) as usize;
        if end > b.len() { std::process::exit(2); }
        items.push(indexsequence::Entry::Item(&b[..20],&b[22..end]));
        *data = &b[end..];
    }
    items
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(6500001).read_to_end(&mut data).unwrap();
    if data.len() < 124 || data.len() > 6500000 { std::process::exit(2); }
    let (checksum,data) = data.split_at(20);
    if data.len() < 124 { std::process::exit(2); }
    let mut b = &data[121..];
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
    let xs = stage(&mut b);
    let cs = parts.iter().map(|((p,n,d,r),xs)| dircheck::Child::Item(p,n,d,r,xs)).collect::<Vec<_>>();
    let mut slots = (0..128).map(|_| trees::Entry::Item(false,b"",b"")).collect::<Vec<_>>();
    let mut dst = vec![0;532512];
    let (ok,n) = treeindexwrite::checked(&data[..40],&data[40..81],&data[81..121],b,&rows,&dirs,&cs,&files,&xs,&mut vec![0;4160],&mut vec![0;532480],&mut slots,&mut [0;41],
                          &mut vec![0;10009],&mut vec![0;10011],checksum,&mut dst);
    if !ok {
        std::process::exit(2);
    }
    io::stdout().write_all(&dst[..n]).unwrap();
}
