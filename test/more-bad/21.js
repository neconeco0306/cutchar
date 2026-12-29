const dec = new TextDecoder(); const reader = res.body.getReader(); let chunk;
while (!(chunk = await reader.read()).done) { t += dec.decode(chunk.value); }
