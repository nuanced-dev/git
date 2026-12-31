use std::io::{self, Read, Write};

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    if data.len() < 50 || data[0] > 1 || data[1] > 1 { std::process::exit(2); }
    let a = u32::from_be_bytes(data[2..6].try_into().unwrap()) as usize;
    let b = u32::from_be_bytes(data[6..10].try_into().unwrap()) as usize;
    if a > 1048576 || b > 1048576 || data.len() < 50+a+b { std::process::exit(2); }
    let (accepted,unchanged) = indexinstall::decide(
        data[0] == 1, &data[50..50+a], data[1] == 1, &data[50+a..50+a+b],
        &data[10..30], &data[50+a+b..], &data[30..50]);
    if !accepted { std::process::exit(2); }
    let action: &[u8] = if unchanged { b"unchanged" } else { b"install" };
    io::stdout().write_all(action).unwrap();
}
