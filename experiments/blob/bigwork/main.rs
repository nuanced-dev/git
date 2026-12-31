use std::io::{self,Read,Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(204100).read_to_end(&mut data).unwrap();
    if data.len()<7 || data[0]>1 { std::process::exit(2); }
    let n = 7+u16::from_be_bytes([data[1],data[2]]) as usize;
    let size = u32::from_be_bytes([data[3],data[4],data[5],data[6]]) as usize;
    if size>=100000 || n+size>data.len() { std::process::exit(2); }
    let p = &data[7..n];
    let mut out = vec![0u8;p.len()+3];
    let (ok,code) = bigwork::checked(&data[n..n+size],data[0]==1,&data[n+size..],p,&mut out);
    if !ok { std::process::exit(2); }
    if code!=0 { io::stdout().write_all(&out).unwrap(); }
}
