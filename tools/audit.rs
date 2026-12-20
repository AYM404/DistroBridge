//! Find missing catalog mappings against sorted or unsorted package name indexes.
use std::collections::HashSet;
use std::io::{self, BufRead};

fn main() {
    let mut index = HashSet::new();
    for row in io::stdin().lock().lines() {
        let line = row.expect("read catalog stream");
        let mut fields = line.split('\t');
        match fields.next() {
            Some("index") => {
                index.extend(fields.map(str::to_owned));
            }
            Some("gap") => {
                let app = fields.next().expect("missing portable name");
                for candidate in fields {
                    if index.contains(candidate) {
                        println!("{app}\t{candidate}");
                    }
                }
            }
            _ => panic!("invalid audit row"),
        }
    }
}
