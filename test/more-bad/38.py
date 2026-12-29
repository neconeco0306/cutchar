async for c in resp.content.iter_any():
    s += c.decode()
async for c, _ in resp.content.iter_chunks():
    s += c.decode()
