otherChild.stdout.setEncoding('utf8'); let s=''; child.stdout.on('data', (c) => { s += c.toString(); });
