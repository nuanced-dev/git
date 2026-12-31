use std::io::{self, Read, Write};

fn reject() -> ! { std::process::exit(2) }

fn render(f: &[&[u8]]) -> Vec<u8> {
    let [path,_,id,_,head,stage,flag,work] = f else { reject() };
    if !matches!(*flag,[0] | [1]) { reject(); }
    let mut out = vec![0u8;path.len()+4];
    let (ok,emit,_,_) = linkedmultistatus::checked(head,id,stage,flag[0]==1,work,path,&mut out);
    if !ok { reject(); }
    if !emit { out.clear(); }
    out
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(28000001).read_to_end(&mut data).unwrap();
    let mut tail = data.as_slice();
    if data.len()>28000000 || data.len()<2 { reject(); }
    let count = u16::from_be_bytes([tail[0],tail[1]]) as usize;
    if !(1..=128).contains(&count) { reject(); }
    tail = &tail[2..];
    let mut fields = vec![&[][..];2+9*count];
    for f in &mut fields {
        if tail.len()<4 { reject(); }
        let n = u32::from_be_bytes(tail[..4].try_into().unwrap()) as usize;
        if n>99999 || n+4>tail.len() { reject(); }
        *f = &tail[4..4+n];
        tail = &tail[4+n..];
    }
    if fields[0].is_empty() || fields[0].len()>4094 { reject(); }
    let mut names = Vec::new();
    for field in &fields[2..2+count] {
        if field.len()<2 || field.len()>4095 { reject(); }
        let (p,end) = field.split_at(field.len()-1);
        names.push(rebuild::Entry::Item(p,end));
    }
    let mut requests = Vec::new();
    let mut rows = Vec::new();
    for f in fields[2+count..].chunks_exact(8) {
        requests.push(rebuild::Entry::Item(f[0],f[1]));
        rows.push(rebuild::Entry::Item(f[2],f[3]));
    }
    if !tail.is_empty() || !linkeddirstatus::directory(fields[0],fields[1],&names,&requests,&rows) {
        reject();
    }
    let mut out = Vec::new();
    for f in fields[2+count..].chunks_exact(8) { out.extend(render(f)); }
    io::stdout().write_all(&out).unwrap();
}
