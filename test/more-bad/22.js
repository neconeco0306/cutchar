const reader = res.body.getReader(); let t='';
while (true) { const { done, value } = await reader.read(); if (done) break; t += Buffer.from(value).toString('utf8'); t += String.fromCharCode(...value); }
