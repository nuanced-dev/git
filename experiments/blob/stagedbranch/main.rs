use std::io::{self,Read,Write};

fn main() {
    let mut b = Vec::new();
    io::stdin().take(11000).read_to_end(&mut b).unwrap();
    if b.len() < 89 || b[0] > 1 || b[1] > 1 { std::process::exit(2); }
    let p = 88+40*(b[0] as usize);
    let h = p+b[3] as usize;
    let n = h+b[4] as usize;
    let c = n+b[5] as usize;
    let mut scratch = vec![0u8;9999];
    let mut line = vec![0u8;41];
    if b.len() < c || !stagedbranch::checked(&b[p..h],&b[h..n],&b[88..p],b[1]==1,&b[n..c],
                                        &b[6..47],&b[47..88],b[2],&b[c..],&mut scratch,&mut line) {
        std::process::exit(2);
    }
    io::stdout().write_all(&line).unwrap();
}
