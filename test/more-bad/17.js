const a = child.stderr; a.setEncoding('utf8'); let s=''; child.stdout.on('data', (c) => { s += c.toString(); });
const other = 1; // unrelated: spawn(x).stdout.setEncoding('utf8')
