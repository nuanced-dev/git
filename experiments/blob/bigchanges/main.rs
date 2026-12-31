use std::io::{self,Read,Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(204182).read_to_end(&mut data).unwrap();
    if data.len()<9 || data[0]>1 || data[7]>1 || data[8]>1 { std::process::exit(2); }
    let h = 9+40*data[7] as usize;
    let i = h+40*data[8] as usize;
    let n = i+u16::from_be_bytes([data[1],data[2]]) as usize;
    let size = u32::from_be_bytes([data[3],data[4],data[5],data[6]]) as usize;
    if size>=100000 || n+size>data.len() { std::process::exit(2); }
    let p = &data[i..n];
    let mut out = vec![0u8;p.len()+4];
    let (ok,emit,_,_) = bigchanges::checked(&data[9..h],&data[h..i],&data[n..n+size],data[0]==1,&data[n+size..],p,&mut out);
    if !ok { std::process::exit(2); }
    if emit { io::stdout().write_all(&out).unwrap(); }
}
