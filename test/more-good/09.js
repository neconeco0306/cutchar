const opt = { stream: true }; const d = new TextDecoder(); const r = res.body.getReader();
while (true) { const {done, value} = await r.read(); if (done) break; t += d.decode(value, opt); }
