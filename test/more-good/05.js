const opts = { encoding: 'utf8' }; const rs = fs.createReadStream(p, opts); let s=''; rs.on('data', (c) => { s += c; });
