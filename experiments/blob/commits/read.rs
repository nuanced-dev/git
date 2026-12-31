use std::io::{self, Read, Write};

fn main() {
    let mut body = Vec::new();
    io::stdin().read_to_end(&mut body).unwrap();
    if body.len() > 9999 { std::process::exit(2); }
    let mut scratch = vec![0u8; body.len()];
    let (ok, fields) = commits::decode(&body, &mut scratch);
    if !ok { std::process::exit(2); }
    let mut out = io::stdout();
    match fields {
        commits::Commit::Fields(t,p,q,a,c,m) => {
            let count = if p.is_empty() { 0 } else if q.is_empty() { 1 } else { 2 };
            out.write_all(t).unwrap();
            out.write_all(&[count]).unwrap();
            out.write_all(p).unwrap();
            out.write_all(q).unwrap();
            out.write_all(&[a.len() as u8]).unwrap();
            out.write_all(a).unwrap();
            out.write_all(&[c.len() as u8]).unwrap();
            out.write_all(c).unwrap();
            out.write_all(m).unwrap();
        }
    }
}
