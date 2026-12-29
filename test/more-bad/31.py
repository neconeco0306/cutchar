async for c in resp.aiter_bytes():
    yield c.decode()
