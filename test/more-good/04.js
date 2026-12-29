child.stdout.setEncoding('utf8'); let o=''; child.stdout.on('data', (d) => { o += d.toString(); });
