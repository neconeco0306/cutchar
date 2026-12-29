const rs = res.pipe(iconv.decodeStream('sjis')); let s=''; rs.on('data', (c) => { s += c; });
