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


type Part<'a> = ((&'a [u8], &'a [u8], &'a [u8], &'a [u8]), Vec<trees::Entry<'a>>);
struct Tree<'a> {
    header: &'a [u8],
    frame: &'a [u8],
    rows: Vec<trees::Entry<'a>>,
    dirs: Vec<rebuild::Entry<'a>>,
    parts: Vec<Part<'a>>,
    files: Vec<rebuild::Entry<'a>>,
}

impl Tree<'_> {
    fn children(&self) -> Vec<dircheck::Child<'_>> {
        self.parts.iter().map(|((p,n,d,r),xs)| dircheck::Child::Item(p,n,d,r,xs)).collect()
    }
}

fn tree<'a>(packet: &mut &'a [u8]) -> Tree<'a> {
    let src = *packet;
    if src.len() < 4 { std::process::exit(2); }
    let n = u32::from_be_bytes([src[0],src[1],src[2],src[3]]) as usize;
    if n < 84 || n > 6500000 || n > src.len()-4 { std::process::exit(2); }
    let data = &src[4..4+n];
    *packet = &src[4+n..];
    let mut b = &data[81..];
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
    Tree { header: &data[..81], frame: b, rows, dirs, parts, files }
}

fn commit<'a>(packet: &mut &'a [u8]) -> &'a [u8] {
    let src = *packet;
    if src.len() < 2 { std::process::exit(2); }
    let end = 2 + u16::from_be_bytes([src[0],src[1]]) as usize;
    if end < 123 || end > src.len() { std::process::exit(2); }
    *packet = &src[end..];
    &src[2..end]
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(14000001).read_to_end(&mut data).unwrap();
    if data.len() > 14000000 { std::process::exit(2); }
    if data.is_empty() || data[0] >= 32 { std::process::exit(2); }
    let mut rest = &data[1..];
    let mut xs = Vec::new();
    let mut fs = Vec::new();
    for _ in 0..=data[0] {
        if rest.len() < 42 { std::process::exit(2); }
        let end = 42+u16::from_be_bytes([rest[40],rest[41]]) as usize;
        if end > rest.len() { std::process::exit(2); }
        xs.push(rebuild::Entry::Item(&rest[..40],&rest[42..end]));
        let frame = &rest[end..];
        if frame.len() < 83 { std::process::exit(2); }
        let pos = 83 + u16::from_be_bytes([frame[81],frame[82]]) as usize;
        if pos > frame.len() { std::process::exit(2); }
        fs.push(chaincheck::Frame::Item(&frame[..41],&frame[41..81],&frame[83..pos]));
        rest = &frame[pos..];
    }
    let mut packet = rest;
    let ac = commit(&mut packet);
    let bc = commit(&mut packet);
    let a = tree(&mut packet);
    let b = tree(&mut packet);
    let mut rows = Vec::new();
    while !packet.is_empty() {
        if packet.len() < 5 || rows.len() >= 256 { std::process::exit(2); }
        let i = 5 + packet[0] as usize;
        let j = i + packet[1] as usize;
        let end = j + u16::from_be_bytes([packet[3],packet[4]]) as usize;
        if packet.len() < end { std::process::exit(2); }
        rows.push(treediff::Entry::Item(&packet[5..i],&packet[i..j],packet[2],&packet[j..end]));
        packet = &packet[end..];
    }
    let mut scratch = vec![0u8;4097];
    let mut out = vec![0u8;1048832];
    let slots = || (0..128).map(|_| trees::Entry::Item(false,b"",b"")).collect::<Vec<_>>();
    let (ok,n) = chaindiff::checked(data[0],&xs,&fs,
        &ac[..40],&ac[40..81],&ac[81..121],&ac[121..],&a.header[..41],&a.header[41..],a.frame,&a.rows,&a.dirs,&a.children(),&a.files,
        &bc[..40],&bc[40..81],&bc[81..121],&bc[121..],&b.header[..41],&b.header[41..],b.frame,&b.rows,&b.dirs,&b.children(),&b.files,
        &rows,&mut slots(),&mut [0;41],&mut vec![0;10009],&mut vec![0;10011],&mut scratch,&mut out);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&out[..n]).unwrap();
}
