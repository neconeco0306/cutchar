let s=''; child.stdout.once('data', (c) => { s += c.toString(); }); s2=''; req.on("data", async chunk => { s2 += chunk.toString(); });
