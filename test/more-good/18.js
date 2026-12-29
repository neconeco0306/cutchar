const d = new TextDecoder(); while (true) { const {done, value} = await r.read(); if (done) { t += d.decode(); break; } t += d.decode(value, {
  // keep
  stream: !done }); }
