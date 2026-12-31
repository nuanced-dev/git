use indexsequence::Entry;
use std::io::{self, Read};

fn list<'a>(input: &mut &'a [u8], limit: usize) -> Vec<Entry<'a>> {
    if input.len() < 2 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[0],input[1]]) as usize;
    *input = &input[2..];
    if n > limit { std::process::exit(2); }
    let mut xs = Vec::new();
    for _ in 0..n {
        if input.len() < 3 { std::process::exit(2); }
        let k = input[0] as usize;
        let m = u16::from_be_bytes([input[1],input[2]]) as usize;
        if input.len() < 3+k+m { std::process::exit(2); }
        xs.push(Entry::Item(&input[3..3+k], &input[3+k..3+k+m]));
        *input = &input[3+k+m..];
    }
    xs
}

fn main() {
    let mut bytes = Vec::new();
    io::stdin().take(1100001).read_to_end(&mut bytes).unwrap();
    if bytes.len() > 1100000 { std::process::exit(2); }
    let mut data = &bytes[..];
    let rows = list(&mut data,128);
    let mut entries = Vec::new();
    while !data.is_empty() {
        if data.len() < 22 || entries.len() >= 128 { std::process::exit(2); }
        let end = 22 + u16::from_be_bytes([data[20],data[21]]) as usize;
        if data.len() < end { std::process::exit(2); }
        entries.push(Entry::Item(&data[..20],&data[22..end]));
        data = &data[end..];
    }
    if !readtree::checked(&entries,&rows,&mut vec![0;4160],&mut vec![0;532480]) {
        std::process::exit(2);
    }
}
