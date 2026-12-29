const rs = fs.createReadStream(p).setEncoding('utf8'); let s=''; rs.on('data', (c) => { s += c; });
