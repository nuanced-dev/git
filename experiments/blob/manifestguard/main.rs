use std::io::{self,Read};
use rebuild::Entry;
use manifestguard::Frame;

fn field<'a>(r: &mut &'a [u8]) -> Option<&'a [u8]> {
    let n = u16::from_be_bytes(r.get(..2)?.try_into().ok()?) as usize;
    let value = r.get(2..2+n)?;
    *r = &r[2+n..];
    Some(value)
}

fn count(r: &mut &[u8]) -> Option<u8> {
    let (&n,tail) = r.split_first()?;
    *r = tail;
    Some(n)
}

fn verify(mut r: &[u8]) -> Option<bool> {
    let mut ids = Vec::new();
    let mut files = Vec::new();
    let mut frames = Vec::new();
    for _ in 0..count(&mut r)? {
        ids.push(Entry::Item(field(&mut r)?,field(&mut r)?));
    }
    for _ in 0..count(&mut r)? {
        files.push(Entry::Item(field(&mut r)?,field(&mut r)?));
    }
    for _ in 0..count(&mut r)? {
        frames.push(Frame::Item(field(&mut r)?,field(&mut r)?,field(&mut r)?));
    }
    Some(r.is_empty() && manifestguard::check(&ids,&files,&frames))
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(4_000_001).read_to_end(&mut data).unwrap();
    if data.len() > 4_000_000 || verify(&data) != Some(true) { std::process::exit(2); }
}
