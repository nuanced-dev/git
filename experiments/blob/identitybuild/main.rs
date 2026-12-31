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

type Part<'a> = ((&'a [u8], &'a [u8], &'a [u8], &'a [u8]), Vec<trees::Entry<'a>>);
struct Tree<'a> {
    commit: &'a [u8],
    sources: Vec<rebuild::Entry<'a>>,
    frames: Vec<manifestguard::Frame<'a>>,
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
    if n < 84 || n > 9800000 || n > src.len()-4 { std::process::exit(2); }
    let data = &src[4..4+n];
    *packet = &src[4+n..];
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
    Tree {commit,header:tree,frame:b,rows,dirs,parts,files,sources,frames}
}

fn export<'a>(r: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    if r.is_empty() || r[0] > 128 { std::process::exit(2); }
    let n = r[0];
    *r = &r[1..];
    (0..n).map(|_| rebuild::Entry::Item(field(r),field(r))).collect()
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(26000001).read_to_end(&mut data).unwrap();
    if data.len() > 26000000 { std::process::exit(2); }
    let mut report = &data[..];
    let a = tree(&mut report);
    let b = tree(&mut report);
    let left = export(&mut report);
    let right = export(&mut report);
    let baseline = export(&mut report);
    let (head,line,branch) = (field(&mut report),field(&mut report),field(&mut report));
    let pin = field(&mut report);
    let msg = field(&mut report);
    let (author,committer) = (field(&mut report),field(&mut report));
    let mut slots = (0..128).map(|_| trees::Entry::Item(false,b"",b"")).collect::<Vec<_>>();
    if !identitybuild::checked(
        &a.commit[..40],&a.commit[40..81],&a.commit[81..121],&a.commit[121..],
        &a.header[..41],&a.header[41..],a.frame,&a.rows,&a.dirs,&a.children(),&a.files,&a.sources,&a.frames,
        &b.commit[..40],&b.commit[40..81],&b.commit[81..121],&b.commit[121..],
        &b.header[..41],&b.header[41..],b.frame,&b.rows,&b.dirs,&b.children(),&b.files,&b.sources,&b.frames,
        &left,&right,&baseline,head,line,branch,pin,msg,author,committer,report,&mut slots,&mut [0;41],&mut vec![0;10009],&mut vec![0;10011]) {
        std::process::exit(2);
    }
}
