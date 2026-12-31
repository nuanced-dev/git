use std::io::{self,Read,Write};

fn reject() -> ! { std::process::exit(2) }

fn main() {
    let mut data = Vec::new();
    io::stdin().take(750001).read_to_end(&mut data).unwrap();
    if data.len()>750000 { reject(); }
    let mut tail = data.as_slice();
    let mut fields = Vec::new();
    while !tail.is_empty() {
        if tail.len()<4 || fields.len()>=135 { reject(); }
        let n = u32::from_be_bytes(tail[..4].try_into().unwrap()) as usize;
        if n>99999 || n+4>tail.len() { reject(); }
        fields.push(&tail[4..4+n]);
        tail = &tail[4+n..];
    }
    let [prefix,path,id,row,a,flag,b,rest @ ..] = fields.as_slice() else { reject() };
    if prefix.is_empty() || !matches!(*flag,[0]|[1]) || rest.iter().any(|p| p.is_empty() || p.len()>4094) { reject(); }
    let names: Vec<_> = rest.iter().map(|p| rebuild::Entry::Item(p,b"")).collect();
    let mut out = vec![0u8;path.len()+4];
    if !linkedaddedstatus::checked(prefix,path,id,row,&names,a,flag[0]==1,b,&mut out) { reject(); }
    io::stdout().write_all(&out).unwrap();
}
