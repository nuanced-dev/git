use std::io::{self,Read};

fn main() {
    let mut packet = Vec::new();
    io::stdin().take(8282).read_to_end(&mut packet).unwrap();
    if packet.len()<42 { std::process::exit(2); }
    let n = u16::from_be_bytes([packet[0],packet[1]]) as usize;
    if n==0 || n>4094 || packet.len()<42+n ||
        !linkedshow::selected(&packet[42..42+n],&packet[2..42],&packet[42+n..]) {
        std::process::exit(2);
    }
}
