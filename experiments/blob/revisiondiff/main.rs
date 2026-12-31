use std::io::{self,Read,Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(4177).read_to_end(&mut data).unwrap();
    if data.len() < 2 || data.len() > 4176 { std::process::exit(2); }
    let i = 2 + data[0] as usize;
    let j = i + data[1] as usize;
    if j > data.len() { std::process::exit(2); }
    let mut out = vec![0;data.len()-j+3];
    let (ok,code) = revisiondiff::checked(&data[2..i],&data[i..j],&data[j..],&mut out);
    if !ok { std::process::exit(2); }
    if code != 0 { io::stdout().write_all(&out).unwrap(); }
}
