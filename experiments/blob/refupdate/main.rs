use std::io::{self,Read,Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().read_to_end(&mut b).unwrap();
    if b.len() < 43 || b[0] > 1 || b[1] > 1 { std::process::exit(2); }
    let k = 43+40*(b[1] as usize);
    let end = k+(b[2] as usize);
    let mut line = vec![0u8;41];
    if b.len() < end || !refupdate::checked(&b[k..end],&b[43..k],b[0]==1,&b[end..],
                                            &b[3..43],&mut line) { std::process::exit(2); }
    io::stdout().write_all(&line).unwrap();
}
