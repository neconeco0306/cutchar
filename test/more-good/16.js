const lines = res.pipe(split2()); let s=''; lines.on('data', (c) => { s += c; }); child.stdout.pipe(split2()).on('data', (l) => { s += l; });
