use std::io::{self, Read};
fn field<'a>(input: &mut &'a [u8]) -> &'a [u8] {
    if input.len()<4 { std::process::exit(2); }
    let len = u32::from_be_bytes(input[..4].try_into().unwrap()) as usize;
    if len>99999 || input.len()<4+len { std::process::exit(2); }
    let (value,tail) = input[4..].split_at(len);
    *input = tail;
    value
}

fn main() {
    let mut data = Vec::new();
    io::stdin().take(1500046).read_to_end(&mut data).unwrap();
    let mut packet = data.as_slice();
    let [line,p,r,h,x,q,s,k,y,a,b,c,d,e,f]: [&[u8];15] = std::array::from_fn(|_| field(&mut packet));
    if !packet.is_empty() || !linkededittree::check(line,p,r,h,x,q,s,k,y,a,b,c,d,e,f) {
        std::process::exit(2);
    }
}
