let out=''; for await (const line of readline.createInterface({input: child.stdout})) { out += line; }
