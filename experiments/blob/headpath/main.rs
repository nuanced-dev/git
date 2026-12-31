use std::io::{self, Read, Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(10319).read_to_end(&mut b).unwrap();
    if b.len() < 164 || b[0] > 80 || b[1] > 63 { std::process::exit(2); }
    let h = 2 + b[0] as usize;
    let n = h + b[1] as usize;
    if b.len() < n+162 || b.len() > n+10173 { std::process::exit(2); }
    let (line,input) = b[n..].split_at(41);
    let (ok,tree) = headpath::checked(&b[2..h],line,&b[h..n],&input[..40],&input[40..81],
                                     &input[81..121],&input[121..],&mut [0;41],
                                     &mut vec![0;10009],&mut vec![0;10011]);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(tree).unwrap();
}
