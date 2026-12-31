use std::io::{self,Read,Write};
use rebuild::Entry;

fn main() {
    let mut data = Vec::new();
    io::stdin().take(645702).read_to_end(&mut data).unwrap();
    if data.len() < 165 || data.len() > 645701 { std::process::exit(2); }
    let (request,data) = data.split_at(42);
    let (chosen,data) = data.split_at(41);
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
    let Some(chaincheck::Frame::Item(name,digest,raw)) = fs.last() else { std::process::exit(2); };
    if !linkedpast::check(request[0],&data[1..42],tip,data[0],&xs,&fs,chosen,name,digest,raw,&request[1..]) { std::process::exit(2); }
    io::stdout().write_all(&request[1..]).unwrap();
}
