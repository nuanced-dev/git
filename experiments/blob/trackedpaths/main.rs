use std::io::{self, Read, Write};
use indexsequence::Entry;

fn paths(data: &[u8]) -> Vec<Entry<'_>> {
    if data.is_empty() { return Vec::new(); }
    if !data.ends_with(&[0]) { std::process::exit(2); }
    data[..data.len()-1].split(|b| *b == 0).map(|p| Entry::Item(&[],p)).collect()
}

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    if data.len() < 4 { std::process::exit(2); }
    let n = u32::from_be_bytes([data[0],data[1],data[2],data[3]]) as usize;
    if n > data.len()-4 { std::process::exit(2); }
    let xs = paths(&data[4..4+n]);
    let ys = paths(&data[4+n..]);
    let mut out: Vec<_> = (0..256).map(|_| Entry::Item(&[],&[])).collect();
    let (ok,count) = trackedpaths::checked(&xs,&ys,&mut out);
    if !ok { std::process::exit(2); }
    let mut stdout = io::stdout();
    for Entry::Item(_,p) in &out[..count] {
        stdout.write_all(p).unwrap();
        stdout.write_all(&[0]).unwrap();
    }
}
