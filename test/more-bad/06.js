const out=[]; child.stdout.on('data', (c) => { out.push(c.toString()); }); child.on('close', () => out.join(''));
