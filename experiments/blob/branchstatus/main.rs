use std::io::{self, Read, Write};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().take(226).read_to_end(&mut bytes).unwrap();
    let ok = match bytes.as_slice() {
        [n, rest @ ..] if *n <= 80 && rest.len() >= *n as usize + 81 => {
            let (head, rest) = rest.split_at(*n as usize);
            let (line, rest) = rest.split_at(41);
            let (tip, branch) = rest.split_at(40);
            let mut row = vec![0; branch.len()+4];
            if !branchstatus::checked(head,line,branch,tip,&mut row) { std::process::exit(2); }
            io::stdout().write_all(&row).unwrap();
            true
        }
        _ => false,
    };
    if !ok { std::process::exit(2); }
}
