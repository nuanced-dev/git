use std::io::{self, Read, Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    if data.len() < 2 || data[0] > 1 || data[1] as usize > data.len()-2 {
        std::process::exit(2);
    }
    let (head,line) = data[2..].split_at(data[1] as usize);
    let state = unborn::classify(head,data[0]==1,line);
    if state == 0 { std::process::exit(2); }
    io::stdout().write_all(&[state]).unwrap();
}
