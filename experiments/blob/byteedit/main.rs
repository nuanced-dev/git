use std::io::{self,Read};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(20005).read_to_end(&mut data).unwrap();
    if data.len() < 6 || data.len() > 20004 { std::process::exit(2); }
    let offset = u16::from_be_bytes([data[0],data[1]]) as usize;
    let n = u16::from_be_bytes([data[4],data[5]]) as usize;
    if n > data.len()-6 { std::process::exit(2); }
    let (old,new) = data[6..].split_at(n);
    if !byteedit::check(old,new,offset,data[2],data[3]) { std::process::exit(2); }
}
