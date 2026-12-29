let s=''; child.stdout.on('data', (c) => { s += c.toString('utf-8').trim(); if (/`/.test(s)) x(); });
child.stdout.on('data', (c) => { s += Buffer.from(c).toString(); });
