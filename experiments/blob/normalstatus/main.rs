use std::io::{self,Read,Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().take(33554433).read_to_end(&mut data).unwrap();
    if data.len()>33554432 || data.len()<3 || data[0]!=1 { std::process::exit(2); }
    let n = u16::from_be_bytes([data[1],data[2]]) as usize;
    if n==0 || n>4094 || data.len()<3+n { std::process::exit(2); }
    let prefix = &data[3..3+n];
    let mut rest = &data[3+n..];
    let mut names = Vec::new();
    while !rest.is_empty() {
        if rest.len()<2 { std::process::exit(2); }
        let k = u16::from_be_bytes([rest[0],rest[1]]) as usize;
        if k==0 || k>4094 || rest.len()<2+k { std::process::exit(2); }
        let path = &rest[2..2+k];
        let folder = path.ends_with(b"/");
        let mut row = vec![0u8;k+4];
        let selected = if folder {
            if k==1 { std::process::exit(2); }
            normalstatus::checked(prefix,&path[..k-1],true,&mut row)
        } else {
            allstatus::checked(prefix,path,true,&mut row)
        };
        if selected { names.extend_from_slice(&row); }
        rest = &rest[2+k..];
    }
    io::stdout().write_all(&names).unwrap();
}
