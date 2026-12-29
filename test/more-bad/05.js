let b=''; https.get(u, (res) => { res.on('data', (c) => b += c); });
