import codecs, requests
dec = codecs.getincrementaldecoder('utf-8')()
for c in r.iter_content(1024):
    s += dec.decode(c)
for c in r.iter_content(1024, decode_unicode=True): s += c
for line in r.iter_lines(): print(line.decode('utf-8'))
buf = b''
while True:
    c = sock.recv(4096)
    if not c: break
    buf += c
print(buf.decode())
