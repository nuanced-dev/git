use std::io::{self,Read,Write};

fn main() {
    let mut input = io::stdin().lock();
    let mut output = io::stdout().lock();
    loop {
        let mut size = [0u8;4];
        if input.read(&mut size[..1]).unwrap()==0 { break; }
        input.read_exact(&mut size[1..]).unwrap();
        let n = u32::from_be_bytes(size) as usize;
        if !(123..=14229).contains(&n) { std::process::exit(2); }
        let mut data = vec![0;n];
        input.read_exact(&mut data).unwrap();
        let k = u16::from_be_bytes([data[0],data[1]]) as usize;
        if k>4095 || 123+k>n { std::process::exit(2); }
        let (prefix,r) = data[2..].split_at(k);
        let (ok,kind,body) = looseread::checked(&r[..40],&r[40..81],&r[81..121],&r[121..],
            &mut [0;41],&mut vec![0;10009],&mut vec![0;10011]);
        if !ok || kind!=1 { std::process::exit(2); }
        let mut entries = Vec::new();
        for _ in 0..357 { entries.push(trees::Entry::Item(false,b"",b"")); }
        let (ok,count) = trees::decode(body,&mut entries,&mut vec![0;9999]);
        if !ok { std::process::exit(2); }
        let mut rows = Vec::new();
        for trees::Entry::Item(dir,name,oid) in &entries[..count] {
            let mut row = vec![0;54+prefix.len()+name.len()];
            recursivetree::checked(*dir,prefix,name,oid,&mut row);
            rows.extend_from_slice(&row);
        }
        output.write_all(&(rows.len() as u32).to_be_bytes()).unwrap();
        output.write_all(&rows).unwrap();
        output.flush().unwrap();
    }
}
