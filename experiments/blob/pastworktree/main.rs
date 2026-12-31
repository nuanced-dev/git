use std::io::{self,Read};

fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<2 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[0],input[1]]) as usize;
    if len>4096 || input.len()<2+len { std::process::exit(2); }
    let (value,tail) = input[2..].split_at(len);
    *input = tail;
    value
}

use rebuild::Entry;

fn main() {
    let mut bytes = Vec::new();
    io::stdin().take(666109).read_to_end(&mut bytes).unwrap();
    let mut data = bytes.as_slice();
    let sibling = field(&mut data);
    let head = field(&mut data);
    let source = field(&mut data);
    let dest = field(&mut data);
    let proposed = field(&mut data);
    if data.len() < 82 || data.len() > 645618 { std::process::exit(2); }
    let (tip,mut rest) = data[42..].split_at(40);
    let mut xs = Vec::new();
    let mut fs = Vec::new();
    while !rest.is_empty() {
        if rest.len() < 42 || xs.len() == 32 { std::process::exit(2); }
        let end = 42+u16::from_be_bytes([rest[40],rest[41]]) as usize;
        if end > rest.len() { std::process::exit(2); }
        xs.push(Entry::Item(&rest[..40],&rest[42..end]));
        let frame = &rest[end..];
        if frame.len() < 83 { std::process::exit(2); }
        let pos = 83 + u16::from_be_bytes([frame[81],frame[82]]) as usize;
        if pos > frame.len() { std::process::exit(2); }
        fs.push(chaincheck::Frame::Item(&frame[..41],&frame[41..81],&frame[83..pos]));
        rest = &frame[pos..];
    }
    let mut out = vec![0;41];
    if !pastworktree::checked(sibling,head,source,dest,proposed,&data[1..42],tip,data[0],&xs,&fs,&mut out) { std::process::exit(2); }
}
