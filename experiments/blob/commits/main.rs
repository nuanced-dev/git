use std::io::{self, Read, Write};

fn take<'a>(data: &mut &'a [u8], n: usize) -> &'a [u8] {
    if data.len() < n { std::process::exit(2); }
    let (head,tail) = data.split_at(n);
    *data = tail;
    head
}

fn id<'a>(data: &mut &'a [u8]) -> &'a [u8] {
    let h = take(data,40);
    for b in h {
        if !((*b >= 48 && *b <= 57) || (*b >= 97 && *b <= 102)) { std::process::exit(2); }
    }
    h
}

fn identity<'a>(data: &mut &'a [u8]) -> &'a [u8] {
    let n = take(data,1)[0] as usize;
    let v = take(data,n);
    if n == 0 || v.contains(&0) || v.contains(&10) { std::process::exit(2); }
    v
}

fn main() {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input).unwrap();
    let mut data = &input[..];
    let tree = id(&mut data);
    let count = take(&mut data,1)[0] as usize;
    if count > 2 { std::process::exit(2); }
    let first = if count > 0 { id(&mut data) } else { take(&mut data,0) };
    let second = if count > 1 { id(&mut data) } else { take(&mut data,0) };
    let author = identity(&mut data);
    let committer = identity(&mut data);
    let size = 66 + count*48 + author.len() + committer.len() + data.len();
    if data.contains(&0) || size > 9999 { std::process::exit(2); }
    let mut body = vec![0u8;size];
    commits::checked(tree,first,second,author,committer,data,&mut body);
    io::stdout().write_all(&body).unwrap();
}
