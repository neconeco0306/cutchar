const r = res.body.getReader(); let t='';
while (true) { const {done, value} = await r.read(); if (done) break; t += new TextDecoder().decode(value); }
