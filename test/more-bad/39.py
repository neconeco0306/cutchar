while True:
    data = await reader.read(1024)
    if not data: break
    s += data.decode()
