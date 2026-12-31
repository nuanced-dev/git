use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    let mut data = &packet[..];
    let mut entries = Vec::new();
    while !data.is_empty() {
        if data.len() < 22 { std::process::exit(2); }
        let n = u16::from_be_bytes([data[20],data[21]]) as usize;
        if data.len() < 22+n { std::process::exit(2); }
        entries.push(indexsequence::Entry::Item(&data[..20], &data[22..22+n]));
        data = &data[22+n..];
    }
    let mut buf = vec![0u8;4160];
    let mut records = vec![0u8;532480];
    if !indexpaths::checked(&entries,&mut buf,&mut records).0 { std::process::exit(2); }
    let mut xs = &entries[..];
    let mut stdout = io::stdout();
    while let Some((indexsequence::Entry::Item(_,p),tail)) = xs.split_first() {
        let (name,dir,extra,rest) = treegroup::group(p,tail);
        stdout.write_all(&[dir as u8,(extra+1) as u8,name.len() as u8]).unwrap();
        stdout.write_all(name).unwrap();
        xs = rest;
    }
}
