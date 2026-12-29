import requests, socket, os
def a(u):
    for chunk in requests.get(u, stream=True).iter_content(1024):
        print(chunk.decode())  # BAD
async def b(r):
    async for data, _ in r.content.iter_chunks():
        yield data.decode("utf-8", errors="ignore")  # BAD
def c(s, f):
    while True:
        d = s.recv(4096)
        if not d: break
        print(d.decode("utf-8"))  # BAD
    while x := f.read(8192):
        print(x.decode())  # BAD
    for y in iter(lambda: f.read(512), b""):
        print(y.decode("utf8"))  # BAD
