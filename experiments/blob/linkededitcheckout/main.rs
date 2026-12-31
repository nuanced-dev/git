use std::io::{self, Read};

fn main() {
    let mut input = Vec::new();
    io::stdin().take(1900058).read_to_end(&mut input).unwrap();
    let mut tail = input.as_slice();
    let mut fields = [&[][..]; 19];
    for field in &mut fields {
        if tail.len() < 4 { std::process::exit(2); }
        let n = u32::from_be_bytes(tail[..4].try_into().unwrap()) as usize;
        if n > 99999 || tail.len()-4 < n { std::process::exit(2); }
        *field = &tail[4..4+n];
        tail = &tail[4+n..];
    }
    let [child,branch,head,p,i,a,b,s,c,d,w,q,j,e,f,t,u,v,x] = fields;
    if !tail.is_empty() || [p,q].iter().any(|name| name.is_empty() || name.len()>4094) ||
        !linkededitcheckout::check(child,branch,head,p,i,a,b,s,c,d,w,q,j,e,f,t,u,v,x) {
        std::process::exit(2);
    }
}
