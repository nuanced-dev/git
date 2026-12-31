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

fn field<'a>(r: &mut &'a [u8]) -> &'a [u8] {
    if r.len() < 2 { std::process::exit(2); }
    let end = 2 + u16::from_be_bytes([r[0],r[1]]) as usize;
    if end > r.len() { std::process::exit(2); }
    let value = &r[2..end];
    *r = &r[end..];
    value
}

fn executable(data: &[u8]) -> (&[u8], &[u8]) {
    if data.len() < 4 { std::process::exit(2); }
    let size = u32::from_be_bytes([data[0],data[1],data[2],data[3]]) as usize;
    if size == 0 || size > 1048576 || data.len() < 4+size { std::process::exit(2); }
    data[4..].split_at(size)
}


fn unpack<'a>(data: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    if data.is_empty() { std::process::exit(2); }
    let count = data[0];
    *data = &data[1..];
    let mut entries = Vec::new();
    for _ in 0..count {
        let b = *data;
        if b.len() < 6 { std::process::exit(2); }
        let k = 6 + u16::from_be_bytes([b[0],b[1]]) as usize;
        let end = k + u32::from_be_bytes([b[2],b[3],b[4],b[5]]) as usize;
        if b.len() < end { std::process::exit(2); }
        entries.push(rebuild::Entry::Item(&b[6..k],&b[k..end]));
        *data = &b[end..];
    }
    entries
}

fn approved<'a>(rest: &mut &'a [u8]) -> Vec<rebuild::Entry<'a>> {
    if rest.is_empty() || rest[0]>128 { std::process::exit(2); }
    let count = rest[0];
    *rest = &rest[1..];
    (0..count).map(|_| rebuild::Entry::Item(field(rest),field(rest))).collect()
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(60002401).read_to_end(&mut data).unwrap();
    if data.len()>60002400 { std::process::exit(2); }
    if data.len()<240 { std::process::exit(2); }
    let (pins,mut rest) = data.split_at(240);
    let checkoutall = approved(&mut rest);
    let branchinstall = approved(&mut rest);
    let treeindexwrite = approved(&mut rest);
    let checkoutfile = approved(&mut rest);
    let indexsnapshot = approved(&mut rest);
    let looseread = approved(&mut rest);
    let tools = unpack(&mut rest);
    let saved = unpack(&mut rest);
    let role = field(&mut rest);
    let (binary,data) = executable(rest);
    let (verdict,data) = executable(data);
    if data.len() < 124 || data.len() > 31000000 { std::process::exit(2); }
    let size = u32::from_be_bytes([data[0],data[1],data[2],data[3]]) as usize;
    if size > 1048576 || data.len() < 4+size { std::process::exit(2); }
    let (second,mut rest) = data[4..].split_at(size);
    if rest.is_empty() || rest[0] > 128 { std::process::exit(2); }
    let count = rest[0];
    rest = &rest[1..];
    let mut observed = Vec::new();
    for _ in 0..count {
        observed.push(rebuild::Entry::Item(field(&mut rest),field(&mut rest)));
    }
    if rest.is_empty() || rest[0] > 128 { std::process::exit(2); }
    let count = rest[0];
    rest = &rest[1..];
    let mut final_copy = Vec::new();
    for _ in 0..count {
        final_copy.push(rebuild::Entry::Item(field(&mut rest),field(&mut rest)));
    }
    if rest.is_empty() || rest[0] > 128 { std::process::exit(2); }
    let count = rest[0];
    rest = &rest[1..];
    let mut replay = Vec::new();
    for _ in 0..count {
        replay.push(rebuild::Entry::Item(field(&mut rest),field(&mut rest)));
    }
    if rest.is_empty() || rest[0] > 128 { std::process::exit(2); }
    let count = rest[0];
    rest = &rest[1..];
    let mut reference = Vec::new();
    for _ in 0..count {
        reference.push(rebuild::Entry::Item(field(&mut rest),field(&mut rest)));
    }
    if rest.is_empty() || rest[0] > 128 { std::process::exit(2); }
    let count = rest[0];
    rest = &rest[1..];
    let mut copied = Vec::new();
    for _ in 0..count {
        copied.push(rebuild::Entry::Item(field(&mut rest),field(&mut rest)));
    }
    if rest.is_empty() || rest[0] > 128 { std::process::exit(2); }
    let count = rest[0];
    rest = &rest[1..];
    let mut again = Vec::new();
    for _ in 0..count {
        again.push(rebuild::Entry::Item(field(&mut rest),field(&mut rest)));
    }
    let later_head = field(&mut rest);
    let later_line = field(&mut rest);
    if rest.len() < 41 { std::process::exit(2); }
    let (pin,mut data) = rest.split_at(40);
    if data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    data = &data[1..];
    let mut baseline = Vec::new();
    for _ in 0..count {
        baseline.push(rebuild::Entry::Item(field(&mut data),field(&mut data)));
    }
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    data = &data[1..];
    let mut output = Vec::new();
    for _ in 0..count {
        output.push(rebuild::Entry::Item(field(&mut data),field(&mut data)));
    }
    if data.is_empty() || data[0] > 128 { std::process::exit(2); }
    let count = data[0];
    data = &data[1..];
    let mut inputs = Vec::new();
    for _ in 0..count {
        inputs.push(rebuild::Entry::Item(field(&mut data),field(&mut data)));
    }
    if data.len() < 24 { std::process::exit(2); }
    let n = u32::from_be_bytes([data[0],data[1],data[2],data[3]]) as usize;
    if n > 1048576 || data.len() < 24+n { std::process::exit(2); }
    let checksum = &data[4..24];
    let (installed,data) = data[24..].split_at(n);
    let mut b = &data[..];
    let head = field(&mut b);
    let line = field(&mut b);
    let branch = field(&mut b);
    if b.len() < 42 || b[41] > 32 { std::process::exit(2); }
    let (depth,tip,count) = (b[0],&b[1..41],b[41]);
    b = &b[42..];
    let mut chain = Vec::new();
    let mut fs = Vec::new();
    for _ in 0..count {
        chain.push(rebuild::Entry::Item(field(&mut b),field(&mut b)));
        fs.push(chaincheck::Frame::Item(field(&mut b),field(&mut b),field(&mut b)));
    }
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
    let xs = stage(&mut b);
    let mut sources = Vec::new();
    let mut frames = Vec::new();
    for _ in 0..files.len() {
        sources.push(rebuild::Entry::Item(field(&mut b),field(&mut b)));
        frames.push(manifestguard::Frame::Item(field(&mut b),field(&mut b),field(&mut b)));
    }
    let cs = parts.iter().map(|((p,n,d,r),xs)| dircheck::Child::Item(p,n,d,r,xs)).collect::<Vec<_>>();
    let mut slots = (0..128).map(|_| trees::Entry::Item(false,b"",b"")).collect::<Vec<_>>();
    let mut dst = vec![0;532512];
    let ok = fixedroles::checked(&pins[0..40],&pins[40..80],&pins[80..120],&pins[120..160],&pins[160..200],&pins[200..240],&checkoutall,&branchinstall,&treeindexwrite,&checkoutfile,&indexsnapshot,&looseread,&tools,&saved,role,binary,verdict,&observed,&final_copy,&replay,&reference,&copied,&again,second,later_head,later_line,pin,tip,depth,&chain,&fs,head,line,branch,&commit[..40],&commit[40..81],&commit[81..121],&commit[121..],&tree[..41],&tree[41..],b,&rows,&dirs,&cs,&files,&xs,&mut vec![0;4160],&mut vec![0;532480],&mut slots,&mut [0;41],
                          &mut vec![0;10009],&mut vec![0;10011],checksum,installed,&sources,&frames,&output,&baseline,&inputs,&mut dst);
    if !ok {
        std::process::exit(2);
    }

}
