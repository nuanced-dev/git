use std::io::{self,Read,Write};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(8450).read_to_end(&mut input).unwrap();
    if input.len()<2 { std::process::exit(2); }
    let n = u16::from_be_bytes([input[0],input[1]]) as usize;
    if n>8192 || input.len()<2+n || input.len()>2+n+255 { std::process::exit(2); }
    let (prefix,reason) = input[2..].split_at(n);
    let size = if reason.is_empty() { 0 } else { reason.len()+1 };
    let mut file = vec![0u8;size];
    let mut out = vec![0u8;n+8+size];
    worktreelock::checked(prefix,reason,&mut file,&mut out);
    io::stdout().write_all(&file).unwrap();
    io::stdout().write_all(&out).unwrap();
}
