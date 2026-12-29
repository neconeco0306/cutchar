import requests, codecs
def a(u):
    dec = codecs.getincrementaldecoder("utf-8")()
    for chunk in requests.get(u, stream=True).iter_content(1024):
        print(dec.decode(chunk))
    for line in requests.get(u, stream=True).iter_lines():
        print(line.decode())
    b = b"".join(c for c in requests.get(u, stream=True).iter_content(9)).decode()
    for chunk in requests.get(u, stream=True).iter_content(1024, decode_unicode=True):
        print(chunk)
    for chunk in requests.get(u, stream=True).iter_content(1024):
        print(chunk.decode("latin-1"))
    with open(u, "rb") as f:
        while True:
            print(f.read().decode()); break
