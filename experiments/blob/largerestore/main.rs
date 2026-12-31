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
    io::stdin().take(1200001).read_to_end(&mut bytes).unwrap();
    if bytes.len() < 3 { std::process::exit(2); }
    let n = bytes[0];
    let end = 3 + u16::from_be_bytes([bytes[1],bytes[2]]) as usize;
    if end > bytes.len() { std::process::exit(2); }
    let mut data = &bytes[end..];
    let xs = list(&mut data,128);
    let request = list(&mut data,1);
    let [Entry::Item(id,p)] = request.as_slice() else { std::process::exit(2); };
    let ys = list(&mut data,128);
    if bytes.len() > 1200000 || data.len() < 81 || !largerestore::checked(&bytes[3..end],n,p,id,&xs,&ys,&data[..41],&data[41..81],&data[81..]) {
        std::process::exit(2);
    }
}
