fs.createReadStream('a.txt').on('data', (c) => { s += c.toString(); });
