use std::io::{self,Read,Write};
use rebuild::Entry;

fn main() {
    let mut data = Vec::new();
    io::stdin().take(660042).read_to_end(&mut data).unwrap();
    if data.len()<41 { std::process::exit(2); }
    let (source,data) = data.split_at(41);
    if data.len()<309 || data.len()>660000 || data[0]>80 || data[1]>63 { std::process::exit(2); }
    let h = 2+data[0] as usize;
    let n = h+data[1] as usize;
    let (line,packet) = data[n..].split_at(41);
    if packet.len()<166 { std::process::exit(2); }
    let tip = &packet[1..41];
    let size = u16::from_be_bytes([packet[41],packet[42]]) as usize;
    if size>10011 || packet.len()<164+size { std::process::exit(2); }
    let (input,mut rest) = packet[43..].split_at(121+size);
    let mut xs = Vec::new();
    let mut fs = Vec::new();
    while !rest.is_empty() {
        if rest.len() < 42 || xs.len() == 32 { std::process::exit(2); }
        let end = 42+u16::from_be_bytes([rest[40],rest[41]]) as usize;
        if end > rest.len() { std::process::exit(2); }
        xs.push(Entry::Item(&rest[..40],&rest[42..end]));
        let frame = &rest[end..];
        if frame.len() < 83 { std::process::exit(2); }
        let pos = 83 + u16::from_be_bytes([frame[81],frame[82]]) as usize;
        if pos > frame.len() { std::process::exit(2); }
        fs.push(chaincheck::Frame::Item(&frame[..41],&frame[41..81],&frame[83..pos]));
        rest = &frame[pos..];
    }
    let ok = pastrestore::checked(source[0],&source[1..],&data[2..h],line,&data[h..n],tip,packet[0],&xs,&fs,
        &input[..40],&input[40..81],&input[81..121],&input[121..],&mut [0;41],
        &mut vec![0;10009],&mut vec![0;10011]);
    if !ok { std::process::exit(2); }
    io::stdout().write_all(&source[1..]).unwrap();
}
