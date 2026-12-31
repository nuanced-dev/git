use std::io::{self,Read,Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(10256).read_to_end(&mut data).unwrap();
    if data.is_empty() || data[0]==0 || data.len()<=data[0] as usize || data.len()>10255 {
        std::process::exit(2);
    }
    let (key,body) = data[1..].split_at(data[0] as usize);
    let mut entries = Vec::new();
    while entries.len()<357 { entries.push(trees::Entry::Item(false,b"",b"")); }
    let mut oid = [0u8;40];
    let (ok,dir) = treepath::checked(body,key,&mut entries,&mut vec![0;9999],&mut oid);
    if !ok { std::process::exit(2); }
    let mut stdout = io::stdout().lock();
    stdout.write_all(&[dir as u8]).unwrap();
    stdout.write_all(&oid).unwrap();
}
