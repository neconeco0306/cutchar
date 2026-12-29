const chunks=[]; req.on('data', c => chunks.push(c)); req.on('end', () => cb(Buffer.concat(chunks).toString()));
