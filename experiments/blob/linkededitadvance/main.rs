use std::io::{self,Read,Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(21163).read_to_end(&mut b).unwrap();
    if b.len()<250 || b[0]>80 || b.len()<250+b[0] as usize { std::process::exit(2); }
    let (initial,b) = b[1..].split_at(b[0] as usize);
    let (root,b) = b.split_at(40);
    let (resolved,b) = b.split_at(41);
    if b.len() < 168 || b.len()>21000 { std::process::exit(2); }
    let h = 168+b[0] as usize;
    let n = h+b[1] as usize;
    let end = n+u16::from_be_bytes([b[3],b[4]]) as usize;
    let mut scratch = vec![0u8;9999];
    let mut line = vec![0u8;41];
    if b.len()<end || !linkededitadvance::checked(initial,root,resolved,&b[168..h],&b[h..n],&b[5..45],&b[45..86],
        &b[86..127],&b[127..168],b[2],&b[n..end],&b[end..],&mut scratch,&mut line) {
        std::process::exit(2);
    }
    io::stdout().write_all(&line).unwrap();
}
