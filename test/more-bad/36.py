for c in iter(lambda: f.read(4096), b''):
    s += c.decode()
