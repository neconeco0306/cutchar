for c in r.iter_content(chunk_size=1024):
    if c: s += c.decode('utf-8')
