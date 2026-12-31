use std::io::{self,Read,Write};

fn reject() -> ! { std::process::exit(2) }

fn main() {
    let mut data = Vec::new();
    io::stdin().take(600001).read_to_end(&mut data).unwrap();
    if data.len()>600000 { reject(); }
    let mut tail = data.as_slice();
    let mut fields = Vec::new();
    while !tail.is_empty() {
        if tail.len()<2 || fields.len()>=132 { reject(); }
        let n = u16::from_be_bytes([tail[0],tail[1]]) as usize;
        if n==0 || n>4135 || n+2>tail.len() { reject(); }
        fields.push(&tail[2..2+n]);
        tail = &tail[2+n..];
    }
    let [prefix,line,path,request,rest @ ..] = fields.as_slice() else { reject() };
    let names: Vec<_> = rest.iter().map(|p| rebuild::Entry::Item(p,b"")).collect();
    let mut out = vec![0u8;path.len()+4];
    if !linkeddeletedstatus::checked(prefix,line,path,request,&names,&mut out) { reject(); }
    io::stdout().write_all(&out).unwrap();
}
