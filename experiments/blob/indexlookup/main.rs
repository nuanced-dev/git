use std::io::{self, Read, Write};

fn main() {
    let mut packet = Vec::new();
    io::stdin().read_to_end(&mut packet).unwrap();
    let mut data = &packet[..];
    if data.len()<2 { std::process::exit(2); }
    let n = u16::from_be_bytes([data[0],data[1]]) as usize;
    if n>4094 || data.len()<2+n { std::process::exit(2); }
    let key = &data[2..2+n];
    if !showfile::valid(16,key) { std::process::exit(2); }
    data = &data[2+n..];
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
    let (found,id) = indexlookup::find(&entries,key);
    if !found { std::process::exit(1); }
    let mut hex = [0u8;40];
    if !oidcodec::checked(true,id,&mut hex) { std::process::exit(2); }
    io::stdout().write_all(&hex).unwrap();
}
