const d = new TextDecoder(); let x = await r.read(); while (!x.done) { t += d.decode(x.value); x = await r.read(); }
