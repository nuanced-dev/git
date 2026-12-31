use std::io::{self, Read};
fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<2 { std::process::exit(2); }
    let len = u16::from_be_bytes([input[0],input[1]]) as usize;
    if len>4200 || input.len()<2+len { std::process::exit(2); }
    let (value,tail) = input[2..].split_at(len);
    *input = tail;
    value
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(38001).read_to_end(&mut data).unwrap();
    let mut packet = data.as_slice();
    let [line,p,r,h,x,q,s,k,y]: [&[u8];9] = std::array::from_fn(|_| field(&mut packet));
    if !packet.is_empty() || !linkedpairtree::check(line,p,r,h,x,q,s,k,y) {
        std::process::exit(2);
    }
}
