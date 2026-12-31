use std::io::{self, Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(800025).read_to_end(&mut input).unwrap();
    let mut tail = input.as_slice();
    let mut fields = [&[][..]; 8];
    for field in &mut fields {
        if tail.len() < 4 { std::process::exit(2); }
        let n = u32::from_be_bytes(tail[..4].try_into().unwrap()) as usize;
        if n > 99999 || tail.len()-4 < n { std::process::exit(2); }
        *field = &tail[4..4+n];
        tail = &tail[4+n..];
    }
    let [p, id, source, sibling, staged, committed, copied, working] = fields;
    if !tail.is_empty() || p.is_empty() || p.len()>4094 ||
        !linkedrecheckout::check(p,id,source,sibling,staged,committed,copied,working) {
        std::process::exit(2);
    }
}
