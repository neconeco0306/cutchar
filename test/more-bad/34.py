for c in r.iter_content(1024):
    s += str(c, 'utf-8')
