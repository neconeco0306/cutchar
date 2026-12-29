let b=''; https.get(u, (res) => { res.on('data', (c) => { b = b + c; }); });
