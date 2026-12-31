use std::io::{self, Read, Write};

fn reject() -> ! { std::process::exit(2) }

fn render(f: &[&[u8]]) -> Vec<u8> {
    let [path,_,id,_,head,stage,flag,work] = f else { reject() };
    if !matches!(*flag,[0] | [1]) { reject(); }
    let mut out = vec![0u8;path.len()+4];
    let (ok,emit,_,_) = linkedpairstatus::checked(head,id,stage,flag[0]==1,work,path,&mut out);
    if !ok { reject(); }
    if !emit { out.clear(); }
    out
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(426000).read_to_end(&mut data).unwrap();
    let mut tail = data.as_slice();
    let mut fields = [&[][..];17];
    for f in &mut fields {
        if tail.len()<4 { reject(); }
        let n = u32::from_be_bytes(tail[..4].try_into().unwrap()) as usize;
        if n>99999 || n+4>tail.len() { reject(); }
        *f = &tail[4..4+n];
        tail = &tail[4+n..];
    }
    let (a,b) = fields[1..].split_at(8);
    if !tail.is_empty() || !linkedpairstatus::ordered(fields[0],a[0],a[1],a[2],a[3],b[0],b[1],b[2],b[3]) {
        reject();
    }
    let mut out = render(a);
    out.extend(render(b));
    io::stdout().write_all(&out).unwrap();
}
